"""Verifica un bundle descargado y lo desempaqueta en release/.

Uso: python scripts/restore.py <ruta al zip>
Compara el SHA256 del zip con release/bundle.json, el de cada archivo con la lista del bundle y el del modelo
con el manifiesto. Si algo no coincide, termina con error y no escribe nada.
"""

import hashlib
import json
import sys
import zipfile
from pathlib import Path


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def restore(path, target="release"):
    expected = json.loads(Path("release/bundle.json").read_text())
    data = Path(path).read_bytes()
    if sha256(data) != expected["bundle_sha256"]:
        raise SystemExit(f"SHA256 del bundle distinto: {sha256(data)} != {expected['bundle_sha256']}")

    with zipfile.ZipFile(path) as z:
        contents = {n: z.read(n) for n in z.namelist()}
    if set(contents) != set(expected["files"]):
        raise SystemExit(f"Archivos inesperados en el bundle: {sorted(contents)}")
    for name, blob in contents.items():
        if sha256(blob) != expected["files"][name]:
            raise SystemExit(f"SHA256 distinto en {name}")
    manifest = json.loads(contents["manifest.json"])
    if sha256(contents["model.skops"]) != manifest["model_sha256"]:
        raise SystemExit("El modelo no coincide con su manifiesto")

    out = Path(target)
    out.mkdir(exist_ok=True)
    for name in ("model.skops", "manifest.json", "input_example.json"):
        (out / name).write_bytes(contents[name])
    return {"bundle_sha256": expected["bundle_sha256"], "model_version": manifest["model_version"],
            "run_id": manifest["run_id"], "model_sha256": manifest["model_sha256"]}


if __name__ == "__main__":
    print(json.dumps(restore(sys.argv[1]), indent=2))
