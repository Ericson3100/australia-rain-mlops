# Lluvia en Australia: pipeline MLOps

Proyecto de MLOps (MMIA 6024, USFQ) que predice si mañana llueve (`RainTomorrow`) en una estación de Australia a partir de las mediciones del día (dataset weatherAUS). El trabajo es acumulativo y cada taller agrega una etapa:

| Entrega | Tag | Qué agrega |
|---|---|---|
| Taller 1 | `v1.0` | Datos, split sin fuga, pipeline, Optuna, tracking en MLflow y selección del modelo |
| Taller 2 | `v2.0` | DVC, Model Registry, manifiesto de release, API FastAPI, Docker, pruebas y ficha del modelo |
| Taller 3 | `v3.0` | Bundle en almacenamiento privado, CI/CD con GitHub Actions, despliegue en Cloud Run, smoke tests y carga |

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
| `11_nube.ipynb` | Bundle y su publicación en Cloud Storage, imagen, servicio en Cloud Run, smoke test, carga, corridas de CI/CD, permisos, rollback y costos |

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
python -m pytest -q                   # 39 pruebas (18 de la API y 21 del esquema)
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

## Nube (Taller 3)

El servicio corre en Google Cloud Run, proyecto `project-042ac192-1daa-4d6b-b9c`, región `us-central1`. Sigue la ruta del laboratorio de la semana 3: release local, Cloud Storage, Artifact Registry y Cloud Run. Primero lo desplegué a mano y después con el CD. Todo el recorrido está ejecutado contra el servicio real en `11_nube.ipynb`.

```mermaid
flowchart LR
  subgraph Local
    A[Notebooks + MLflow<br/>entrenamiento y Registry] --> B[prepare_release.py<br/>manifest + model.skops]
    B --> C[bundle.py<br/>release-bundle.zip + SHA256]
  end
  subgraph GitHub
    D[ci.yml<br/>pruebas del esquema] 
    E[deploy.yml<br/>CD - release aprobado]
  end
  subgraph Google Cloud
    F[(Cloud Storage<br/>bucket privado)]
    G[(Artifact Registry<br/>mlops)]
    H[Cloud Run<br/>rain-tomorrow-api]
  end
  C -- 11_nube.ipynb --> F
  E -- identidad federada --> F
  E -- imagen por digest --> G --> H
  I[Docente / navegador] -- HTTPS --> H
```

La parte híbrida está en que el entrenamiento, MLflow y el Registry se quedan en local y en la nube solo vive el servicio. Lo que los une es el bundle verificado: el CD no reentrena ni lee MLflow, solo baja el bundle por su hash, lo valida y lo mete en la imagen.

### Release y almacenamiento

```bash
python scripts/bundle.py                       # dist/release-bundle.zip y release/bundle.json
python scripts/restore.py dist/release-bundle.zip
```

Las secciones 1 y 2 de `11_nube.ipynb` arman el bundle, lo publican en `gs://<PROJECT_ID>-release/releases/<sha256>.zip` si no está, lo bajan y lo restauran. El bundle tiene `model.skops`, `manifest.json`, `input_example.json` y `requirements-serving.lock`. El zip es determinista (fechas y permisos fijos), así que los mismos archivos dan siempre el mismo SHA256. `release/bundle.json` es lo que queda en git: el hash del bundle, el de cada archivo, la versión del modelo y el run.

El bucket tiene acceso uniforme y bloqueo de acceso público. El objeto se sube con `--if-generation-match=0`, que impide reemplazar una versión ya publicada. Para recuperarlo hace falta una cuenta con lectura sobre el bucket; `restore.py` revisa el hash del zip, el de cada archivo y el del modelo contra el manifiesto, y si algo no coincide no escribe nada.

Linaje del bundle `cd8fc8e1…694e`: modelo `rain-tomorrow` v1, run `dc9888b178eb42528143ef216962f91e`, SHA256 del modelo `15c6574c…736064`, dataset `573fd715…424014`, commit de entrenamiento `82cad8c` (`v1.0`) y commit del código del servicio `1b57492` (Taller 2).

