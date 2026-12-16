from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db

class Installation(db.Model):
    __tablename__ = "installation"

    id: Mapped[int] = mapped_column(primary_key=True)
    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    weather_cell_id: Mapped[int] = mapped_column(ForeignKey("weather_cell.id"), index=True)
    name: Mapped[str] = mapped_column(String(100))
    place_name: Mapped[str | None] = mapped_column(String(200))
    latitude: Mapped[Decimal] = mapped_column(Numeric(8, 5))
    longitude: Mapped[Decimal] = mapped_column(Numeric(8, 5))
    pv_kwp: Mapped[Decimal] = mapped_column(Numeric(6, 2))
    performance_ratio: Mapped[Decimal] = mapped_column(Numeric(3, 2), default=Decimal("0.80"))
    battery_capacity_kwh: Mapped[Decimal] = mapped_column(Numeric(6, 2), default=Decimal("0"))
    battery_power_kw: Mapped[Decimal] = mapped_column(Numeric(6, 2))
    battery_efficiency: Mapped[Decimal] = mapped_column(Numeric(3, 2), default=Decimal("0.90"))
    annual_consumption_kwh: Mapped[int] = mapped_column()
    tariff_pln_kwh: Mapped[Decimal] = mapped_column(Numeric(6, 4))
    battery_cost_pln: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    owner: Mapped["User"] = relationship(back_populates="installations")
    weather_cell: Mapped["WeatherCell"] = relationship(back_populates="installations")
