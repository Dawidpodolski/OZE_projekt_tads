from datetime import date, datetime
from typing import Any

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db
from app.models.raw import JsonType

class PipelineRun(db.Model):
    __tablename__ = "pipeline_run"

    id: Mapped[int] = mapped_column(primary_key=True)
    job:Mapped[str] = mapped_column(String(50))
    date_from: Mapped[date | None] = mapped_column(Date)
    date_to:Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="running")
    rows_raw: Mapped[int] = mapped_column(default = 0)
    rows_upserted: Mapped[int] = mapped_column(default=0)
    rows_revised: Mapped[int] = mapped_column(default=0)
    error: Mapped[str | None] = mapped_column(Text)
    triggered_by:  Mapped[str] = mapped_column(String(50), default="cli")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_payloads: Mapped[list["RawPayload"]] = relationship(back_populates="run")
    dq_results: Mapped[list["DqResult"]] = relationship(back_populates="run", cascade="all, delete-orphan")


class DqResult(db.Model):
    __tablename__ = "dq_result"
    __table_args__ = (CheckConstraint("severity IN ('failed', 'warning')", name="ck_dq_result_severity"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("pipeline_run.id"), index=True)
    check_name: Mapped[str] = mapped_column(String(100))
    business_date: Mapped[date | None] = mapped_column(Date)
    passed: Mapped[bool] = mapped_column()
    severity: Mapped[str] = mapped_column(String(20))
    details: Mapped[Any] = mapped_column(JsonType, nullable=True)

    run: Mapped["PipelineRun"] = relationship(back_populates="dq_results")
