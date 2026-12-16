from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db

class PriceHourly(db.Model):
    __tablename__ = "price_hourly"
    __table_args__ = (CheckConstraint("quarters >= 1 AND quarters <= 4", name="ck_price_hourly_quarters"),)

    ts_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    business_date: Mapped[date] = mapped_column(Date, index=True)
    rce_avg_pln_mwh: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    quarters: Mapped[int] = mapped_column()
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
