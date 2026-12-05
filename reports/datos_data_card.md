# Datos: weatherAUS

## Problema

Predecir si mañana llueve en una estación de Australia (`RainTomorrow`, Yes/No) con las mediciones del día. "Yes" significa más de 1 mm de lluvia en las 24 h hasta las 9 a.m. del día siguiente.

## Fuente y licencia

- Rain in Australia, Kaggle: https://www.kaggle.com/datasets/jsphyg/weather-dataset-rattle-package (versión 2, 2020-12-11).
- Origen: Australian Bureau of Meteorology. Kaggle marca la licencia como "Other" y la descripción dice "Copyright Commonwealth of Australia 2010, Bureau of Meteorology". Por eso el CSV no se sube al repo.
- SHA256 de `weatherAUS.csv`: `573fd715cd69fcacc4df32024d823b450ae3edaae7e8ff2eeb623adbed424014`
- No tiene datos personales.

## Esquema

145 460 filas, 23 columnas, 49 estaciones, de 2007-11-01 a 2017-06-25.

- `Date`: fecha.
- `Location`, `WindGustDir`, `WindDir9am`, `WindDir3pm`: categóricas (estación y rumbos del viento).
- `RainToday`, `RainTomorrow`: Yes/No.
- 16 numéricas: temperaturas (°C), lluvia y evaporación (mm), horas de sol, viento (km/h), humedad (%), presión (hPa) y nubosidad (octas).

El detalle está en `01_datos.ipynb` y `reports/data_quality.json`.

## Calidad

- Faltantes altos en `Sunshine` (48 %), `Evaporation` (43 %), `Cloud3pm` (41 %) y `Cloud9am` (38 %). Vienen de estaciones que no tienen ese sensor, así que además de imputar con la mediana se agrega una columna indicadora. Las presiones tienen 10 % de faltantes y el resto menos de 8 % (`reports/figures/missing_by_column.png`).
- Duplicados: ninguno, ni filas idénticas ni pares (`Date`, `Location`) repetidos.
- Objetivo: 110 316 No, 31 877 Yes y 3 267 sin etiqueta, que se descartan. Llueve el 22,4 % de los días (`reports/figures/target_distribution.png`).

## Métrica

PR-AUC en validación. Con 22 % de positivos, decir siempre "no llueve" ya da 78 % de accuracy, así que accuracy no sirve. PR-AUC se fija en la clase que importa y no depende del umbral. El umbral para responder Sí/No se escoge al final en validación (el que maximiza F1).