### CI

`.github/workflows/ci.yml` corre en cada push y pull request. Instala las dependencias fijadas, compila `app`, `scripts` y `tests`, y corre `tests/test_schema.py`. Esas pruebas no necesitan el modelo ni credenciales, así que en el repo no hay secretos ni artefactos privados. El reporte JUnit queda como artefacto de cada corrida.

### CD

`.github/workflows/deploy.yml` ("CD - release aprobado") se lanza a mano desde `main` (Actions, Run workflow) y corre en el entorno `production`. Hace esto:

1. Entra a Google Cloud con identidad federada: GitHub entrega un token OIDC y Google lo cambia por credenciales temporales de `rain-deployer`, solo si el workflow viene de este repo y de `main`. No hay llaves guardadas.
2. Baja el bundle por su hash, lo verifica y lo restaura.
3. Corre todas las pruebas.
4. Construye la imagen `linux/amd64`, la publica en Artifact Registry y guarda el digest.
5. Despliega en Cloud Run por digest, no por tag.
6. Corre el smoke test (`--public`) contra la URL del servicio y deja un resumen con commit, digest, revisión, URL y el comando de rollback.

Las variables están en el entorno `production` (no son secretos): `GCP_PROJECT`, `GCP_REGION`, `RELEASE_BUCKET`, `BUNDLE_SHA256`, `WIF_PROVIDER`, `DEPLOY_SA` y `RUNTIME_SA`. `infra/setup_gcp.sh` crea todo lo de Google Cloud y esas variables.

Permisos (mínimos para que el CD funcione):

| Cuenta | Para qué | Roles |
|---|---|---|
| `rain-deployer` | La usa GitHub Actions | lectura del bucket, escritura en el repositorio `mlops`, `run.developer` e invocar el servicio, usar `rain-runtime` y pedir su propio token para el smoke test |
| `rain-runtime` | Identidad del contenedor en Cloud Run | ninguno |

`rain-deployer` no puede escribir en el bucket ni cambiar quién accede al servicio. Lo probé antes del primer CD (`reports/evidencias/nube/permisos_deployer.txt`).

### Servicio y acceso del docente

El servicio se desplegó privado (`--no-allow-unauthenticated`, sin token respondía 403) y así se verificó en el despliegue manual y en el primer CD. Para la revisión, y con acuerdo del docente, se abrió a cualquiera dándole Run Invoker a `allUsers`:

```bash
gcloud run services add-iam-policy-binding rain-tomorrow-api --region us-central1 --member allUsers --role roles/run.invoker
```

Ahora se puede usar directamente desde el navegador: https://rain-tomorrow-api-u2b3jpvfva-uc.a.run.app/docs

```bash
URL=https://rain-tomorrow-api-u2b3jpvfva-uc.a.run.app
curl $URL/health
```

El gasto queda acotado por `--max-instances=3` y no hay datos sensibles en el servicio: solo recibe mediciones del clima y devuelve una probabilidad. Para volver a cerrarlo, sin redesplegar:

```bash
gcloud run services remove-iam-policy-binding rain-tomorrow-api --region us-central1 --member allUsers --role roles/run.invoker
```

Con el servicio privado, el acceso se da por persona con Run Invoker (`--member user:<correo>`) y se llama con `gcloud auth print-identity-token` o con `gcloud run services proxy`. El CD no toca la política de acceso, así que el cambio se mantiene entre despliegues.

Smoke test (el mismo que corre el CD):

```bash
python scripts/smoke.py $URL --public          # servicio abierto
python scripts/smoke.py $URL --token "$(gcloud auth print-identity-token)"   # servicio privado
```

El smoke test comprueba el acceso (con `--public`, que responda sin token; si no, que sin token se rechace), `/health`, que la versión y el hash del modelo sean los del manifiesto, una predicción válida y una inválida (422).

### Front contra Cloud Run

La página del Taller 2 también puede usar el modelo desplegado. Corre en local y su nginx pasa `/api/` a `gcloud run services proxy`, que agrega el token de quien tiene la sesión; así funciona aunque el servicio sea privado.

