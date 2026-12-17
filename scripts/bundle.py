"""Empaqueta el release en un zip determinista y calcula su SHA256.

Uso: python scripts/bundle.py
Lee release/ (modelo, manifiesto, ejemplo) y requirements-serving.lock. Escribe dist/release-bundle.zip y
release/bundle.json, que es lo que se versiona en git: el hash del bundle y de cada archivo.
Con los mismos archivos el zip sale byte a byte igual, así que el hash no depende de cuándo se arme.
"""

import hashlib
import json
import zipfile
from pathlib import Path

FILES = ["release/model.skops", "release/manifest.json", "release/input_example.json", "requirements-serving.lock"]
FIXED_TIME = (2026, 1, 1, 0, 0, 0)


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def build(out="dist/release-bundle.zip"):
    manifest = json.loads(Path("release/manifest.json").read_text())
    model = Path("release/model.skops").read_bytes()
    if sha256(model) != manifest["model_sha256"]:
        raise ValueError("release/model.skops no coincide con el manifiesto")

    Path(out).parent.mkdir(exist_ok=True)
    files = {}
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for name in FILES:
            data = Path(name).read_bytes()
            info = zipfile.ZipInfo(Path(name).name, date_time=FIXED_TIME)
            info.external_attr = 0o644 << 16
            z.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
            files[Path(name).name] = sha256(data)

    bundle = {
        "bundle_sha256": sha256(Path(out).read_bytes()),
        "object": None,
        "model_name": manifest["model_name"],
        "model_version": manifest["model_version"],
        "run_id": manifest["run_id"],
        "files": files,
    }
    bundle["object"] = f"releases/{bundle['bundle_sha256']}.zip"
    Path("release/bundle.json").write_text(json.dumps(bundle, indent=2) + "\n")
    return bundle


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
