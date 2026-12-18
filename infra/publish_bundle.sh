#!/bin/bash
# Publica el bundle en el bucket privado. No sobrescribe: si ese hash ya está publicado, no hace nada.
# Uso: bash infra/publish_bundle.sh <PROJECT_ID>
set -euo pipefail
PROJECT=${1:?Falta PROJECT_ID}
python scripts/bundle.py >/dev/null
OBJECT=$(python -c "import json; print(json.load(open('release/bundle.json'))['object'])")
DEST="gs://$PROJECT-release/$OBJECT"
if gcloud storage objects describe "$DEST" >/dev/null 2>&1; then
  echo "ya publicado: $DEST"
else
  # --if-generation-match=0 hace que la subida falle si el objeto aparece mientras tanto
  gcloud storage cp dist/release-bundle.zip "$DEST" --if-generation-match=0
fi
gcloud storage objects describe "$DEST" --format 'table(name, size, md5_hash, creation_time)'
