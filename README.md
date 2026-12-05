# Lluvia en Australia: pipeline MLOps

Taller 1 de MLOps (MMIA 6024, USFQ). Clasificación de `RainTomorrow` con el dataset weatherAUS, usando notebooks, un pipeline de scikit-learn y tracking en MLflow.

## Entorno

Python 3.11.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements-lock.txt
```

## Datos

Bajar `weatherAUS.csv` de https://www.kaggle.com/datasets/jsphyg/weather-dataset-rattle-package y dejarlo en `data/raw/`. No se incluye en el repo por la licencia de la fuente.

SHA256: `573fd715cd69fcacc4df32024d823b450ae3edaae7e8ff2eeb623adbed424014`
