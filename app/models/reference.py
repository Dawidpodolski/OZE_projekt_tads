from decimal import Decimal

from sqlalchemy import CheckConstraint, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db

class LoadProfile(db.Model):
    __tablename__ = "load_profile"
    __table_args__ = (
    CheckConstraint("hour >= 0 AND hour <= 23", name="ck_load_profile_hour"),
    CheckConstraint("day_type IN ('workday', 'weekend')", name="ck_load_profile_day_type"),
    CheckConstraint("share >= 0 AND share <= 1", name="ck_load_profile_share"),
)

    day_type: Mapped[str] = mapped_column(String(10), primary_key=True)
    hour: Mapped[int] = mapped_column(primary_key=True)
    share: Mapped[Decimal] = mapped_column(Numeric(6, 5))
