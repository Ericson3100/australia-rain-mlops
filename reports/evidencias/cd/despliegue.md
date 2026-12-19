# Despliegue continuo en Cloud Run

- Corrida del CD: https://github.com/Ericson3100/australia-rain-mlops/actions/runs/50507683338
- Corrida del CI del mismo commit: https://github.com/Ericson3100/australia-rain-mlops/actions/runs/50507659088
- Commit desplegado: `919658ede77451f0be2f846ba039b1c6b8755b6d`
- Imagen (digest): `us-central1-docker.pkg.dev/project-042ac192-1daa-4d6b-b9c/mlops/rain-tomorrow-api@sha256:05e0e20c7d03693839c90f84d30e87800405fd8fa66311ede4e1aeb83902903c`
- Revisión: `rain-tomorrow-api-00007-rqq` (anterior: `rain-tomorrow-api-00006-jqg`)
- URL: https://rain-tomorrow-api-u2b3jpvfva-uc.a.run.app
- Bundle: `cd8fc8e1a60bae9586fa8ce23805bdf24b85b49df0f15de84bd762d6adf4694e`
- Modelo: `rain-tomorrow` versión 1, run `dc9888b178eb42528143ef216962f91e`
- Identidad del despliegue: `rain-deployer` (identidad federada desde GitHub). Acceso al servicio: abierto (`allUsers` con Run Invoker)

Smoke test del servicio:

- OK servicio público responde: HTTP 200
- OK health: HTTP 200 en 54 ms
- OK versión del modelo: rain-tomorrow v1 sha 15c6574c7e93
- OK predicción válida: HTTP 200 Yes p=0.916
- OK entrada inválida rechazada: HTTP 422 campos ['Location', 'Humidity3pm']

Rollback a la revisión anterior:

```bash
gcloud run services update-traffic rain-tomorrow-api --region us-central1 --to-revisions rain-tomorrow-api-00006-jqg=100
```
