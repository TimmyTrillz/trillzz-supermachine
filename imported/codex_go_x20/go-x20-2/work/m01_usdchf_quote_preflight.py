from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "go-x20" / "work"))
from daily_breakout import load_month
from session_replay import at, utc
from m21_quote_replay import quote_window
import daily_breakout as engine

# The imported M21 adapter points the shared loader at an AUD/USD archive.
# This coverage study uses the original reviewed USD/CHF research archive.
engine.MARKET = ROOT.parent / "go-x20/work/quotes"
LONDON = ZoneInfo("Europe/London")
BEGIN, END = date(2026, 1, 1), date(2026, 10, 31)


def references(day):
    before = day - timedelta(days=4)
    return before - timedelta(weeks=8), before


def fresh_close(ticks, target):
    idx = int(np.searchsorted(ticks.t, target, side="right")) - 1
    return idx >= 0 and 0 <= target - int(ticks.t[idx]) <= 5000


def main():
    mt5 = ROOT / "outputs/m21-mt5-cache-audit.json"
    assert json.loads(mt5.read_bytes())["decision"] == "BLOCKED"
    tuesdays = [BEGIN + timedelta(days=i) for i in range((END - BEGIN).days + 1)
                if (BEGIN + timedelta(days=i)).weekday() == 1]
    days = [day for day in tuesdays if references(day)[0] >= BEGIN]
    anchors = {friday for day in days for friday in references(day)}
    close_status, windows, sources = {}, {}, []
    for month in range(1, 11):
        ticks, source = load_month("USDCHF", 2026, month)
        sources.append(source)
        for friday in anchors:
            if friday.month == month:
                close_status[friday] = fresh_close(ticks, at(friday, 16, LONDON))
        for day in days:
            if day.month == month:
                _, windows[day] = quote_window(ticks, at(day, 9, LONDON), at(day, 16, LONDON))
        print("Checked USDCHF archive", source["archive"], flush=True)
    rows = []
    for day in days:
        earlier, latest = references(day)
        entry, finish = at(day, 9, LONDON), at(day, 16, LONDON)
        rows.append({"trade_date": day.isoformat(), "entry_utc": utc(entry), "exit_utc": utc(finish),
                     "old_anchor": earlier.isoformat(), "new_anchor": latest.isoformat(),
                     "old_anchor_quote_fresh": bool(close_status[earlier]),
                     "new_anchor_quote_fresh": bool(close_status[latest]), "tick_coverage": windows[day],
                     "usable": windows[day] == "covered" and close_status[earlier] and close_status[latest]})
    split = {period: {"scheduled": len(block), "usable": sum(r["usable"] for r in block)}
             for period, block in (("mar_may", [r for r in rows if r["trade_date"] < "2026-06-01"]),
                                   ("jun_oct", [r for r in rows if r["trade_date"] >= "2026-06-01"]))}
    report = {"mechanism": "M01", "candidate": "USD/CHF eight-week own-return sign, Tuesday intraday session",
              "clock": "Friday anchors 16:00 and Tuesday exposure 09:00–16:00 Europe/London",
              "coverage_rule": "Both anchors within 5 seconds before cutoff and trade quotes within 5 seconds after clocks, base 250ms, stress 1000ms, maximum intra-window gap 15 min",
              "period_role": "development, prior USDCHF market exposure elsewhere",
              "calendar": split, "archives": sources, "price_returns_inspected": False,
              "strategy_replay_run": False, "holdout_opened": False, "rows": rows,
              "m21_audit_sha256": sha256(mt5.read_bytes()).hexdigest(),
              "reproduce": 'python -B "' + str(Path(__file__).resolve()) + '"'}
    (ROOT / "outputs/m01-usdchf-quote-preflight.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(split), flush=True)


if __name__ == "__main__":
    main()
