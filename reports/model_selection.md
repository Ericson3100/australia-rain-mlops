# Selección del modelo

Comparación en validación (2015) en el notebook `05_seleccion_test.ipynb`, que usa `mlflow.search_runs`. En la UI se ve en `reports/mlflow_ui/03_comparacion.png`.

| Run | PR-AUC | ROC-AUC | F1 (umbral val) | Entrenar (s) | Inferencia (ms/1000 filas) | Tamaño (MB) |
|---|---|---|---|---|---|---|
| best-mlp | 0.7425 | 0.8975 | 0.669 | 40 | 3.9 | 0.46 |
| best-hist_gb | 0.7418 | 0.8967 | 0.664 | 10 | 10.8 | 3.79 |
| baseline-hist_gb | 0.7288 | 0.8903 | 0.657 | 3 | 10.4 | 0.40 |
| best-random_forest | 0.7136 | 0.8838 | 0.646 | 18 | 9.1 | 71.9 |
| best-logreg | 0.6991 | 0.8755 | 0.640 | 5 | 3.6 | 0.01 |
| baseline-logreg | 0.6990 | 0.8755 | 0.640 | 5 | 7.8 | 0.01 |

Optuna corrió 64 trials: 15 para la logística, 12 para el random forest, 25 para HGB y 12 para la MLP.

## Por qué la MLP

La regla, fijada antes de ver resultados, fue quedarse con el mejor PR-AUC y, si dos quedan a menos de 0.003, con el que prediga más rápido.

La MLP (una capa de 128 neuronas, `alpha=0.002`, `learning_rate_init=0.00014`, `batch_size=512`) y el HGB ajustado quedaron prácticamente empatados: 0.7425 contra 0.7418. Esa diferencia no dice nada. Lo que sí pesa es que la MLP predice unas 3 veces más rápido y ocupa 8 veces menos, y eso es lo que importa en un servicio que va a recibir requests. Entrenarla cuesta más (40 s contra 10 s), pero eso se paga una vez.

Los otros quedaron claramente abajo. La logística no mejoró con Optuna (0.699), y es el único modelo realmente interpretable, con 145 coeficientes. El random forest pesa 72 MB y rinde menos que HGB.

El umbral para responder Sí/No es 0.293, el que maximiza F1 en validación. Con 0.5 el modelo dejaba pasar casi la mitad de los días de lluvia (recall 0.54).

## Test

Se evaluó una sola vez (2016 a 2017, 25 974 filas), cargando el modelo desde MLflow sin reentrenar (run `final-test-mlp`).

| | Validación | Test |
|---|---|---|
| PR-AUC | 0.7425 | 0.7437 |
| ROC-AUC | 0.8975 | 0.8849 |
| F1 (umbral 0.293) | 0.669 | 0.665 |
| Precisión (umbral 0.293) | | 0.608 |
| Recall (umbral 0.293) | | 0.733 |

El desempeño se mantiene en test, así que no parece sobreajustado a validación. Detecta el 73 % de los días que llueve y acierta en 6 de cada 10 avisos.

## Conclusiones

HGB y la MLP llegaron al mismo PR-AUC (0.742) y Optuna ya no los mejoraba. El límite parece estar en la información de entrada más que en el modelo, así que un modelo más complejo no debería ayudar mucho.

Lo que más podría mejorarlo es la ingeniería de características. Por ejemplo, lags por estación (lluvia y presión de los días anteriores) o cuánto llueve en promedio en cada estación en cada mes. Ya están el mes y la estación por separado, pero no combinados. Con lags, el servicio tendría que recibir varios días por estación, y los lags tendrían que calcularse solo con días pasados.

Entre validación (2015) y test (2016-2017) el desempeño no bajó, así que en este periodo no se ve drift. Si el modelo se usa varios años, habría que monitorear las métricas y reentrenar con datos recientes o darles más peso, porque el clima no se comporta igual todos los años.
