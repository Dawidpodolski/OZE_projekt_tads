from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select

from app.extensions import db
from app.models import WeatherCell

GRID_STEP = Decimal("0.25")


def snap(value: Decimal | float) -> Decimal:
    steps = (Decimal(str(value)) / GRID_STEP).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return (steps * GRID_STEP).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def get_or_create_cell(latitude: Decimal | float, longitude: Decimal | float) -> WeatherCell:
    lat = snap(latitude)
    lon = snap(longitude)
    cell = db.session.scalar(
        select(WeatherCell).where(WeatherCell.latitude == lat, WeatherCell.longitude == lon)
    )
    if cell is None:
        cell = WeatherCell(latitude=lat, longitude=lon)
        db.session.add(cell)
        db.session.flush()
    return cell
