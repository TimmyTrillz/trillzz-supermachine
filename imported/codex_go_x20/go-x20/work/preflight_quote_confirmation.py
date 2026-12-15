"""Audit the available July–December EUR/USD replay window without scoring signals."""

import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from followup_replay import entry_exit_indices, millis
from session_replay import NEW_YORK, read_market, riskday, weekdays


CACHE = Path(__file__).resolve().parent / "quote-confirmation-cache"
CLOCKS = [(9, 0), (9, 55), (10, 0), (13, 0)]
DELAYS = (0, 250, 1000)


def bounds(market, day):
    clocks = [millis(day, h, m, NEW_YORK) for h, m in CLOCKS]
    indices = np.searchsorted(market.t, clocks[:3]) - 1
    if min(indices) < 0 or any(t - market.t[i] > 5000 for t, i in zip(clocks, indices)):
        raise ValueError("stale or missing signal boundary")
    fills = {d: entry_exit_indices(market, clocks[2], clocks[3], d) for d in DELAYS}
    end = max(pair[1] for pair in fills.values())
    if np.max(np.diff(market.t[indices[0]:end + 1])) > 120000:
        raise ValueError("valid quote gap above 120 seconds")
    if any(riskday(market.t[i]) != str(day) for pair in fills.values() for i in pair):
        raise ValueError("fill outside same New York risk day")
    return indices, fills, end


def main():
    CACHE.mkdir(exist_ok=True)
    for month in range(7, 13):
        tape, meta = read_market("EURUSD", [(2025, month)])
        first = date(2025, month, 1)
        last = (first.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
        days, excluded, segments = [], [], []
        for day in weekdays(first, last):
            try:
                indices, fills, end = bounds(tape, day)
            except ValueError as error:
                excluded.append({"date": str(day), "reason": str(error)})
                continue
            offset = int(indices[0])
            segments.append((tape.t[offset:end + 1], tape.bid[offset:end + 1], tape.ask[offset:end + 1]))
            days.append({
                "date": str(day), "length": end - offset + 1,
                "signal_indices": [int(i - offset) for i in indices],
                "fill_indices": {str(d): [int(a - offset), int(b - offset)] for d, (a, b) in fills.items()},
            })
        t, bid, ask = (np.concatenate(col) for col in zip(*segments))
        prefix = CACHE / f"2025-{month:02}"
        np.savez(prefix.with_suffix(".npz"), t=t, bid=bid, ask=ask)
        prefix.with_suffix(".json").write_text(
            json.dumps({"source": meta[0], "days": days, "excluded": excluded}, indent=2),
            encoding="utf-8",
        )
        print(f"{month:02} {len(days)}/{len(days) + len(excluded)} covered, {meta[0]['raw_rows']} raw rows",
              flush=True)


if __name__ == "__main__":
    main()
