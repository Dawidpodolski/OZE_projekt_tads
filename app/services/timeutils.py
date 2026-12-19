from datetime import date, datetime, timezone, timedelta,time
from zoneinfo import ZoneInfo
WARSAW = ZoneInfo("Europe/Warsaw")

def parse_pse_utc(value: str) -> datetime: 
    dt = datetime.strptime(value, "%Y-%m-%d %H:%M:%S")
    return dt.replace(tzinfo=timezone.utc)

def expected_quarters(business_date: date) -> int:
    start, end = local_day_bounds_utc(business_date)
    return (end - start) // timedelta(minutes=15)

def hour_ending(dtime_utc: datetime) -> datetime:
    truncated = dtime_utc.replace(minute=0, second=0, microsecond=0)
    if truncated == dtime_utc:
        return truncated
    return truncated + timedelta(hours=1)

def local_day_bounds_utc(day: date) -> tuple[datetime, datetime]: 
    start_local = datetime.combine(day, time.min, tzinfo=WARSAW)
    end_local = datetime.combine(day + timedelta(days=1), time.min, tzinfo=WARSAW)
    return start_local.astimezone(timezone.utc), end_local.astimezone(timezone.utc)
    