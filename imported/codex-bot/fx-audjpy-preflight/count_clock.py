"""Count development timestamps without loading or scoring any price field."""

import argparse
from collections import Counter
from datetime import datetime, time, timedelta
import json
from pathlib import Path


YEARS = range(2018, 2025)
ENTRY, EXIT = time(1), time(22, 45)


def timestamps(root, symbol):
    dates = {}
    for year in YEARS:
        path = root / f"{symbol}_M15_{year}.csv"
        with path.open(encoding="utf-8-sig") as handle:
            next(handle)
            previous = None
            for line in handle:
                stamp = datetime.fromisoformat(line.split(",", 1)[0].strip('"').replace(".", "-", 2))
                if stamp.year != year:
                    raise ValueError(f"Unexpected timestamp year in {path.name}: {stamp}")
                if previous is not None and stamp <= previous:
                    raise ValueError(f"Duplicate or out-of-order timestamp in {path.name}")
                previous = stamp
                if stamp.weekday() < 5:
                    dates.setdefault(stamp.date(), set()).add(stamp.time())
    return dates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    index = timestamps(args.archive, "US500")
    aud = timestamps(args.archive, "AUDUSD")
    jpy = timestamps(args.archive, "USDJPY")
    both = sorted(aud.keys() & jpy.keys())
    signal_date = dict(zip(both[1:], both))
    prior_index = dict(zip(sorted(index)[1:], sorted(index)))
    rows = []
    for year in YEARS:
        dates = [d for d in both if d.year == year]
        prior = [d for d in dates if signal_date.get(d) in prior_index]
        leg_clock = [d for d in prior if {ENTRY, EXIT} <= aud[d] & jpy[d]]
        clocks = Counter(max(times).isoformat(timespec="minutes") for d, times in index.items() if d.year == year)
        overnight_to_entry = min(
            datetime.combine(d, ENTRY) - (datetime.combine(signal_date[d], max(index[signal_date[d]])) + timedelta(minutes=15))
            for d in leg_clock
        )
        rows.append({"year": year, "joint_fx_bar_dates": len(dates), "prior_index_pair_dates": len(prior),
                     "two_leg_clock_proxy_dates": len(leg_clock), "index_last_bar_starts": dict(sorted(clocks.items())),
                     "min_server_minutes_after_signal_bar_completion": overnight_to_entry.total_seconds() / 60})
    args.output.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf-8")
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
