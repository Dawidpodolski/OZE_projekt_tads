from datetime import date

import requests

from app.services.http import get_json
from app.services.schemas import RceRow

PSE_BASE = "https://api.raporty.pse.pl/api"


def fetch_report(session: requests.Session, report: str, date_from: date, date_to: date) -> list[dict]:
    url = f"{PSE_BASE}/{report}"
    params = {"$filter": f"business_date ge '{date_from}' and business_date le '{date_to}'"}
    page = get_json(session, url, params)
    rows = list(page.get("value", []))
    while page.get("nextLink"):
        page = get_json(session, page["nextLink"])
        rows.extend(page.get("value", []))
    return rows


def fetch_rce(session: requests.Session, date_from: date, date_to: date) -> list[RceRow]:
    rows = fetch_report(session, "rce-pln", date_from, date_to)
    return [RceRow.model_validate(row) for row in rows]
