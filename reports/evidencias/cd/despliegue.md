# Despliegue continuo en Cloud Run

- Corrida del CD: https://github.com/Ericson3100/australia-rain-mlops/actions/runs/50420252781
- Corrida del CI del mismo commit: https://github.com/Ericson3100/australia-rain-mlops/actions/runs/50420190783
- Commit desplegado: `2e051b933f4240230c93bcc56d744c432e2e3c2e`
- Imagen (digest): `us-central1-docker.pkg.dev/project-042ac192-1daa-4d6b-b9c/mlops/rain-tomorrow-api@sha256:af9f94d63687ae50e12a6b6303dc82bc425b9e69e68618d3c8e7c0de2adee0e7`
- Revisión: `rain-tomorrow-api-00005-z58` (anterior: `rain-tomorrow-api-00004-q2q`)
- URL: https://rain-tomorrow-api-u2b3jpvfva-uc.a.run.app
- Bundle: `cd8fc8e1a60bae9586fa8ce23805bdf24b85b49df0f15de84bd762d6adf4694e`
- Modelo: `rain-tomorrow` versión 1, run `dc9888b178eb42528143ef216962f91e`
- Identidad autorizada: `rain-deployer` (identidad federada desde GitHub); servicio privado, se invoca con Run Invoker

Smoke test del servicio:

- OK sin credenciales se rechaza: HTTP 403
- OK health: HTTP 200 en 103 ms
- OK versión del modelo: rain-tomorrow v1 sha 15c6574c7e93
- OK predicción válida: HTTP 200 Yes p=0.916
- OK entrada inválida rechazada: HTTP 422 campos ['Location', 'Humidity3pm']

Rollback a la revisión anterior:

```bash
gcloud run services update-traffic rain-tomorrow-api --region us-central1 --to-revisions rain-tomorrow-api-00004-q2q=100
```
