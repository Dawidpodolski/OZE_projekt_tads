from decimal import Decimal

import pytest
from sqlalchemy import func, select

from app.extensions import db
from app.models import WeatherCell
from app.services.grid import get_or_create_cell, snap


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        (52.41, Decimal("52.50")),
        (16.93, Decimal("17.00")),
        (52.125, Decimal("52.25")),
    ],
)
def test_snap(value, expected):
    assert snap(value) == expected


def test_get_or_create_cell_reuses_existing_cell(app):
    first = get_or_create_cell(52.41, 16.93)
    second = get_or_create_cell(52.45, 17.05)

    assert first.id == second.id
    assert db.session.scalar(select(func.count()).select_from(WeatherCell)) == 1
