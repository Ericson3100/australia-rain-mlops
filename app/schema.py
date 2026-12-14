from datetime import date
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

LocationName = Literal[
    "Adelaide", "Albany", "Albury", "AliceSprings", "BadgerysCreek", "Ballarat", "Bendigo", "Brisbane",
    "Cairns", "Canberra", "Cobar", "CoffsHarbour", "Dartmoor", "Darwin", "GoldCoast", "Hobart", "Katherine",
    "Launceston", "Melbourne", "MelbourneAirport", "Mildura", "Moree", "MountGambier", "MountGinini",
    "Newcastle", "Nhil", "NorahHead", "NorfolkIsland", "Nuriootpa", "PearceRAAF", "Penrith", "Perth",
    "PerthAirport", "Portland", "Richmond", "Sale", "SalmonGums", "Sydney", "SydneyAirport", "Townsville",
    "Tuggeranong", "Uluru", "WaggaWagga", "Walpole", "Watsonia", "Williamtown", "Witchcliffe", "Wollongong",
    "Woomera",
]
WindDir = Literal["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE", "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]



class WeatherDay(BaseModel):
    """Mediciones de un día en una estación. Mismas columnas que weatherAUS, sin RainTomorrow."""

    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)

    # rangos físicos posibles, más amplios que los de entrenamiento; los numéricos son opcionales
    # porque varias estaciones no tienen todos los sensores y el pipeline los imputa

    Date: date
    Location: LocationName
    MinTemp: Optional[float] = Field(None, ge=-30, le=60)
    MaxTemp: Optional[float] = Field(None, ge=-30, le=60)
    Rainfall: Optional[float] = Field(None, ge=0, le=1000, description="mm en las 24 h hasta las 9 am")
    Evaporation: Optional[float] = Field(None, ge=0, le=200)
    Sunshine: Optional[float] = Field(None, ge=0, le=24, description="horas de sol")
    WindGustDir: Optional[WindDir] = None
    WindGustSpeed: Optional[float] = Field(None, ge=0, le=300, description="km/h")
    WindDir9am: Optional[WindDir] = None
    WindDir3pm: Optional[WindDir] = None
    WindSpeed9am: Optional[float] = Field(None, ge=0, le=250)
    WindSpeed3pm: Optional[float] = Field(None, ge=0, le=250)
    Humidity9am: Optional[float] = Field(None, ge=0, le=100)
    Humidity3pm: Optional[float] = Field(None, ge=0, le=100)
    Pressure9am: Optional[float] = Field(None, ge=850, le=1100, description="hPa")
    Pressure3pm: Optional[float] = Field(None, ge=850, le=1100)
    Cloud9am: Optional[float] = Field(None, ge=0, le=9, description="octas (9 = cielo no visible)")
    Cloud3pm: Optional[float] = Field(None, ge=0, le=9)
    Temp9am: Optional[float] = Field(None, ge=-30, le=60)
    Temp3pm: Optional[float] = Field(None, ge=-30, le=60)
    RainToday: Optional[Literal["Yes", "No"]] = None

    @model_validator(mode="after")
    def check_temps(self):
        if self.MinTemp is not None and self.MaxTemp is not None and self.MaxTemp < self.MinTemp:
            raise ValueError("MaxTemp no puede ser menor que MinTemp")
        return self


class Prediction(BaseModel):
    rain_tomorrow: Literal["Yes", "No"]
    probability: float = Field(ge=0, le=1)
    threshold: float
    model_name: str
    model_version: str
