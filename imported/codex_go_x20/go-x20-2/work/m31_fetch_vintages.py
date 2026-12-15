"""Download bounded public SOFR/DFF ALFRED vintage matrices for M31."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date
import json

import m21_fetch_vintages as bulk

ROOT = bulk.ROOT
CACHE = ROOT / "work/m31-vintages"
SERIES = ("SOFR", "DFF")
CALENDAR = ROOT / "outputs/m21-point-in-time-calendar.json"


def main():
    document = json.loads(CALENDAR.read_bytes())
    dates = [date.fromisoformat(row["prior_day_vintage"]) for row in document["calendar_rows"]]
    assert len(dates) == 506 and dates == sorted(set(dates))
    CACHE.mkdir(exist_ok=True)
    bulk.CACHE = CACHE
    # Run one public request per series at a time. Stop scheduling further
    # batches on an HTTP or validation error.
    with ThreadPoolExecutor(max_workers=2) as pool:
        for i in range(0, len(dates), 60):
            list(pool.map(bulk.fetch, [(series, dates[i:i+60]) for series in SERIES]))


if __name__ == "__main__":
    main()
