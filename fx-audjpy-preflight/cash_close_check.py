"""Audit cash-close date availability and independently timed FX quote samples."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, time, timedelta
import io
import json
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from check_index_clock import BLACK_FRIDAYS
from probe_quotes import download


START, END = date(2018, 1, 1), date(2024, 12, 31)
NEW_YORK = ZoneInfo("America/New_York")
RELEASES = {2018: (1, 12), 2024: (7, 12)}  # June payrolls and CPI, 08:30 New York.
PAIRS = ("AUDJPY", "USDJPY")


def cash_dates():
    url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500&cosd={START}&coed={END}"
    found = set()
    with urlopen(url, timeout=30) as response:
        if next(response).strip().split(b",")[-1] != b"SP500":
            raise ValueError("Expected FRED SP500 CSV")
        for line in response:
            label, value = line.decode("ascii").strip().split(",", 1)
            day = date.fromisoformat(label)
            if not START <= day <= END:
                raise ValueError("Out-of-window date in cash index download")
            if value not in ("", "."):
                found.add(day)
    return found


def tick_clock(pair, year):
    results = []
    anchors = {f"{year}06{day:02}": day for day in RELEASES[year]}
    counts = Counter()
    with ZipFile(io.BytesIO(download(pair, year))) as zf:
        names = [name for name in zf.namelist() if name.lower().endswith(".csv")]
        if len(names) != 1:
            raise ValueError("Expected exactly one tick CSV")
        with zf.open(names[0]) as quotes:
            for line in quotes:
                raw_date = line[:8].decode("ascii")
                if not raw_date.startswith(f"{year}06"):
                    raise ValueError("Unexpected month in FX quote sample")
                hour = line[9:11]
                if raw_date in anchors and hour in (b"07", b"08"):
                    minute, second = int(line[11:13]), int(line[13:15])
                    if 25 <= minute < 30 or (minute == 30 and second < 30):
                        _, bid, ask, _ = line.strip().split(b",")
                        if 0 < float(bid) <= float(ask):
                            counts[raw_date, int(hour), "after" if minute == 30 else "before"] += 1
    for label, day in anchors.items():
        for offset, hour in ((-5, 7), (-4, 8)):
            before, after = counts[label, hour, "before"], counts[label, hour, "after"]
            results.append({"date": f"{year}-06-{day:02}", "pair": pair, "utc_offset_hypothesis": offset,
                            "raw_anchor": f"0{hour}:30", "preceding_5_min_quotes": before,
                            "first_30_seconds_quotes": after,
                            "burst_over_baseline_rate": round(after * 10 / before, 2) if before else None})
    return results


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [pool.submit(tick_clock, pair, year) for year in RELEASES for pair in PAIRS]
        dates = pool.submit(cash_dates).result()
        fx = [row for job in jobs for row in job.result()]
    windows = [d for d in sorted(dates)[1:] if d.weekday() < 4 and d + timedelta(days=1) <= END]
    years = [{"year": y, "cash_close_dates": sum(d.year == y for d in dates),
              "provisional_entry_dates_18_new_york": sum(d.year == y for d in windows),
              "verified_end_to_end": 0} for y in range(START.year, END.year + 1)]
    early = [{"date": str(d), "series_has_close": d in dates, "close_utc": datetime.combine(d, time(13), NEW_YORK).isoformat(),
              "close_to_provisional_cutoff_minutes": 300, "publication_before_cutoff_verified": False}
             for d in sorted(BLACK_FRIDAYS)]
    for row in early:
        row["close_utc"] = datetime.fromisoformat(row["close_utc"]).astimezone(ZoneInfo("UTC")).isoformat()
    report = {"years": years, "early_close_checks": early, "fx_independent_clock_anchors": fx}
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
