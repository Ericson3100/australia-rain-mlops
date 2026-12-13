"""Arma release/ para la API: modelo, ejemplo de entrada y manifiesto.

Uso: python scripts/prepare_release.py [commit]
Lee la versión del Registry de reports/registry.json (notebook 08). Si no se pasa el commit, usa git HEAD.
"""

import hashlib
import json
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def locked_versions(lock="requirements-serving.lock"):
    pins = {}
    for line in Path(lock).read_text().splitlines():
        if "==" in line and not line.startswith("#"):
            name, ver = line.split(";")[0].strip().split("==")
            pins[name] = ver
    return pins


def prepare(commit=None):
    registry = json.loads(Path("reports/registry.json").read_text())
    meta = json.loads(Path("exports/metadata.json").read_text())
    data = Path("data/raw/weatherAUS.csv")
    if data.exists() and sha256(data) != meta["dataset_sha256"]:
        raise ValueError("El dataset no es el que se usó para entrenar")
    if sha256("exports/model/model.skops") != registry["model_sha256"]:
        raise ValueError("exports/model no coincide con la versión registrada")

    target = Path("release")
    target.mkdir(exist_ok=True)
    shutil.copy2("exports/model/model.skops", target / "model.skops")
    example = json.loads(Path("exports/example_input.json").read_text())["records"]
    (target / "input_example.json").write_text(json.dumps(example, indent=2))

    if commit is None:
        git = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True)
        commit = git.stdout.strip() if git.returncode == 0 else None
    pins = locked_versions()
    manifest = {
        "model_name": registry["model_name"],
        "model_version": str(registry["version"]),
        "registry_uri": f"models:/{registry['model_name']}/{registry['version']}",
        "run_id": registry["run_id"],
        "run_name": meta["run_name"],
        "algorithm": meta["algorithm"],
        "model_sha256": sha256(target / "model.skops"),
        "dataset_sha256": meta["dataset_sha256"],
        "dataset_dvc_md5": registry["dataset_dvc_md5"],
        "threshold": meta["threshold"],
        "val_pr_auc": meta["val_pr_auc"],
        "test": {k: meta["test"][k] for k in ("test_pr_auc", "test_roc_auc", "test_thr_f1", "test_thr_precision", "test_thr_recall")},
        "training_commit": registry["training_commit"],
        "code_commit": commit or "sin commit",
        "skops_trusted_types": meta["skops_trusted_types"],
        "python": platform.python_version(),
        "dependencies": {k: pins[k] for k in ("scikit-learn", "numpy", "scipy", "pandas", "skops", "fastapi", "pydantic", "uvicorn") if k in pins},
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    (target / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return manifest


if __name__ == "__main__":
    print(json.dumps(prepare(sys.argv[1] if len(sys.argv) > 1 else None), indent=2))
