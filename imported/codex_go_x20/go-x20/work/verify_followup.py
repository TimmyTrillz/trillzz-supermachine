from datetime import datetime
from hashlib import sha256
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import math
import sys

root = Path(__file__).resolve().parents[1]
outputs = root / "outputs"
spec = sha256((outputs / "eurusd-followup-spec.txt").read_bytes()).hexdigest()

for path in [outputs / name for name in sys.argv[1:]]:
    report = json.loads(path.read_text())
    assert report["spec_sha256"] == spec
    for item in report["archive_provenance"]:
        assert sha256((root/"work"/"quotes"/item["archive"]).read_bytes()).hexdigest() == item["sha256"]
    is_fix = report["scenario"] == "fix"
    zone = ZoneInfo("Europe/London" if is_fix else "America/New_York")
    side = 1 if is_fix else -1
    latency_distinguished_fills = set()
    for t in report["trade_ledger"]:
        start = datetime.fromisoformat(t["scheduled_entry"])
        finish = datetime.fromisoformat(t["scheduled_exit"])
        assert start.astimezone(zone).strftime("%H:%M") == ("16:05" if is_fix else "08:00")
        assert finish.astimezone(zone).strftime("%H:%M") == ("16:35" if is_fix else "16:00")
        if is_fix:
            assert t["qualifies"] == (round(t["prefx_move_pips"], 8) <= -5)
        for name, (delay, fee, extra) in report["cost_models"].items():
            leg = t["models"][name]
            for key, anchor in (("entry_time", start), ("exit_time", finish)):
                wait = (datetime.fromisoformat(leg[key]) - anchor).total_seconds()*1000
                assert delay <= wait <= 5000
            rebuilt = (leg["exit_quote"] - leg["entry_quote"]) * side * 10_000 - fee - 2*extra
            assert math.isclose(leg["net"], rebuilt, abs_tol=1e-8)
        a = t["models"]["main_250ms"]
        b = t["models"]["stress_1000ms"]
        if (a["entry_time"], a["exit_time"]) != (b["entry_time"], b["exit_time"]):
            latency_distinguished_fills.add(t["date"])
    for chunk in report["primary"].values():
        trades = [t for t in report["trade_ledger"] if t["qualifies"] and
                  chunk["start"] <= t["date"] <= chunk["end"]]
        for mode, group in chunk["models"].items():
            peak = equity = dd = 0.0
            for t in trades:
                x = t["models"][mode]
                dd = max(dd, peak - equity - x["equity_min"], x["within_drawdown"])
                peak = max(peak, equity + x["equity_max"])
                equity += x["net"]
            assert math.isclose(dd, group["max_tick_drawdown_pips"], abs_tol=1e-8)
            assert math.isclose(equity, group["net_pips"], abs_tol=1e-8)
    print(path.name, "archives, clocks, cost arithmetic and equity totals verified.",
          len(latency_distinguished_fills), "days with different arrival quotes by latency.")

