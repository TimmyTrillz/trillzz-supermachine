import csv
import hashlib
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "go-x20" / "work"))
from daily_breakout import load_month
from session_replay import MARKET, utc

NY = ZoneInfo("America/New_York")
EUROPE = ZoneInfo("Europe/Helsinki")
SYMBOLS = ("AUDUSD", "NZDUSD", "EURUSD", "GBPUSD")
DATES = ("2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17",
         "2026-07-29", "2026-09-16", "2026-10-28")
HISTORICAL = Path.home() / "Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100"


def stamp(event, hour, minute, second, zone):
    return int(datetime.combine(event, time(hour, minute, second), zone).timestamp() * 1000)


def coverage(ticks, entry, exit_send, last_fill):
    for delay in (250, 1000):
        a, b = map(int, np.searchsorted(ticks, [entry + delay, exit_send + delay]))
        if a == len(ticks) or ticks[a] > entry + 5000:
            return "missing timely entry"
        if b == len(ticks) or ticks[b] > last_fill or a >= b:
            return "missing timely exit"
        if np.any(np.diff(ticks[a:b + 1]) > 900_000):
            return "gap greater than 15 minutes"
    return "available"


def summarize_old(path, notional):
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    notionals = [float(row[notional]) for row in rows]
    return {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "rows": len(rows), "event_dates": len({row["fomc_statement_day"] for row in rows}),
            "original_aggregate_notional_range_usd": [min(notionals), max(notionals)]}


records = []
for value in DATES:
    day = date.fromisoformat(value)
    entry = stamp(day, 1, 0, 0, EUROPE)
    statement = stamp(day, 14, 0, 0, NY)
    last = stamp(day, 13, 55, 0, NY)
    send = last - 5000
    record = {"date": value, "statement_utc": utc(statement),
              "entry_utc": utc(entry), "exit_send_utc": utc(send), "exit_deadline_utc": utc(last),
              "federal_reserve_statement": "https://www.federalreserve.gov/newsevents/pressreleases/monetary"
              + day.strftime("%Y%m%d") + "a.htm", "coverage": {}}
    month = datetime.fromtimestamp(entry / 1000, timezone(timedelta(hours=-5))).month
    for pair in SYMBOLS:
        path = MARKET / f"{pair}_{day.year}{month:02}.zip"
        if not path.is_file():
            record["coverage"][pair] = {"status": "archive missing"}
            continue
        quotes, source = load_month(pair, day.year, month)
        record["coverage"][pair] = {"status": coverage(quotes.t, entry, send, last),
                                    "archive": source["archive"], "sha256": source["sha256"]}
    print(value, {p: c["status"] for p, c in record["coverage"].items()}, flush=True)
    records.append(record)

counts = {key: sum(all(x["status"] == "available" for x in row["coverage"].values())
                   for row in records if (row["date"] < "2026-06-01") == early)
          for key, early in (("jan_may", True), ("jun_oct", False))}
output = {"decision": "BLOCKED", "stage": "coverage and sizing preflight",
          "spec_sha256": hashlib.sha256((ROOT / "outputs/m12-strict-exit-v1-spec.txt").read_bytes()).hexdigest(),
          "minimum_independent_dates_each": 10, "usable_dates_each": counts, "dates": records,
          "historical_original": summarize_old(HISTORICAL / "outputs/S011_COMPLETE_EVENT_LEDGER.csv",
                                              "day_max_aggregate_notional_usd"),
          "historical_corrected": summarize_old(HISTORICAL / "outputs/v4/S011_CORRECTED_EVENT_LEDGER_V4.csv",
                                               "day_aggregate_notional_usd"),
          "return_replay_run": False, "holdout_opened": False,
          "reproduce": 'python -B "' + str(Path(__file__).resolve()) + '"'}
(ROOT / "outputs/m12-strict-exit-v1-preflight.json").write_text(json.dumps(output, indent=2) + "\n")
print("M12", counts, output["decision"], flush=True)
