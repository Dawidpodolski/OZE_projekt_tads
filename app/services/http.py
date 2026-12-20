import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Any

import requests


MAX_ATTEMPTS = 4
RETRY_STATUSES = {429, 500, 502, 503, 504}
MAX_WAIT_SECONDS = 60.0


def make_session() -> requests.Session:
    session = requests.Session()
    session.headers.update({"User-Agent": "oze-projekt/0.1"})
    return session

def wait_seconds(response: requests.Response, attempt: int) -> float:
    retry_after = response.headers.get("Retry-After")
    if retry_after is None:
        return float(2 ** attempt)
    if retry_after.isdigit():
        return min(float(retry_after), MAX_WAIT_SECONDS)
    try:
        retry_at = parsedate_to_datetime(retry_after)
    except (TypeError, ValueError):
        return float(2 ** attempt)
    if retry_at.tzinfo is None:
        retry_at = retry_at.replace(tzinfo=timezone.utc)
    remaining = (retry_at - datetime.now(timezone.utc)).total_seconds()
    return min(max(0.0, remaining), MAX_WAIT_SECONDS)



def get_json(session: requests.Session, url: str, params: dict | None = None) -> Any:
    for attempt in range(MAX_ATTEMPTS):
        response = session.get(url, params=params, timeout = 30)
        if response.status_code in RETRY_STATUSES and attempt < MAX_ATTEMPTS - 1:
            time.sleep(wait_seconds(response, attempt))
            continue
        response.raise_for_status()
        return response.json()

    