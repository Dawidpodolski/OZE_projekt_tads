from datetime import date, timedelta, datetime
from fetch_fixtures import fetch_pse_pages, rows_of


def main():
    DATE = date.today() +timedelta(days=1)
    tomorrow = DATE
    pages = fetch_pse_pages("rce-pln", f"business_date eq '{tomorrow}'" )
    count = len(rows_of(pages))
    print(f"{datetime.now():%Y-%m-%d %H:%M} | jutro: {tomorrow} | wierszy: {count}")

if __name__ == "__main__":
    main()
