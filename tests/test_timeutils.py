from datetime import date, datetime, timezone
import pytest
from app.services.timeutils import (
    expected_quarters,
    hour_ending,
    local_day_bounds_utc,
    parse_pse_utc,
)


@pytest.mark.parametrize(
    ("business_date", "expected"),
    [
        (date(2025, 3, 30), 92),
        (date(2025, 6, 15), 96),
        (date(2025, 10, 26), 100),
    ],


)
def test_expected_quarters(business_date, expected):
    assert expected_quarters(business_date) == expected


@pytest.mark.parametrize(
    ("dtime_utc", "expected"),
    [
        (datetime(2025, 6, 15, 11, 15, tzinfo=timezone.utc), datetime(2025, 6 ,15, 12, 00, tzinfo=timezone.utc)),
        (datetime(2025, 6, 15, 12, 00, tzinfo=timezone.utc), datetime(2025, 6 ,15, 12, 00, tzinfo=timezone.utc)),
        (datetime(2025, 6, 15, 12, 15, tzinfo=timezone.utc), datetime(2025, 6 ,15, 13, 00, tzinfo=timezone.utc)),
    ]
)
def test_hour_ending(dtime_utc, expected):
    assert hour_ending(dtime_utc) == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("2025-06-15 12:00:00", datetime(2025, 6, 15, 12, 0, 0, tzinfo=timezone.utc)),
        ("2025-01-01 00:15:00", datetime(2025, 1, 1, 0, 15, 0, tzinfo=timezone.utc)),
        ("2025-12-31 23:45:30", datetime(2025, 12, 31, 23, 45, 30, tzinfo=timezone.utc)),
    ],
)
def test_parse_pse_utc(value, expected):
    result = parse_pse_utc(value)
    assert result == expected
    assert result.tzinfo == timezone.utc


@pytest.mark.parametrize(
    "value",
    ["2025-06-15T12:00:00", "2025-06-15 12:00", "15-06-2025 12:00:00", ""],
)
def test_parse_pse_utc_invalid_format(value):
    with pytest.raises(ValueError):
        parse_pse_utc(value)


@pytest.mark.parametrize(
    ("day", "expected_start", "expected_end"),
    [
        (
            date(2025, 1, 15),
            datetime(2025, 1, 14, 23, 0, tzinfo=timezone.utc),
            datetime(2025, 1, 15, 23, 0, tzinfo=timezone.utc),
        ),
        (
            date(2025, 6, 15),
            datetime(2025, 6, 14, 22, 0, tzinfo=timezone.utc),
            datetime(2025, 6, 15, 22, 0, tzinfo=timezone.utc),
        ),
        (
            date(2025, 3, 30),
            datetime(2025, 3, 29, 23, 0, tzinfo=timezone.utc),
            datetime(2025, 3, 30, 22, 0, tzinfo=timezone.utc),
        ),
        (
            date(2025, 10, 26),
            datetime(2025, 10, 25, 22, 0, tzinfo=timezone.utc),
            datetime(2025, 10, 26, 23, 0, tzinfo=timezone.utc),
        ),
    ],
)
def test_local_day_bounds_utc(day, expected_start, expected_end):
    start, end = local_day_bounds_utc(day)
    assert start == expected_start
    assert end == expected_end
    assert start.tzinfo == timezone.utc
    assert end.tzinfo == timezone.utc

