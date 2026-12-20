import json
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from app.models import WeatherCell
from app.services import weather_client
from app.services.weather_client import (
    ARCHIVE_URL,
    FORECAST_URL,
    VARIABLES,
    fetch_archive,
    fetch_cells,
    fetch_forecast,
    location_rows,
    parse_open_meteo_time,
)

FIXTURES = Path(__file__).parent / "fixtures"
SESSION = object()


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def make_cell(cell_id, latitude, longitude):
    return WeatherCell(id=cell_id, latitude=Decimal(latitude), longitude=Decimal(longitude))


def make_location(times, value=1.0):
    return {"hourly": {"time": times, **{name: [value] * len(times) for name in VARIABLES}}}


POZNAN = make_cell(1, "52.50", "17.00")
KRAKOW = make_cell(2, "50.00", "20.00")


@pytest.fixture
def fake_get_json(monkeypatch):
    responses = []
    calls = []

    def fake(session, url, params=None):
        calls.append({"session": session, "url": url, "params": params})
        return responses.pop(0)

    monkeypatch.setattr(weather_client, "get_json", fake)
    return responses, calls


def test_parse_open_meteo_time_returns_utc():
    assert parse_open_meteo_time("2025-06-15T13:00") == datetime(2025, 6, 15, 13, 0, tzinfo=timezone.utc)


def test_location_rows_from_fixture():
    location = load_fixture("openmeteo_archive_2025-06-15.json")[0]
    hourly = location["hourly"]

    rows = location_rows(POZNAN, location)

    assert len(rows) == len(hourly["time"]) == 24
    for index, row in enumerate(rows):
        assert set(row) == {"weather_cell_id", "ts_utc", *VARIABLES}
        assert row["weather_cell_id"] == POZNAN.id
        assert row["ts_utc"] == parse_open_meteo_time(hourly["time"][index])
        assert row["ts_utc"].tzinfo == timezone.utc
        for name in VARIABLES:
            assert row[name] == hourly[name][index]


def test_location_rows_keeps_missing_values():
    location = {
        "hourly": {
            "time": ["2025-06-15T00:00"],
            "shortwave_radiation": [None],
            "cloud_cover": [None],
            "temperature_2m": [None],
        }
    }

    row = location_rows(POZNAN, location)[0]

    assert all(row[name] is None for name in VARIABLES)


def test_location_rows_without_hours_gives_no_rows():
    assert location_rows(POZNAN, make_location([])) == []


def test_fetch_cells_builds_params_for_batch(fake_get_json):
    responses, calls = fake_get_json
    responses.append([make_location(["2025-06-15T00:00"]), make_location(["2025-06-15T00:00"])])

    fetch_cells(SESSION, "https://example.test/api", [POZNAN, KRAKOW], {"extra": "x"})

    assert calls == [
        {
            "session": SESSION,
            "url": "https://example.test/api",
            "params": {
                "latitude": "52.50,50.00",
                "longitude": "17.00,20.00",
                "hourly": "shortwave_radiation,cloud_cover,temperature_2m",
                "timezone": "GMT",
                "extra": "x",
            },
        }
    ]


def test_fetch_cells_assigns_locations_to_cells_in_order(fake_get_json):
    responses, _ = fake_get_json
    responses.append(
        [make_location(["2025-06-15T00:00"], 10.0), make_location(["2025-06-15T00:00"], 20.0)]
    )

    rows = fetch_cells(SESSION, ARCHIVE_URL, [POZNAN, KRAKOW], {})

    assert [(row["weather_cell_id"], row["temperature_2m"]) for row in rows] == [(1, 10.0), (2, 20.0)]


def test_fetch_cells_accepts_single_location_as_dict(fake_get_json):
    responses, _ = fake_get_json
    location = load_fixture("openmeteo_archive_single_2025-06-15.json")
    responses.append(location)

    rows = fetch_cells(SESSION, ARCHIVE_URL, [POZNAN], {})

    assert len(rows) == len(location["hourly"]["time"])
    assert {row["weather_cell_id"] for row in rows} == {POZNAN.id}


def test_fetch_cells_splits_cells_into_batches(monkeypatch, fake_get_json):
    responses, calls = fake_get_json
    monkeypatch.setattr(weather_client, "BATCH_SIZE", 2)
    cells = [make_cell(cell_id, f"{50 + cell_id}.00", "17.00") for cell_id in range(1, 6)]
    responses.extend(
        [
            [make_location(["2025-06-15T00:00"])] * 2,
            [make_location(["2025-06-15T00:00"])] * 2,
            [make_location(["2025-06-15T00:00"])],
        ]
    )

    rows = fetch_cells(SESSION, ARCHIVE_URL, cells, {})

    assert [call["params"]["latitude"] for call in calls] == ["51.00,52.00", "53.00,54.00", "55.00"]
    assert [row["weather_cell_id"] for row in rows] == [1, 2, 3, 4, 5]


def test_fetch_cells_without_cells_makes_no_requests(fake_get_json):
    _, calls = fake_get_json

    assert fetch_cells(SESSION, ARCHIVE_URL, [], {}) == []
    assert calls == []


@pytest.mark.parametrize("returned", [1, 3])
def test_fetch_cells_rejects_wrong_number_of_locations(fake_get_json, returned):
    responses, _ = fake_get_json
    responses.append([make_location(["2025-06-15T00:00"])] * returned)

    with pytest.raises(ValueError, match=f"{returned} lokalizacji dla paczki 2 komórek"):
        fetch_cells(SESSION, ARCHIVE_URL, [POZNAN, KRAKOW], {})


def test_fetch_archive_uses_archive_url_and_dates(fake_get_json):
    responses, calls = fake_get_json
    responses.append(load_fixture("openmeteo_archive_2025-06-15.json"))

    rows = fetch_archive(SESSION, [POZNAN, KRAKOW], date(2025, 6, 15), date(2025, 6, 16))

    assert calls[0]["url"] == ARCHIVE_URL
    assert calls[0]["params"]["start_date"] == "2025-06-15"
    assert calls[0]["params"]["end_date"] == "2025-06-16"
    assert "forecast_days" not in calls[0]["params"]
    assert len(rows) == 48
    assert [row["weather_cell_id"] for row in rows[::24]] == [POZNAN.id, KRAKOW.id]


def test_fetch_forecast_uses_forecast_url_and_default_days(fake_get_json):
    responses, calls = fake_get_json
    responses.append(load_fixture("openmeteo_forecast.json"))

    rows = fetch_forecast(SESSION, [POZNAN, KRAKOW])

    assert calls[0]["url"] == FORECAST_URL
    assert calls[0]["params"]["forecast_days"] == 2
    assert "start_date" not in calls[0]["params"]
    assert len(rows) == 96
    assert [row["weather_cell_id"] for row in rows[::48]] == [POZNAN.id, KRAKOW.id]


def test_fetch_forecast_passes_custom_days(fake_get_json):
    responses, calls = fake_get_json
    responses.append([make_location(["2025-06-15T00:00"])])

    fetch_forecast(SESSION, [POZNAN], days=5)

    assert calls[0]["params"]["forecast_days"] == 5
