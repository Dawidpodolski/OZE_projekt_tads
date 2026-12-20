import itertools
from datetime import date, datetime, timezone

import requests

from app.models import WeatherCell
from app.services.http import get_json


ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
VARIABLES = ("shortwave_radiation", "cloud_cover", "temperature_2m")
BATCH_SIZE = 20

def parse_open_meteo_time(value: str) -> datetime:
    dt = datetime.fromisoformat(value)
    return dt.replace(tzinfo=timezone.utc)

def location_rows(cell: WeatherCell, location: dict) -> list[dict]:
    hourly = location["hourly"]
    return [
        {
            "weather_cell_id": cell.id,
            "ts_utc": parse_open_meteo_time(time),
            **{name: hourly[name][index] for name in VARIABLES},
        }
        for index, time in enumerate(hourly["time"])
    ]

def fetch_cells(session: requests.Session, url: str, cells: list[WeatherCell], extra_params: dict) -> list[dict]:
    rows = []
    for batch in itertools.batched(cells, BATCH_SIZE):
        common = {
            "latitude": ",".join(str(cell.latitude) for cell in batch),
            "longitude": ",".join(str(cell.longitude) for cell in batch),
            "hourly": ",".join(VARIABLES),
            "timezone": "GMT",
        }
        data = get_json(session, url, {**common, **extra_params})
        locations = data if isinstance(data, list) else [data]
        if len(locations) != len(batch):
            raise ValueError(
                f"Open-Meteo zwrócił {len(locations)} lokalizacji dla paczki {len(batch)} komórek"
            )
        for cell, location in zip(batch, locations):
            rows.extend(location_rows(cell, location))
    return rows

def fetch_archive(session: requests.Session, cells: list[WeatherCell], start: date, end: date) -> list[dict]:
    return fetch_cells(session, ARCHIVE_URL, cells, {"start_date": str(start), "end_date": str(end)})

def fetch_forecast(session: requests.Session, cells: list[WeatherCell], days: int = 2) -> list[dict]:
    return fetch_cells(session, FORECAST_URL, cells, {"forecast_days": days})