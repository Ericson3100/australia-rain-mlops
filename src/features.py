import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, TransformerMixin

INPUT_COLUMNS = [
    "Date", "Location", "MinTemp", "MaxTemp", "Rainfall", "Evaporation", "Sunshine",
    "WindGustDir", "WindGustSpeed", "WindDir9am", "WindDir3pm", "WindSpeed9am",
    "WindSpeed3pm", "Humidity9am", "Humidity3pm", "Pressure9am", "Pressure3pm",
    "Cloud9am", "Cloud3pm", "Temp9am", "Temp3pm", "RainToday",
]
CATEGORICAL = ["Location", "WindGustDir", "WindDir9am", "WindDir3pm"]
RAW_NUMERIC = [c for c in INPUT_COLUMNS if c not in CATEGORICAL + ["Date", "RainToday"]]
NEW_FEATURES = ["month_sin", "month_cos", "TempRange", "TempDelta", "PressureDelta", "HumidityDelta"]
NUMERIC = RAW_NUMERIC + ["RainToday"] + NEW_FEATURES


class WeatherFeatures(BaseEstimator, TransformerMixin):
    """Features del mismo día. No aprende nada en fit, así que no puede filtrar información."""

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = pd.DataFrame(X)[INPUT_COLUMNS].copy()
        month = pd.to_datetime(X["Date"], errors="coerce").dt.month
        # mes cíclico para que diciembre y enero queden cerca
        X["month_sin"] = np.sin(2 * np.pi * month / 12)
        X["month_cos"] = np.cos(2 * np.pi * month / 12)
        X["TempRange"] = X["MaxTemp"] - X["MinTemp"]
        X["TempDelta"] = X["Temp3pm"] - X["Temp9am"]
        X["PressureDelta"] = X["Pressure3pm"] - X["Pressure9am"]
        X["HumidityDelta"] = X["Humidity3pm"] - X["Humidity9am"]
        X["RainToday"] = X["RainToday"].map({"Yes": 1.0, "No": 0.0})
        return X.drop(columns=["Date"])

    def get_feature_names_out(self, input_features=None):
        return np.array([c for c in INPUT_COLUMNS if c != "Date"] + NEW_FEATURES, dtype=object)
