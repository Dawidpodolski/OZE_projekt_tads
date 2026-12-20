from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class RceRow(BaseModel):
    dtime_utc: str
    period: str
    business_date: date
    rce_pln: Decimal | None
    publication_ts_utc: str | None = None
    model_config = ConfigDict(extra="ignore")
