import hashlib
import json
import os
from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
import skops.io
from fastapi import FastAPI

from app.schema import Prediction, WeatherDay
from src.features import INPUT_COLUMNS


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def load_release(root):
    manifest = json.loads((root / "manifest.json").read_text())
    model_path = root / "model.skops"
    # si el archivo no es el del manifiesto, la API no arranca
    if sha256(model_path) != manifest["model_sha256"]:
        raise RuntimeError("El hash del modelo no coincide con el manifiesto")
    # skops solo reconstruye los tipos declarados, no ejecuta código arbitrario como pickle
    model = skops.io.load(model_path, trusted=manifest["skops_trusted_types"])
    return model, manifest


@asynccontextmanager
async def lifespan(app):
    app.state.model, app.state.manifest = load_release(Path(os.getenv("RELEASE_DIR", "release")))
    yield


app = FastAPI(title="Rain Tomorrow API", version="1.0.0", lifespan=lifespan)


@app.get("/health")
def health():
    m = app.state.manifest
    return {"status": "ok", "model_name": m["model_name"], "model_version": m["model_version"],
            "run_id": m["run_id"], "model_sha256": m["model_sha256"]}


@app.post("/predict", response_model=Prediction)
def predict(day: WeatherDay):
    m = app.state.manifest
    row = day.model_dump()
    row["Date"] = row["Date"].isoformat()
    frame = pd.DataFrame([row], columns=INPUT_COLUMNS)
    probability = float(app.state.model.predict_proba(frame)[0, 1])
    return Prediction(
        rain_tomorrow="Yes" if probability >= m["threshold"] else "No",
        probability=round(probability, 4),
        threshold=m["threshold"],
        model_name=m["model_name"],
        model_version=m["model_version"],
    )
