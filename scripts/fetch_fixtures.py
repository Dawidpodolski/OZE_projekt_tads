import json
import sys
from pathlib import Path
import requests

PSE_BASE = "https://api.raporty.pse.pl/api"
OPEN_METEO_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
OPEN_METEO_FORECAST = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
FIXTURES = Path("tests/fixtures")
HEADERS = {"User-Agent": "oze-radar-student-project"}
TIMEOUT = 30

DATES = ["2025-03-30", "2025-06-15", "2025-10-26"]
DST_DATES = {"2025-03-30", "2025-10-26"}
REPORTS = ["rce-pln", "poze-redoze"]
WEATHER_VARIABLES = "shortwave_radiation,cloud_cover,temperature_2m"
CELLS = [
    ("poznan", 52.50, 17.00),
    ("krakow", 50.00, 20.00),
]

def get_json(url, params=None):
    response = requests.get(url, params=params, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    return response.json()

def next_link(page):
    return page.get("nextLink") or page.get("@odata.nextLink")

def fetch_pse_pages(report, odata_filter, page_size=None):
    params = {"$filter": odata_filter}
    if page_size:
        params["$first"] = page_size
    pages = [get_json(f"{PSE_BASE}/{report}", params)]
    while next_link(pages[-1]):
        pages.append(get_json(next_link(pages[-1])))
    return pages

def rows_of(pages):
    return [row for page in pages for row in page.get("value", [])]

def save(name, data):
    path = FIXTURES / name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    print(f"  zapisano {path}")

def describe_pse(report, business_date, pages):
    rows = rows_of(pages)
    print(f"\n{report} {business_date}")
    print(f"  strony: {len(pages)}, wiersze: {len(rows)}")
    print(f"  klucze odpowiedzi: {sorted(pages[0].keys())}")
    if rows:
        print(f"  pola wiersza: {sorted(rows[0].keys())}")
    unique_utc = {row.get("dtime_utc") for row in rows}
    print(f"  unikalne dtime_utc: {len(unique_utc)}")
    if business_date in DST_DATES:
        window_start, window_end = f"{business_date} 00:00:00", f"{business_date} 02:15:00"
        print("  kwadranse wokół zmiany czasu (period | dtime | dtime_utc):")
        for row in sorted(rows, key=lambda r: str(r.get("dtime_utc"))):
            if window_start <= str(row.get("dtime_utc")) <= window_end:
                print(f"    {row.get('period')} | {row.get('dtime')} | {row.get('dtime_utc')}")

def probe_page_size():
    print("\nTest maksymalnego $first na miesiącu rce-pln (ok. 2 900 wierszy)")
    odata_filter = "business_date ge '2025-06-01' and business_date le '2025-06-30'"
    for size in [100, 500, 1000, 5000]:
        try:
            first_page = get_json(f"{PSE_BASE}/rce-pln", {"$filter": odata_filter, "$first": size})
            print(f"  $first={size}: wierszy na pierwszej stronie {len(first_page.get('value', []))}, nextLink: {bool(next_link(first_page))}")
        except requests.HTTPError as error:
            print(f"  $first={size}: błąd {error}")

def fetch_archive(cells, day):
    params = {
        "latitude": ",".join(str(lat) for _, lat, _ in cells),
        "longitude": ",".join(str(lon) for _, _, lon in cells),
        "start_date": day,
        "end_date": day,
        "hourly": WEATHER_VARIABLES,
        "timezone": "GMT",
    }

    data = get_json(OPEN_METEO_ARCHIVE, params)
    locations = data if isinstance(data, list) else [data]
    print(f"\nOpen-Meteo {day}: lokalizacje {len(locations)}")
    first = locations[0]
    times = first.get("hourly", {}).get("time", [])
    print(f"  godziny: {len(times)}, pierwsza: {times[0] if times else None}, ostatnia: {times[-1] if times else None}")
    print(f"  utc_offset_seconds: {first.get('utc_offset_seconds')}")
    return data

def fetch_forecast(cells):
    params = {
            "latitude": ",".join(str(lat) for _, lat, _ in cells),
            "longitude": ",".join(str(lon) for _, _, lon in cells),
            "forecast_days": 2,
            "hourly": WEATHER_VARIABLES,
            "timezone": "GMT",
        }
    
    data = get_json(OPEN_METEO_FORECAST, params)
    locations = data if isinstance(data, list) else [data]
    print(f"\nOpen-Meteo prognoza: lokalizacje {len(locations)}")
    first = locations[0]
    times = first.get("hourly", {}).get("time", [])
    print(f"  godziny: {len(times)}, pierwsza: {times[0] if times else None}, ostatnia: {times[-1] if times else None}")
    print(f"  utc_offset_seconds: {first.get('utc_offset_seconds')}")
    return data

def fetch_geocoding(name):
    params = {
        "name": name,
        "countryCode": "PL",
        "language": "pl",
        "count":20,
    }

    data = get_json(OPEN_METEO_GEOCODING, params)
    results = data.get("results", [])
    print(f"\nGeocoding '{name}': wyników {len(results)}")
    if results:
        first = results[0]
        print(f"  pierwszy: {first.get('name')}, {first.get('admin1')}")
        print(f"  współrzędne: {first.get('latitude')}, {first.get('longitude')}")
    return data
    
def main():
    FIXTURES.mkdir(parents=True, exist_ok=True)
    for report in REPORTS:
        for business_date in DATES:
            pages = fetch_pse_pages(report, f"business_date eq '{business_date}'")
            describe_pse(report, business_date, pages)
            save(f"pse_{report}_{business_date}.json", pages)
        probe_page_size()
    archive_day = "2025-06-15"
    save(f"openmeteo_archive_{archive_day}.json", fetch_archive(CELLS, archive_day))
    save(f"openmeteo_archive_single_{archive_day}.json", fetch_archive(CELLS[:1], archive_day))
    save("openmeteo_forecast.json", fetch_forecast(CELLS))
    save("openmeteo_geocoding_swarzedz.json", fetch_geocoding("Swarzędz"))
    return 0

    
    return 0

if __name__ == "__main__":
    sys.exit(main())