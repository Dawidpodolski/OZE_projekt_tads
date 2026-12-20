from datetime import datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, Float, ForeignKey, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db

class RceQuarter(db.Model):
    __tablename__ = "rce_quarter"

    dtime_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    business_date: Mapped[Date] = mapped_column(Date, index=True)
    period: Mapped[str] = mapped_column(String(20))
    rce_pln: Mapped[Decimal | None] = mapped_column(Numeric(10,2))
    publication_ts_utc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class WeatherCell(db.Model):
    __tablename__ = "weather_cell"
    __table_args__ = (UniqueConstraint("latitude", "longitude", name="uq_weather_cell_lat_lon"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    latitude: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    longitude: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    hourly: Mapped[list["WeatherHourly"]] = relationship(back_populates="weather_cell", cascade="all, delete-orphan")
    forecasts: Mapped[list["WeatherForecastHourly"]] = relationship(back_populates="weather_cell", cascade="all, delete-orphan")
    installations: Mapped[list["Installation"]] = relationship(back_populates="weather_cell")


class WeatherHourly(db.Model):
    __tablename__ = "weather_hourly"

    weather_cell_id: Mapped[int] = mapped_column(ForeignKey("weather_cell.id"), primary_key=True)
    ts_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    shortwave_radiation: Mapped[float | None] = mapped_column(Float)
    cloud_cover: Mapped[float | None] = mapped_column(Float)
    temperature_2m: Mapped[float | None] = mapped_column(Float)

    weather_cell: Mapped["WeatherCell"] = relationship(back_populates="hourly")


class WeatherForecastHourly(db.Model):
    __tablename__ = "weather_forecast_hourly"

    weather_cell_id: Mapped[int] = mapped_column(ForeignKey("weather_cell.id"), primary_key=True)
    ts_utc: Mapped[datetime] = mapped_column(DateTime(timezone=True), primary_key=True)
    shortwave_radiation: Mapped[float | None] = mapped_column(Float)
    cloud_cover: Mapped[float | None] = mapped_column(Float)
    temperature_2m: Mapped[float | None] = mapped_column(Float)
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    weather_cell: Mapped["WeatherCell"] = relationship(back_populates="forecasts")
    


