"""Reproduce specific failure mechanisms in earlier local S&P studies."""
from datetime import date
import json
from pathlib import Path
import sys

import numpy as np

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))
from collect import execute, clock


def prior_audit():
    overlap = {}
    for year in (2025, 2026):
        doc = json.loads((FOLDER.parent / f"SP500-FOLLOWUP-{year}.json").read_text())
        dates = {label: {y["date"] for y in x["fills"]} for label, x in doc["setup"].items()}
        overlap[year] = dict(total={k: len(v) for k, v in dates.items()},
                             shared_with_wider=len(dates["original"] & dates["wider_midday"]),
                             shared_with_impulse=len(dates["original"] & dates["afternoon_pullback"]))
    selection = json.loads((FOLDER.parent / "PORTFOLIO-SELECTION.json").read_text())
    ledger = json.loads((FOLDER.parent / "PORTFOLIO-DEVELOPMENT-SP500.json").read_text())
    trade = selection["screening"]["sp500"]["trades"][-1]
    raw = next(r for r in ledger["stressed_fills"] if r["date"] == trade["date"])
    overshoot = dict(date=trade["date"], lot=trade["lot"], planned_risk=round(raw["risk"] * trade["lot"], 2),
                     marked_intraday=trade["day_low"], booked=trade["pnl"])

    # A profitable exit happens before the missing quotes in both fixtures.
    d = date(2025, 1, 2)
    entry, cutoff = clock(d, 810)[1], clock(d, 945)[1]
    t = np.arange(entry, cutoff+1500, 1000, dtype=np.int64)
    bid = np.full(len(t), 5000.)
    bid[3:] = 5010.
    ask = bid+.10
    complete = execute("US500", (t, bid, ask), entry, cutoff, 1, 2., "stress")
    mask = (t < entry+600000) | (t > entry+900000)
    recovered = execute("US500", (t[mask], bid[mask], ask[mask]), entry, cutoff, 1, 2., "stress")
    gapped = None if np.diff(t[mask]).max() > 180000 else recovered
    if not complete or complete["reason"] != "target" or complete["exit_ms"] >= entry+600000:
        raise ValueError("The intended synthetic target did not execute")
    return dict(overlap=overlap, prior_risk_overshoot=overshoot,
                late_gap_fixture=dict(complete=complete, gapped=gapped, repaired=recovered,
                                      removed_after_ms=600000))


if __name__ == "__main__":
    result = prior_audit()
    (FOLDER / "PRIOR-AUDIT.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
