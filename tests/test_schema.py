"""Pruebas del contrato de entrada. No necesitan el modelo, así que corren en CI con cualquier cambio de código."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.main import app
from app.schema import Prediction, WeatherDay

VALID = {
    "Date": "2026-06-10", "Location": "Sydney", "MinTemp": 11.2, "MaxTemp": 16.8, "Rainfall": 12.4,
    "Evaporation": 1.8, "Sunshine": 0.6, "WindGustDir": "S", "WindGustSpeed": 54.0, "WindDir9am": "SSW",
    "WindDir3pm": "S", "WindSpeed9am": 20.0, "WindSpeed3pm": 30.0, "Humidity9am": 93.0, "Humidity3pm": 88.0,
    "Pressure9am": 1008.1, "Pressure3pm": 1006.9, "Cloud9am": 8.0, "Cloud3pm": 8.0, "Temp9am": 12.5,
    "Temp3pm": 15.1, "RainToday": "Yes",
}


def test_valid_full_record():
    assert WeatherDay(**VALID).Location == "Sydney"


def test_only_required_fields():
    day = WeatherDay(Date="2026-07-01", Location="Perth")
    assert day.Humidity3pm is None and day.RainToday is None


def test_schema_has_the_22_weatheraus_columns():
    assert len(WeatherDay.model_fields) == 22
    assert set(WeatherDay.model_json_schema()["required"]) == {"Date", "Location"}


@pytest.mark.parametrize("change", [
    {"Humidity3pm": 140}, {"Humidity9am": -1}, {"Rainfall": -1}, {"Cloud9am": 12}, {"Sunshine": 30},
    {"Pressure9am": 700}, {"Location": "Quito"}, {"WindGustDir": "NORTE"}, {"RainToday": "Si"},
    {"Date": "2026-13-40"}, {"Pressure9am": "alta"}, {"MinTemp": 30, "MaxTemp": 20}, {"Humedad": 50},
    {"MinTemp": float("nan")},
])
def test_invalid_records(change):
    with pytest.raises(ValidationError):
        WeatherDay(**{**VALID, **change})


def test_prediction_contract():
    p = Prediction(rain_tomorrow="Yes", probability=0.9, threshold=0.29, model_name="rain-tomorrow", model_version="1")
    assert set(p.model_dump()) == {"rain_tomorrow", "probability", "threshold", "model_name", "model_version"}
    with pytest.raises(ValidationError):
        Prediction(rain_tomorrow="Maybe", probability=1.5, threshold=0.29, model_name="x", model_version="1")


def test_openapi_exposes_both_endpoints():
    spec = app.openapi()
    assert "get" in spec["paths"]["/health"] and "post" in spec["paths"]["/predict"]


def test_request_rejected_before_reaching_the_model():
    # sin entrar al lifespan no se carga ningún modelo; aun así FastAPI responde 422 a una entrada inválida
    client = TestClient(app)
    r = client.post("/predict", json={**VALID, "Humidity3pm": 140})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "Humidity3pm"]


def test_release_example_matches_contract():
    path = Path("release/input_example.json")
    if not path.exists():
        pytest.skip("release/ no restaurado")
    for record in json.loads(path.read_text()):
        WeatherDay(**record)
