"""Audit the frozen AUD/USD quote-breadth inputs without calculating returns."""

from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import numpy as np


HERE = Path(__file__).resolve().parent
CODEX = Path.home() / "Documents/Codex"
RESEARCH = CODEX / "2026-11-26"
KIT = CODEX / "2026-11-25/new-chat/outputs/trillzz-autonomy-kit"
sys.path.insert(0, str(RESEARCH / "go-x20/work"))
import daily_breakout as archive
from session_replay import at, utc, weekdays


SPEC = HERE / "audusd-quote-breadth-v1-spec.txt"
SPEC_HASH = "a9f3e2c4a9bb6da4f58c7e8bb2ac87f16a5951f544ee2135d3c712ae58d0a930"
PREFLIGHT = HERE / "audusd-quote-breadth-v1-coverage.json"
LONDON = ZoneInfo("Europe/London")
MODES = {"base": (250, 0.8), "stress": (1000, 1.8)}
YEARS = (2023, 2024)
archive.MARKET = RESEARCH / "go-x20-2/work/m21-ticks"


def digest(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def check_inputs():
    if digest(SPEC) != SPEC_HASH:
        raise ValueError("Frozen specification hash mismatch")
    flags = json.loads((KIT / "config/autopilot.json").read_text(encoding="utf-8-sig"))
    if any(flags[key] for key in ("enabled", "live_trading", "broker_access", "demo_orders", "paid_data")):
        raise ValueError("Research must remain offline")


def day_window(ticks, day):
    entry, end = at(day, 13, LONDON), at(day, 14, LONDON)
    clocks = np.array([entry - 300_000, entry])
    anchors = np.searchsorted(ticks.t, clocks) - 1
    row = {"date": day.isoformat(), "entry_utc": utc(entry), "time_exit_utc": utc(end)}
    if anchors[0] < 0 or np.any(clocks - ticks.t[anchors] > 5000):
        return dict(row, coverage="stale or missing signal anchor"), None

    fills = {}
    for mode, (delay, _) in MODES.items():
        a, b = map(int, np.searchsorted(ticks.t, (entry + delay, end + delay)))
        for name, index, clock in (("entry", a, entry), ("time exit", b, end)):
            if index == len(ticks.t) or ticks.t[index] > clock + 5000:
                return dict(row, coverage=f"{mode} lacks timely {name}"), None
        fills[mode] = (a, b)

    first, anchor_end = map(int, anchors)
    last = max(b for _, b in fills.values())
    max_gap = int(np.diff(ticks.t[first:last + 1]).max())
    if max_gap > 120_000:
        return dict(row, coverage="quote gap over 120 seconds", max_gap_ms=max_gap), None

    midpoint2 = ticks.bid[first:anchor_end + 1] + ticks.ask[first:anchor_end + 1]
    changes = np.diff(midpoint2)
    up, down = (int(np.count_nonzero(changes > 0)), int(np.count_nonzero(changes < 0)))
    benchmark = int(np.sign(midpoint2[-1] - midpoint2[0]))
    eligible = up + down >= 30 and 10 * abs(up - down) >= up + down and bool(benchmark)
    signal = (1 if up > down else -1) if eligible else 0
    row.update(coverage="covered", up=up, down=down, breadth_side=signal,
               benchmark_side=benchmark if eligible else 0, max_gap_ms=max_gap,
               anchor_quotes_utc=[utc(ticks.t[index]) for index in anchors],
               scheduled_fills_utc={mode: [utc(ticks.t[a]), utc(ticks.t[b])]
                                    for mode, (a, b) in fills.items()})
    return row, fills if eligible else None


def scanned_months():
    for year in YEARS:
        days = list(weekdays(date(year, 1, 1), date(year, 12, 31)))
        for month in range(1, 13):
            ticks, record = archive.load_month("AUDUSD", year, month)
            yield year, ticks, record, [day for day in days if day.month == month]


def coverage_report():
    archived, ledger = [], []
    for year, ticks, record, days in scanned_months():
        archived.append(record)
        ledger.extend(day_window(ticks, day)[0] for day in days)
        print(record["archive"], record["raw_rows"], flush=True)

    periods = {}
    for year in YEARS:
        rows = [row for row in ledger if row["date"].startswith(str(year))]
        counts = Counter(row["coverage"] for row in rows)
        signals = [row for row in rows if row.get("breadth_side")]
        longs = sum(row["breadth_side"] == 1 for row in signals)
        shorts = len(signals) - longs
        disagreements = sum(row["breadth_side"] != row["benchmark_side"] for row in signals)
        gates = {"90_pct_weekdays": 10 * counts["covered"] >= 9 * len(rows),
                 "60_matched": len(signals) >= 60,
                 "12_each_direction": min(longs, shorts) >= 12,
                 "15_disagreements": disagreements >= 15}
        periods[str(year)] = dict(weekdays=len(rows), coverage=counts, signals=len(signals),
                                  longs=longs, shorts=shorts, disagreements=disagreements, gates=gates)

    passed = all(all(period["gates"].values()) for period in periods.values())
    return {"decision": "PASS" if passed else "BLOCKED", "spec_sha256": SPEC_HASH,
            "risk_profile_sha256": digest(KIT / "config/generic-risk-profile.json"),
            "archive_root": str(archive.MARKET), "archives": archived, "periods": periods,
            "holdout_opened": False, "pnl_calculated_in_preflight": False, "days": ledger}


if __name__ == "__main__":
    check_inputs()
    report = coverage_report()
    with PREFLIGHT.open("x", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps({"decision": report["decision"], "periods": report["periods"]}, indent=2))