```bash
gcloud run services proxy rain-tomorrow-api --region us-central1 --port 8085
docker compose -f docker-compose.nube.yml up      # http://127.0.0.1:3000
```

Las capturas y los registros de Cloud Run de esas solicitudes están en `reports/evidencias/nube/front_nube_*` y en la sección 11 de `11_nube.ipynb`.

### Rendimiento, concurrencia y costos

Carga controlada contra Cloud Run, 12 solicitudes por escenario. La tabla es de la verificación manual (`reports/evidencias/nube/carga_cloud_run.csv`); `11_nube.ipynb` la repite con gráficas y da valores parecidos:

| Workers | req/s | Latencia media | p95 | Errores |
|---|---|---|---|---|
| 1 | 7.3 | 138 ms | 162 ms | 0 |
| 4 | 22.6 | 166 ms | 256 ms | 0 |

No es una prueba de capacidad ni un SLA. Con 4 clientes a la vez el rendimiento sube 3 veces y la latencia apenas se mueve, porque cada predicción tarda pocos milisegundos y casi todo el tiempo es red.

Cada instancia tiene 1 vCPU y 1 GiB, atiende hasta 8 solicitudes a la vez (`--concurrency=8`) y el servicio escala entre 0 y 3 instancias, o sea hasta 24 solicitudes simultáneas. Con 0 instancias mínimas no se paga nada mientras nadie lo usa; a cambio, la primera solicitud después de un rato sin uso espera a que arranque el contenedor.

Costo estimado: 0 USD al mes con el uso de este taller. Cloud Run incluye cada mes 180 000 vCPU-segundos, 360 000 GiB-segundos y 2 millones de solicitudes, y una predicción usa unos 0.15 s. La imagen ocupa 164 MB comprimida en Artifact Registry (incluye 0.5 GB) y el bundle 456 KB en Cloud Storage. GitHub Actions es gratis en repos públicos. Lo que sí costaría es dejar una instancia siempre encendida (`--min-instances=1`): unos 13 USD al mes en tiempo ocioso. Al terminar la calificación se apaga el proyecto.

### Rollback

Cada despliegue crea una revisión nueva y las anteriores siguen existiendo con su imagen fijada por digest. Si el smoke test del CD falla, el workflow queda en rojo y el resumen muestra la revisión anterior. Para volver a ella:

```bash
gcloud run revisions list --service rain-tomorrow-api --region us-central1
gcloud run services update-traffic rain-tomorrow-api --region us-central1 --to-revisions <revision-anterior>=100
```

No se reconstruye nada; solo cambia a qué revisión va el tráfico. Lo probé en la verificación manual (`reports/evidencias/nube/despliegue_manual.txt`) y otra vez en la sección 8 de `11_nube.ipynb`, que pasa el tráfico a la revisión anterior, corre el smoke test y vuelve a la última.

Mejora posible: desplegar la revisión nueva sin tráfico (`--no-traffic --tag candidata`), correr el smoke test en su URL etiquetada y pasarle el 100 % solo si pasa. Así una versión mala nunca recibe usuarios. No lo hice porque el laboratorio despliega al 100 % y verifica después, y con un solo usuario la diferencia es mínima.

### Evidencias

- `11_nube.ipynb`: el recorrido completo ejecutado contra la nube.
- `reports/evidencias/nube/`: despliegue manual de verificación, smoke test, carga, rollback, permisos de `rain-deployer` y el front usando Cloud Run.
- `reports/evidencias/cd/`: la corrida del CD desde GitHub, con enlaces a las corridas de CI y CD, digest, revisión y resultados del smoke test.

## Uso de IA generativa

Se usó un asistente de IA (Claude) para escribir parte del código, los notebooks y la documentación. Lo verifiqué ejecutando todos los notebooks de principio a fin, corriendo las pruebas, comprobando que las predicciones de la API, del contenedor y del Taller 1 coinciden, y desplegando a mano en Cloud Run antes de automatizarlo con el CD. Las decisiones del proyecto (dataset, métrica, split, selección del modelo y contrato de la API) las revisé y las puedo justificar.
