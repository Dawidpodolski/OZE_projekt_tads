import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.services import pse_client
from app.services.pse_client import PSE_BASE, fetch_rce, fetch_report
from app.services.schemas import RceRow

FIXTURES = Path(__file__).parent / "fixtures"
SESSION = object()


def load_pages(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


@pytest.fixture
def fake_get_json(monkeypatch):
    calls = []
    pages = []

    def fake(session, url, params=None):
        calls.append({"session": session, "url": url, "params": params})
        return pages.pop(0)

    monkeypatch.setattr(pse_client, "get_json", fake)
    return pages, calls


def test_fetch_report_single_page(fake_get_json):
    pages, calls = fake_get_json
    pages.append({"value": [{"a": 1}, {"a": 2}]})

    rows = fetch_report(SESSION, "rce-pln", date(2025, 6, 1), date(2025, 6, 30))

    assert rows == [{"a": 1}, {"a": 2}]
    assert calls == [
        {
            "session": SESSION,
            "url": f"{PSE_BASE}/rce-pln",
            "params": {"$filter": "business_date ge '2025-06-01' and business_date le '2025-06-30'"},
        }
    ]


def test_fetch_report_follows_next_link_without_params(fake_get_json):
    pages, calls = fake_get_json
    pages.extend(
        [
            {"value": [{"a": 1}], "nextLink": "https://example.test/page2"},
            {"value": [{"a": 2}], "nextLink": "https://example.test/page3"},
            {"value": [{"a": 3}]},
        ]
    )

    rows = fetch_report(SESSION, "rce-pln", date(2025, 6, 1), date(2025, 6, 30))

    assert rows == [{"a": 1}, {"a": 2}, {"a": 3}]
    assert [call["url"] for call in calls] == [
        f"{PSE_BASE}/rce-pln",
        "https://example.test/page2",
        "https://example.test/page3",
    ]
    assert [call["params"] for call in calls[1:]] == [None, None]


def test_fetch_report_works_for_other_reports(fake_get_json):
    pages, calls = fake_get_json
    pages.append({"value": []})

    fetch_report(SESSION, "poze-redoze", date(2025, 3, 30), date(2025, 3, 30))

    assert calls[0]["url"] == f"{PSE_BASE}/poze-redoze"
    assert calls[0]["params"] == {"$filter": "business_date ge '2025-03-30' and business_date le '2025-03-30'"}


def test_fetch_report_page_without_value_gives_no_rows(fake_get_json):
    pages, _ = fake_get_json
    pages.append({})

    assert fetch_report(SESSION, "rce-pln", date(2025, 6, 1), date(2025, 6, 1)) == []


@pytest.mark.parametrize(
    ("day", "expected_rows"),
    [
        (date(2025, 3, 30), 92),
        (date(2025, 6, 15), 96),
        (date(2025, 10, 26), 100),
    ],
)
def test_fetch_rce_validates_fixture_rows(fake_get_json, day, expected_rows):
    pages, calls = fake_get_json
    pages.extend(load_pages(f"pse_rce-pln_{day}.json"))

    rows = fetch_rce(SESSION, day, day)

    assert len(rows) == expected_rows
    assert all(isinstance(row, RceRow) for row in rows)
    assert all(row.business_date == day for row in rows)
    assert calls[0]["url"] == f"{PSE_BASE}/rce-pln"


def test_fetch_rce_converts_types_and_ignores_extra_fields(fake_get_json):
    pages, _ = fake_get_json
    fixture_pages = load_pages("pse_rce-pln_2025-06-15.json")
    raw = fixture_pages[0]["value"][0]
    pages.extend(fixture_pages)

    first = fetch_rce(SESSION, date(2025, 6, 15), date(2025, 6, 15))[0]

    assert first.dtime_utc == raw["dtime_utc"]
    assert first.period == raw["period"]
    assert first.business_date == date.fromisoformat(raw["business_date"])
    assert isinstance(first.rce_pln, Decimal)
    assert first.rce_pln == Decimal(str(raw["rce_pln"]))
    assert first.publication_ts_utc == raw["publication_ts_utc"]
    assert not hasattr(first, "dtime")
    assert not hasattr(first, "period_utc")


def test_fetch_rce_accepts_missing_price_and_publication(fake_get_json):
    pages, _ = fake_get_json
    pages.append(
        {
            "value": [
                {
                    "dtime_utc": "2025-06-14 22:15:00",
                    "period": "00:00 - 00:15",
                    "business_date": "2025-06-15",
                    "rce_pln": None,
                }
            ]
        }
    )

    row = fetch_rce(SESSION, date(2025, 6, 15), date(2025, 6, 15))[0]

    assert row.rce_pln is None
    assert row.publication_ts_utc is None


VALID_ROW = {
    "dtime_utc": "2025-06-14 22:15:00",
    "period": "00:00 - 00:15",
    "business_date": "2025-06-15",
    "rce_pln": 1,
}


@pytest.mark.parametrize(
    ("changes", "removed", "bad_field"),
    [
        ({}, "dtime_utc", "dtime_utc"),
        ({"business_date": "nie-data"}, None, "business_date"),
        ({"rce_pln": "abc"}, None, "rce_pln"),
    ],
)
def test_fetch_rce_rejects_invalid_row(fake_get_json, changes, removed, bad_field):
    pages, _ = fake_get_json
    row = {**VALID_ROW, **changes}
    row.pop(removed, None)
    pages.append({"value": [row]})

    with pytest.raises(ValidationError) as error:
        fetch_rce(SESSION, date(2025, 6, 15), date(2025, 6, 15))

    assert [item["loc"] for item in error.value.errors()] == [(bad_field,)]
