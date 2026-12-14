# Ficha del modelo: rain-tomorrow v1

## Propietario y aprobación

- Responsable: Ericsson López (MMIA 6024, USFQ).
- Aprobación: no hay. Es un trabajo de curso y el modelo no se aprobó para ningún uso real.

## Finalidad y usos excluidos

Estima la probabilidad de que mañana caigan más de 1 mm de lluvia en una de las 49 estaciones de weatherAUS, a partir de las mediciones del día. Se usa para practicar MLOps: versionado, registro, API y contenedores.

No debe usarse:
- en lugar de los pronósticos oficiales del Bureau of Meteorology;
- para decisiones de seguridad, como alertas de inundación, aviación o actividades al aire libre;
- en estaciones que no están en el dataset ni en otros países, porque la API las rechaza a propósito;
- para predecir cuánta lluvia va a caer, porque el modelo solo responde sí o no.

## Versión y linaje

| Dato | Valor |
|---|---|
| Registry | `models:/rain-tomorrow/1`, alias `candidate` |
| Run | `dc9888b178eb42528143ef216962f91e` (`best-mlp`), experimento `rain-tomorrow-australia` |
| Commit de entrenamiento | `82cad8c` (tag `v1.0`) |
| Commit del servicio | `code_commit` en `release/manifest.json` |
| SHA256 del dataset | `573fd715cd69fcacc4df32024d823b450ae3edaae7e8ff2eeb623adbed424014` (DVC md5 `a65cf8b8719b1a65db4f361eeec18457`) |
| SHA256 del modelo | `15c6574c7e93268d6d196cc152fc609810e8ddceafac6a841eeecfe049736064` (`model.skops`) |

El notebook `08_registro_linaje.ipynb` comprueba que el CSV y el modelo del Registry coinciden byte a byte con lo que se usó y se exportó en el Taller 1.

## Datos

- **Origen.** Mediciones diarias del Australian Bureau of Meteorology, publicadas en Kaggle como weatherAUS: 145 460 filas de 49 estaciones, entre 2007 y 2017.
- **Permisos.** Copyright Commonwealth of Australia. Por eso el CSV no está en el repositorio público. Se baja de Kaggle y se verifica con el hash, o se recupera con DVC desde el almacenamiento local.
- **Datos personales.** No contiene datos de personas.
- **Retención.** El CSV vive solo en `data/raw` (ignorado por git) y en el remoto de DVC local.
- **Limitaciones.**
  - Muchas estaciones no miden sol, evaporación ni nubes. Ahí el pipeline imputa la mediana.
  - No hay datos después de junio de 2017.
  - El split es temporal: entrenamiento hasta 2014, validación 2015 y test 2016-2017.

## Métricas (Taller 1)

| Conjunto | PR-AUC | ROC-AUC | F1 | Precisión | Recall |
|---|---|---|---|---|---|
| Validación 2015 | 0.7425 | 0.8975 | 0.669 | — | — |
| Test 2016-2017 | 0.7437 | 0.8849 | 0.665 | 0.608 | 0.733 |

El F1, la precisión y el recall usan el umbral 0.293, que es el que maximiza F1 en validación. El 22 % de los días tienen lluvia al día siguiente.

## Riesgos y errores de decisión

- **Falsos negativos.** Con el umbral elegido, el modelo no avisa en 1 de cada 4 días que sí llueve (recall 0.73).
- **Falsos positivos.** Cerca de 4 de cada 10 avisos de lluvia son falsos (precisión 0.61). El umbral favorece avisar de más.
- **Diferencias entre estaciones.** En test, el PR-AUC por estación va de 0.51 (Newcastle) a 0.89 (Witchcliffe), con mediana 0.74. En zonas secas como Alice Springs o Woomera llueve poco y el modelo acierta menos cuando sí llueve.
- **Estación del año.** El PR-AUC en verano (diciembre a febrero) es 0.69 y en invierno (junio a agosto) 0.80. Las lluvias de tormenta de verano son más difíciles de anticipar.
- **Estaciones sin sensores.** No se encontró que rindan peor: en test, el PR-AUC fue 0.746 en días sin sol ni evaporación y 0.742 en días con todos los sensores.
- **Cambio de clima.** El modelo aprendió de 2007-2014 y entre validación y test no se vio que el rendimiento cayera. Aun así, con años más cálidos o patrones distintos (El Niño, La Niña) puede degradarse.
- **Privacidad.** No hay datos personales. El riesgo está en el servicio: la API no tiene autenticación y no debe exponerse sin TLS y control de acceso.

## Contrato de entrada y salida

- **Entrada.** `POST /predict` recibe un JSON con las 22 columnas de weatherAUS.
  - Solo `Date` (AAAA-MM-DD) y `Location` (una de las 49 estaciones) son obligatorias.
  - Los campos numéricos son opcionales y tienen rangos físicos: humedad 0-100, nubes 0-9 octas, presión 850-1100 hPa, entre otros.
  - Las direcciones del viento aceptan los 16 rumbos y `RainToday` acepta `Yes` o `No`.
  - Se rechazan campos extra, valores infinitos o NaN, y una máxima menor que la mínima. En todos esos casos la API responde 422.
- **Salida.** `rain_tomorrow` (`Yes`/`No`), `probability` (0-1), `threshold`, `model_name` y `model_version`.
- **Estado.** `GET /health` devuelve el estado, la versión, el run y el SHA256 del modelo cargado.

## Dependencias y entorno

- Python 3.11.
- Las versiones del modelo son las del entrenamiento: scikit-learn 1.7.2, numpy 2.4.6, scipy 1.17.1, pandas 2.3.3 y skops 0.16.0.
- El servicio usa FastAPI 0.165.2, pydantic 2.14.4 y uvicorn 0.55.0.
- Todo está fijado en `requirements-serving.lock` e instalado en la imagen `python:3.11.18-slim`.
- El modelo se carga con skops, que solo reconstruye los tipos declarados en el manifiesto. Por eso no se usa pickle.

## Aceptación, rollback y revisión

- **Aceptación.** Todas las pruebas de `tests/` pasan. La API arranca solo si el SHA256 del modelo coincide con el del manifiesto. Las predicciones de la API coinciden con las del Taller 1. El PR-AUC en test está por encima de 0.70.
- **Rollback.** Se vuelve a desplegar la imagen o la versión del Registry anterior. Cada imagen va etiquetada con la versión del modelo (`rain-tomorrow-api:1`). La API nunca carga "la última" versión: carga la del manifiesto.
- **Revisión.** Cada año, o antes si el PR-AUC de los últimos meses con datos reales baja de 0.70. En ese caso se reentrena con datos recientes y se registra como una versión nueva.

## Estado

**Candidato.** Cumple los criterios técnicos de arriba, pero no se validó con usuarios ni con datos posteriores a 2017, y no reemplaza pronósticos oficiales. Esta ficha no certifica el cumplimiento de ninguna norma.
