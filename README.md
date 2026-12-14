# Lluvia en Australia: pipeline MLOps

Proyecto de MLOps (MMIA 6024, USFQ) que predice si mañana llueve (`RainTomorrow`) en una estación de Australia a partir de las mediciones del día (dataset weatherAUS). El trabajo es acumulativo y cada taller agrega una etapa:

| Entrega | Tag | Qué agrega |
|---|---|---|
| Taller 1 | `v1.0` | Datos, split sin fuga, pipeline, Optuna, tracking en MLflow y selección del modelo |
| Taller 2 | `v2.0` | DVC, Model Registry, manifiesto de release, API FastAPI, Docker, pruebas y ficha del modelo |

Modelo en servicio: `rain-tomorrow` v1 (MLP), con PR-AUC 0.7425 en validación y 0.7437 en test.

## Notebooks

| Notebook | Qué hace |
|---|---|
| `01_datos.ipynb` | Hash, esquema, faltantes, duplicados, distribución del objetivo y exploración |
| `02_split.ipynb` | Split temporal train/val/test con embargo y controles contra fuga |
| `03_pipeline.ipynb` | Ingeniería de características y Pipeline de preprocesamiento |
| `04_tracking_optuna.ipynb` | Baselines, búsqueda con Optuna y runs completos en MLflow |
| `05_seleccion_test.ipynb` | Comparación por API, selección y evaluación única en test |
| `06_recuperacion.ipynb` | Carga desde MLflow, predicción de registros nuevos y export para FastAPI |
| `07_resumen.ipynb` | Resumen del Taller 1, con las gráficas principales y las conclusiones |
| `08_registro_linaje.ipynb` | Verificación del dataset, registro en el Model Registry, linaje e integridad del artefacto |
| `09_servicio_api.ipynb` | Contrato de entrada, pruebas y la misma inferencia en local y en el contenedor |
| `10_dashboard.ipynb` | Dashboard con widgets que consume la API, y análisis de sensibilidad |

`src/` tiene las piezas del modelo (`features.py`, `pipeline.py`, `evaluation.py`). `app/` tiene la API, `tests/` las pruebas, `scripts/prepare_release.py` arma el release y `front/` tiene la página web. Los documentos están en `reports/`: `datos_data_card.md`, `model_selection.md` y `model_card.md`.

## Entorno

