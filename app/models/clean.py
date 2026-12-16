from datetime import datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.extensions import db

class RceQuarter(db.Model):
    __tablename__ = "rce_quarter"

    dtime_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    business_date: Mapped[datetime] = mapped_column(Date, index=True)
    period: Mapped[str] = mapped_column(String(20))
    rce_pln: Mapped[Decimal | None] = mapped_column(Numeric(10,2))
    publication_ts_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
