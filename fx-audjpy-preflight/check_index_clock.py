"""Compare archived CFD bar timestamps to US cash and futures reference clocks."""

import argparse
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from count_clock import YEARS, timestamps


NY = ZoneInfo("America/New_York")
EET = ZoneInfo("Europe/Helsinki")
BLACK_FRIDAYS = {date.fromisoformat(value) for value in (
    "2018-11-23", "2019-11-29", "2020-11-27", "2021-11-26", "2022-11-25", "2023-11-24", "2024-11-29",
)}


def reference(day, hour):
    return datetime.combine(day, time(hour), NY).astimezone(timezone.utc)


def last_start(clock):
    return (clock - timedelta(minutes=15)).time().isoformat(timespec="minutes")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    index = timestamps(args.archive, "US500")
    years = []
    for year in YEARS:
        counts = {"ordinary_normal_offset": Counter(), "dst_mismatch": Counter()}
        early = None
        for day, times in index.items():
            if day.year != year:
                continue
            observed = max(times).isoformat(timespec="minutes")
            futures = reference(day, 17)
            ny_roll_clock = last_start(futures.astimezone(NY) + timedelta(hours=7))
            eu_clock = last_start(futures.astimezone(EET))
            if day in BLACK_FRIDAYS:
                cash = reference(day, 13)
                early = {"date": str(day), "actual_last_bar_server": observed,
                         "nyse_early_close_utc": cash.isoformat(), "expected_last_bar_if_cash_eet": last_start(cash.astimezone(EET))}
                continue
            group = counts["dst_mismatch" if ny_roll_clock != eu_clock else "ordinary_normal_offset"]
            group["dates"] += 1
            group["last_" + observed] += 1
            group["us_roll_17et_matches"] += observed == ny_roll_clock
            group["europe_17et_matches"] += observed == eu_clock
            group["europe_16et_cash_matches"] += observed == last_start(reference(day, 16).astimezone(EET))
        years.append({"year": year, **counts, "black_friday": early})
    args.output.write_text(json.dumps(years, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
