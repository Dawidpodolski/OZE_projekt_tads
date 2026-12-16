from datetime import date, datetime
from typing import Any

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.extensions import db

JsonType = JSON().with_variant(JSONB(), "postgresql")

class RawPayload(db.Model):
    __tablename__ = "raw_payload"
    __table_args__ = (UniqueConstraint("source", "endpoint", "business_date", "payload_hash", name="uq_raw_payload_day_hash"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("pipeline_run.id"), index=True)
    source: Mapped[str] = mapped_column(String(20))
    endpoint: Mapped[str] = mapped_column(String(50))
    business_date: Mapped[date] = mapped_column(Date)
    params: Mapped[Any] = mapped_column(JsonType)
    payload: Mapped[Any] = mapped_column(JsonType)
    payload_hash: Mapped[str] = mapped_column(String(64))
    fetched_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    run: Mapped["PipelineRun"] = relationship(back_populates="raw_payloads")
    