Python 3.11. Se probó en WSL (Ubuntu) con Docker Engine.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-lock.txt
```

## Datos y versionado

El CSV no está en git por la licencia de la fuente (© Commonwealth of Australia, BoM). Su versión se fija de dos maneras:

- SHA256 `573fd715cd69fcacc4df32024d823b450ae3edaae7e8ff2eeb623adbed424014`, guardado desde el Taller 1.
- Descriptor DVC `data/raw/weatherAUS.csv.dvc` (md5 `a65cf8b8719b1a65db4f361eeec18457`). El descriptor queda en git y el archivo en un remoto DVC local fuera del repo (`../dvc-storage`).

Para recuperar la versión usada:

```bash
git checkout v2.0                 # o el commit que se quiera reproducir
dvc pull                          # si se tiene acceso al remoto local
# sin acceso al remoto: bajar el CSV de Kaggle a data/raw/ y comprobar que es la misma versión
dvc status                        # no debe reportar cambios en data/raw/weatherAUS.csv
sha256sum data/raw/weatherAUS.csv
```

Fuente: https://www.kaggle.com/datasets/jsphyg/weather-dataset-rattle-package

## MLflow

Servidor desde la raíz del repo (dejarlo abierto):

```bash
mlflow server --backend-store-uri sqlite:///mlflow.db --artifacts-destination ./mlartifacts --host 127.0.0.1 --port 5000
```

Experimento `rain-tomorrow-australia`, con 75 runs: 2 baselines, 4 búsquedas de Optuna con 64 trials anidados, 4 `best-*` y la evaluación en test. Los baselines y los `best-*` guardan parámetros, semilla, hash de los datos, métricas de validación, tiempos, tags, gráficos de evaluación, curvas de entrenamiento, importancia de variables, el pipeline, la firma y un ejemplo de entrada.

En el Model Registry está `rain-tomorrow` versión 1 (alias `candidate`). Viene del run `best-mlp` y tiene tags con el hash del dataset, el md5 de DVC, el commit de entrenamiento y las métricas.

`mlflow.db` y `mlartifacts/` no están en git. Van como `mlflow-evidencia.zip` en las Releases ([v1.0](https://github.com/Ericson3100/australia-rain-mlops/releases/download/v1.0/mlflow-evidencia.zip) solo con los runs, v2.0 con los runs y el Registry). El zip se descomprime en la raíz y se levanta el servidor. Hay capturas de la UI en `reports/mlflow_ui/`.

Los notebooks 01-07 se ejecutan en orden. El 04 tarda unos 20 minutos y, con semilla 42, da las mismas métricas. El 08 registra el modelo y no crea versiones nuevas si se repite.

## Release y manifiesto

```bash
python scripts/prepare_release.py
```

El script copia el modelo a `release/` y escribe `release/manifest.json`, que es el único archivo del release que se sube a git. El manifiesto tiene:
- la versión del Registry y el run;
- el SHA256 del modelo y del dataset, y el md5 de DVC;
- las métricas y el umbral;
- el commit de entrenamiento (`v1.0`) y el del código del servicio;
- las dependencias fijadas.

La API compara el SHA256 del modelo con el del manifiesto antes de cargarlo, y no arranca si no coinciden.

## API

```bash
uvicorn app.main:app --port 8000      # http://127.0.0.1:8000/docs
python -m pytest -q                   # 18 pruebas
```

- `GET /health` devuelve el estado, `model_name`, `model_version`, `run_id` y `model_sha256`.
- `POST /predict` recibe un día de una estación con las mismas 22 columnas de weatherAUS. Solo `Date` y `Location` son obligatorias; el resto puede faltar y el pipeline lo imputa. Las categorías son cerradas, los rangos físicos, y no se aceptan campos extra.
- La respuesta trae `rain_tomorrow` (`Yes`/`No` según el umbral 0.293), `probability`, `threshold`, `model_name` y `model_version`.

```bash
curl -s -X POST http://127.0.0.1:8000/predict -H 'Content-Type: application/json' \
  -d '{"Date":"2026-06-10","Location":"Sydney","Rainfall":12.4,"Humidity3pm":88,"Pressure3pm":1006.9,"RainToday":"Yes"}'
```

## Docker

Antes hay que generar el release con `python scripts/prepare_release.py`.

```bash
docker build -t rain-tomorrow-api:1 .
docker run --rm -p 127.0.0.1:8001:8000 rain-tomorrow-api:1
```

La imagen parte de `python:3.11.18-slim`, instala `requirements-serving.lock` (todas las dependencias fijadas) y corre con un usuario sin privilegios. Solo copia `src/`, `app/` y `release/`.

Con Docker Compose se levantan juntos la API y la página web:

```bash
docker compose up --build
# API: http://127.0.0.1:8001/docs    Web: http://127.0.0.1:3000
```

La página (`front/index.html`) es una escena 3D cuyo cielo, nubes y lluvia cambian con la probabilidad que devuelve la API. nginx la sirve y pasa `/api/` al contenedor de la API.

Las evidencias de build, ejecución y peticiones están en `reports/evidencias/`.

## Uso de IA generativa

Se usó un asistente de IA (Claude) para escribir parte del código, los notebooks y la documentación. Lo verifiqué ejecutando todos los notebooks de principio a fin, corriendo las pruebas y comprobando que las predicciones de la API, del contenedor y del Taller 1 coinciden. Las decisiones del proyecto (dataset, métrica, split, selección del modelo y contrato de la API) las revisé y las puedo justificar.
