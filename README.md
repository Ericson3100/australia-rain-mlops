# Lluvia en Australia: pipeline MLOps

Taller 1 de MLOps (MMIA 6024, USFQ). El modelo predice si mañana llueve (`RainTomorrow`) en una estación de Australia con las mediciones del día. Cada fase es un notebook ejecutado que usa las piezas de `src/` y registra sus corridas en MLflow. El modelo queda exportado para servirlo con FastAPI en la semana 2.

Modelo elegido: MLP, con PR-AUC 0.7425 en validación y 0.7437 en test. Para una vista rápida, abrir `07_resumen.ipynb`.

## Notebooks

| Notebook | Qué hace |
|---|---|
| `01_datos.ipynb` | Hash, esquema, faltantes, duplicados, distribución del objetivo y exploración |
| `02_split.ipynb` | Split temporal train/val/test con embargo y controles contra fuga |
| `03_pipeline.ipynb` | Ingeniería de características y Pipeline de preprocesamiento |
| `04_tracking_optuna.ipynb` | Baselines, búsqueda con Optuna y runs completos en MLflow |
| `05_seleccion_test.ipynb` | Comparación por API, selección y evaluación única en test |
| `06_recuperacion.ipynb` | Carga desde MLflow, predicción de registros nuevos y export para FastAPI |
| `07_resumen.ipynb` | Resumen de todo, con las gráficas principales y las conclusiones |

`src/` tiene lo que se reutiliza entre notebooks: `features.py` (transformador de features), `pipeline.py` (pipeline y modelos) y `evaluation.py` (métricas y gráficos). Los documentos están en `reports/datos_data_card.md` y `reports/model_selection.md`.

## Entorno

Python 3.11. Se probó en WSL (Ubuntu).

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-lock.txt
```

## Datos

Bajar `weatherAUS.csv` de https://www.kaggle.com/datasets/jsphyg/weather-dataset-rattle-package y dejarlo en `data/raw/`. No se sube al repo por la licencia de la fuente.

SHA256: `573fd715cd69fcacc4df32024d823b450ae3edaae7e8ff2eeb623adbed424014`

## Correr

Terminal A, servidor MLflow desde la raíz del repo (dejarlo abierto):

```bash
mlflow server --backend-store-uri sqlite:///mlflow.db --artifacts-destination ./mlartifacts --host 127.0.0.1 --port 5000
```

Terminal B, notebooks desde la raíz:

```bash
python -m jupyterlab
```

Ejecutarlos en orden, del 01 al 07. El 04 tarda unos 20 minutos (Optuna). Con semilla 42 da las mismas métricas al repetirlo. El 05 evalúa test una sola vez: si ya existe un run `final_test`, se detiene.

## MLflow

Experimento `rain-tomorrow-australia`, con 75 runs: 2 baselines, 4 búsquedas de Optuna con 64 trials anidados, 4 `best-*` y la evaluación en test. Los baselines y los `best-*` guardan parámetros, semilla, hash de los datos, métricas de validación, tiempos, tags, gráficos de evaluación, curvas de entrenamiento, importancia de variables, el pipeline, la firma y un ejemplo de entrada. Cada búsqueda guarda sus gráficas de Optuna (historia, importancia de hiperparámetros, slice y coordenadas paralelas).

`mlflow.db` y `mlartifacts/` no están en el repo. Van en [`mlflow-evidencia.zip`](https://github.com/Ericson3100/australia-rain-mlops/releases/download/v1.0/mlflow-evidencia.zip) (Release v1.0): se descomprime en la raíz y se levanta el servidor con el comando de arriba. Hay capturas de la UI en `reports/mlflow_ui/`.

## Inferencia

`06_recuperacion.ipynb` carga `runs:/<run_id>/model` sin reentrenar. Para FastAPI quedan en `exports/` el modelo MLflow (`model/`), `schema.json` (columnas, tipos, categorías y rangos), `metadata.json` (run, parámetros, métricas, umbral y versiones) y los ejemplos de entrada y salida. `exports/model` también carga sin servidor:

```python
import mlflow
model = mlflow.sklearn.load_model("exports/model")
```
