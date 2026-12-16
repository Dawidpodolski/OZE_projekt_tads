from datetime import date, datetime

from sqlalchemy import Date, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db

class PipelineRun(db.Model):
    __tablename__ = "pipeline_run"

    id: Mapped[int] = mapped_column(primary_key=True)
    job:Mapped[str] = mapped_column(String(50))
    date_from: Mapped[date | None] = mapped_column(Date)
    date_to:Mapped[date | None] = mapped_column(Date)
    status: Mapped[str] = mapped_column(String(20), default="running")
    rows_raw: Mapped[int] = mapped_column(default = 0)
    rows_upserted: Mapped[int] = mapped_column(default=0)
    rows_revisedL: Mapped[int] = mapped_column(default=0)
    error: Mapped[str | None] = mapped_column(Text)
    triggered_by:  Mapped[str] = mapped_column(String(50), default="cli")
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    raw_payloads: Mapped[list] = relationship(back_populates="run")
    dq_results: Mapped[list["DqResult"]] = relationship(back_populates="run", cascade="all, delete-orphan")
    
    