"""Cross-check the H1 gate in MT5 and compare fills shared with the native v2 tester."""
import csv
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

import MetaTrader5 as mt5

FOLDER = Path(__file__).resolve().parent
UTC = timezone.utc
STAMP = "%Y.%m.%d %H:%M:%S"


def closed(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return {row[0][:10]: row for row in csv.reader(stream) if len(row) >= 14 and row[2]=="closed"}


def verify_h1(row):
    entry = datetime.strptime(row[3], STAMP).replace(tzinfo=UTC)
    hour = entry.replace(minute=0, second=0)
    expected = [hour-timedelta(hours=n) for n in (3,2,1)]
    rates = mt5.copy_rates_range("EURUSD",mt5.TIMEFRAME_H1,expected[0],expected[-1])
    if rates is None or len(rates)!=3:
        raise RuntimeError(f"Unable to read three native H1 bars for {row[3]}: {mt5.last_error()}")
    opened = [datetime.fromtimestamp(int(bar["time"]),UTC) for bar in rates]
    if opened != expected:
        raise RuntimeError(f"Unexpected native hourly alignment at {row[3]}")
    prices = [round(float(bar["close"])*100000) for bar in rates]
    first,middle,last=prices
    direction=int(row[4])
    return {"entry": row[3], "direction":direction,
            "h1_open_times":[time.strftime(STAMP) for time in opened],
            "h1_closes":[value/100000 for value in prices],
            "passes_gate":direction*(middle-first)>0 and direction*(last-middle)>0 and direction*(last-first)>=100}


def main():
    terminal = "C:/Program Files/MetaTrader 5/terminal64.exe"
    audit = FOLDER/"artifacts/h1-pullback-baseline.csv"
    current=closed(audit)
    native=closed(FOLDER.parent/"v2/artifacts/pullback-baseline.csv")
    same_entry=sorted(day for day in current.keys() & native.keys()
                      if current[day][3:5]==native[day][3:5])
    if not mt5.initialize(terminal,timeout=30000):
        raise RuntimeError(f"MT5 local history connection failed: {mt5.last_error()}")
    try:
        hours={day:verify_h1(row) for day,row in sorted(current.items())}
    finally:
        mt5.shutdown()
    comparisons=[{"date":day, "entry_stop_volume_match":
                  [current[day][i] for i in (3,4,5,7,8)]==[native[day][i] for i in (3,4,5,7,8)],
                  "exit_price_match":current[day][6]==native[day][6],
                  "price_pnl_match":math.isclose(float(current[day][12]),float(native[day][12]),abs_tol=.01001),
                  "v3":current[day][3:9], "native_v2":native[day][3:9]} for day in same_entry]
    result={"scope":"Native MT5 H1 history and unchanged fills in the archived native v2 Strategy Tester",
            "v3_replay_trades":len(current),"h1_gates_verified":sum(item["passes_gate"] for item in hours.values()),
            "same_entry_as_native_v2":len(same_entry),"entry_stop_volume_matches":sum(x["entry_stop_volume_match"] for x in comparisons),
            "pnl_matches_within_one_cent":sum(x["price_pnl_match"] for x in comparisons),
            "v3_only_or_later_entries":sorted(current.keys()-set(same_entry)),
            "h1_checks":hours,"fill_comparisons":comparisons}
    (FOLDER/"artifacts/native-history-reconciliation.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print({k:v for k,v in result.items() if k not in ("h1_checks","fill_comparisons","v3_only_or_later_entries")})


if __name__=="__main__":
    main()
