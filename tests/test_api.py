import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

SAMPLES = json.loads(Path("release/input_example.json").read_text())


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    manifest = json.loads(Path("release/manifest.json").read_text())
    assert body["status"] == "ok"
    assert body["model_version"] == manifest["model_version"]
    assert body["model_sha256"] == manifest["model_sha256"]


@pytest.mark.parametrize("sample", SAMPLES, ids=[s["Location"] for s in SAMPLES])
def test_predict_valid(client, sample):
    r = client.post("/predict", json=sample)
    assert r.status_code == 200
    body = r.json()
    assert body["rain_tomorrow"] in ("Yes", "No")
    assert 0 <= body["probability"] <= 1
    assert body["rain_tomorrow"] == ("Yes" if body["probability"] >= body["threshold"] else "No")
    assert body["model_version"] == client.get("/health").json()["model_version"]


def test_predict_matches_exported_output(client):
    expected = json.loads(Path("exports/example_output.json").read_text())["predictions"]
    for sample, exp in zip(SAMPLES, expected):
        body = client.post("/predict", json=sample).json()
        assert body["probability"] == pytest.approx(exp["probability"], abs=1e-4)
        assert body["rain_tomorrow"] == exp["rain_tomorrow"]


def test_only_required_fields(client):
    # una estación sin ningún sensor: el pipeline imputa todo
    r = client.post("/predict", json={"Date": "2026-07-01", "Location": "Perth"})
    assert r.status_code == 200


@pytest.mark.parametrize("change", [
    {"Humidity3pm": 140},
    {"Rainfall": -1},
    {"Cloud9am": 12},
    {"Location": "Quito"},
    {"WindGustDir": "NORTE"},
    {"RainToday": "Si"},
    {"Date": "2026-13-40"},
    {"Pressure9am": "alta"},
    {"MinTemp": 30, "MaxTemp": 20},
    {"Humedad": 50},
])
def test_predict_invalid(client, change):
    r = client.post("/predict", json={**SAMPLES[0], **change})
    assert r.status_code == 422


def test_missing_required(client):
    assert client.post("/predict", json={}).status_code == 422
    sample = {k: v for k, v in SAMPLES[0].items() if k != "Location"}
    assert client.post("/predict", json=sample).status_code == 422


def test_tampered_model_does_not_start(tmp_path, monkeypatch):
    for name in ("manifest.json", "model.skops"):
        shutil.copy2(Path("release") / name, tmp_path / name)
    with open(tmp_path / "model.skops", "ab") as f:
        f.write(b"0")
    monkeypatch.setenv("RELEASE_DIR", str(tmp_path))
    with pytest.raises(RuntimeError, match="hash"):
        with TestClient(app):
            pass
