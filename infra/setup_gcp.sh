#!/bin/bash
# Configura el proyecto de Google Cloud una sola vez. Es idempotente: se puede volver a correr.
# Uso: bash infra/setup_gcp.sh <PROJECT_ID> [CORREO_CON_ACCESO]
#
# Sigue la ruta del laboratorio de la semana 3: bucket privado para el bundle, repositorio Docker en
# Artifact Registry, una cuenta de ejecución sin roles y una de despliegue que GitHub Actions usa con
# identidad federada (credenciales temporales, sin llaves). Al final crea el entorno "production" del repo
# con sus variables.
set -euo pipefail

PROJECT=${1:?Falta PROJECT_ID}
INVOCADOR=${2:-}
REGION=us-central1
GH_REPO=Ericson3100/australia-rain-mlops
BUCKET="$PROJECT-release"
AR=mlops
RUNTIME="rain-runtime@$PROJECT.iam.gserviceaccount.com"
DEPLOYER="rain-deployer@$PROJECT.iam.gserviceaccount.com"

gcloud config set project "$PROJECT" >/dev/null
NUM=$(gcloud projects describe "$PROJECT" --format 'value(projectNumber)')
POOL="projects/$NUM/locations/global/workloadIdentityPools/github"

echo "== APIs"
gcloud services enable run.googleapis.com artifactregistry.googleapis.com storage.googleapis.com iam.googleapis.com \
  iamcredentials.googleapis.com sts.googleapis.com cloudresourcemanager.googleapis.com

echo "== Bucket privado (acceso uniforme, acceso público bloqueado)"
gcloud storage buckets describe "gs://$BUCKET" >/dev/null 2>&1 ||
  gcloud storage buckets create "gs://$BUCKET" --location "$REGION" --uniform-bucket-level-access --public-access-prevention

echo "== Artifact Registry"
gcloud artifacts repositories describe "$AR" --location "$REGION" >/dev/null 2>&1 ||
  gcloud artifacts repositories create "$AR" --repository-format docker --location "$REGION" --description "Imágenes del servicio rain-tomorrow"

echo "== Cuentas de servicio"
for sa in rain-runtime:"Ejecución de Cloud Run (sin roles)" rain-deployer:"Despliegue desde GitHub Actions"; do
  name=${sa%%:*}
  gcloud iam service-accounts describe "$name@$PROJECT.iam.gserviceaccount.com" >/dev/null 2>&1 ||
    gcloud iam service-accounts create "$name" --display-name "${sa#*:}"
done

echo "== Identidad federada (OIDC de GitHub, solo este repositorio)"
gcloud iam workload-identity-pools describe github --location global >/dev/null 2>&1 ||
  gcloud iam workload-identity-pools create github --location global --display-name "GitHub Actions"
gcloud iam workload-identity-pools providers describe github-oidc --workload-identity-pool github --location global >/dev/null 2>&1 ||
  gcloud iam workload-identity-pools providers create-oidc github-oidc --workload-identity-pool github --location global \
    --issuer-uri https://token.actions.githubusercontent.com \
    --attribute-mapping "google.subject=assertion.sub,attribute.repository=assertion.repository,attribute.ref=assertion.ref" \
    --attribute-condition "assertion.repository == '$GH_REPO'"
# solo un workflow que corre desde main puede tomar la identidad de despliegue
gcloud iam service-accounts add-iam-policy-binding "$DEPLOYER" --role roles/iam.workloadIdentityUser \
  --member "principalSet://iam.googleapis.com/$POOL/attribute.ref/refs/heads/main" >/dev/null

echo "== Permisos mínimos de la cuenta de despliegue"
gcloud storage buckets add-iam-policy-binding "gs://$BUCKET" --member "serviceAccount:$DEPLOYER" \
  --role roles/storage.objectViewer >/dev/null
gcloud artifacts repositories add-iam-policy-binding "$AR" --location "$REGION" \
  --member "serviceAccount:$DEPLOYER" --role roles/artifactregistry.writer >/dev/null
# puede asignar la cuenta de ejecución a la revisión, sin tener sus permisos
gcloud iam service-accounts add-iam-policy-binding "$RUNTIME" --member "serviceAccount:$DEPLOYER" \
  --role roles/iam.serviceAccountUser >/dev/null
# el smoke test del laboratorio usa --impersonate-service-account sobre la misma cuenta, que pide getAccessToken
gcloud iam service-accounts add-iam-policy-binding "$DEPLOYER" --member "serviceAccount:$DEPLOYER" \
  --role roles/iam.serviceAccountTokenCreator >/dev/null
# run.developer crea y actualiza el servicio, pero no puede cambiar quién lo invoca
for role in roles/run.developer roles/run.invoker; do
  gcloud projects add-iam-policy-binding "$PROJECT" --member "serviceAccount:$DEPLOYER" --role "$role" --condition None >/dev/null
done
if [ -n "$INVOCADOR" ]; then
  gcloud projects add-iam-policy-binding "$PROJECT" --member "user:$INVOCADOR" --role roles/run.invoker --condition None >/dev/null
fi

echo "== Entorno production y variables del repo (no son secretos)"
gh api -X PUT "repos/$GH_REPO/environments/production" >/dev/null
BUNDLE_SHA256=$(python3 -c "import json; print(json.load(open('release/bundle.json'))['bundle_sha256'])")
for kv in GCP_PROJECT="$PROJECT" GCP_REGION="$REGION" RELEASE_BUCKET="$BUCKET" BUNDLE_SHA256="$BUNDLE_SHA256" \
          WIF_PROVIDER="$POOL/providers/github-oidc" DEPLOY_SA="$DEPLOYER" RUNTIME_SA="$RUNTIME"; do
  gh variable set "${kv%%=*}" -R "$GH_REPO" -e production -b "${kv#*=}"
done
echo "listo"
