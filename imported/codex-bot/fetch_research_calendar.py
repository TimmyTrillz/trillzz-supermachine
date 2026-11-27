"""Fetch a public TradingView high-impact calendar proxy for a historical MT5 replay."""
import argparse
import concurrent.futures
import json
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

URL = "https://economic-calendar.tradingview.com/events"
COUNTRIES = ("US", "EU", "DE", "FR", "IT", "ES")


def next_month(day):
    return (day.replace(day=28) + timedelta(days=4)).replace(day=1)


def download_month(day):
    start = f"{day}T00:00:00.000Z"
    finish = f"{next_month(day)-timedelta(days=1)}T23:59:59.999Z"
    query = urlencode({"from": start, "to": finish,
                       "countries": ",".join(COUNTRIES), "minImportance": 1})
    request = Request(f"{URL}?{query}",
                      headers={"Origin": "https://www.tradingview.com", "Referer": "https://www.tradingview.com/"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=20) as response:
                rows = json.load(response)["result"]
            if not rows:
                raise ValueError(f"No calendar rows for {day}")
            return rows
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(1 + attempt)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("start", type=date.fromisoformat)
    parser.add_argument("end", type=date.fromisoformat)
    parser.add_argument("output", type=Path)
    parser.add_argument("--manifest", type=Path)
    args = parser.parse_args()
    if args.start.day != 1 or args.end.day != 1 or args.start >= args.end:
        parser.error("Use ascending month boundaries")
    months, day = [], args.start
    while day < args.end:
        months.append(day)
        day = next_month(day)
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        batches = list(pool.map(download_month, months))
    dates = set()
    for rows in batches:
        for event in rows:
            if event["country"] in COUNTRIES and event["importance"] >= 1:
                dates.add(datetime.fromisoformat(event["date"]).astimezone(timezone.utc))
    stamp = lambda dt: dt.strftime("%Y.%m.%d %H:%M:%S")
    start = datetime.combine(args.start, datetime.min.time(), timezone.utc)
    end = datetime.combine(args.end, datetime.min.time(), timezone.utc)
    events = sorted(event for event in dates if start <= event < end)
    args.output.write_text(
        f"{stamp(start)},{stamp(end)}\n" + "\n".join(map(stamp, events)) + "\n",
        encoding="ascii",
    )
    manifest = {"source": URL, "countries": COUNTRIES, "min_importance": 1,
                "coverage_start_utc": str(start), "coverage_end_utc": str(end),
                "unique_timestamps": len(events), "monthly_rows": {
                    str(month): len(rows) for month, rows in zip(months, batches)}}
    if args.manifest:
        args.manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"{len(events)} high-impact timestamps over {len(months)} months")


if __name__ == "__main__":
    main()
