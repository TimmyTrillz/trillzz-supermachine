from datetime import datetime, timedelta
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import math
import statistics
import sys

from daily_breakout import NEW_YORK, weekdays
from mean_reversion import MODELS

ROOT = Path(__file__).resolve().parents[1]
out = ROOT/"outputs"
filename = sys.argv[1] if len(sys.argv) > 1 else "daily-fx-mean-reversion-results.json"
report = json.loads((out/filename).read_text())
assert report["spec_sha256"] == sha256((out/"daily-fx-mean-reversion-spec.txt").read_bytes()).hexdigest()
assert set(report["symbols"]) == {"USDCHF", "USDCAD"}
raw_checks = 0
for symbol, measures in report["symbols"].items():
    for source in measures["archive_provenance"]:
        path = ROOT/"work"/"quotes"/source["archive"]
        assert sha256(path.read_bytes()).hexdigest() == source["sha256"]
    assert len(measures["archive_provenance"]) == 12
    for cohort in measures["cohorts"].values():
        assert cohort["trades"] == len(cohort["ledger"])
        total = {mode: 0.0 for mode in MODELS}
        for trade in cohort["ledger"]:
            entry = datetime.fromisoformat(trade["intended_entry_utc"])
            exit_ = datetime.fromisoformat(trade["intended_exit_utc"])
            assert entry.astimezone(NEW_YORK).hour == 8
            assert exit_.astimezone(NEW_YORK).hour == (16 if trade["reason"]=="period end" else 8)
            assert trade["signal_day"] < trade["entry_day"] <= trade["exit_day"]
            sig = trade["signal"]
            assert len(sig["lookback_closes"]) == 20 and all(d < trade["signal_day"] for d, _ in sig["lookback_closes"])
            values = [p for _, p in sig["lookback_closes"]]
            assert math.isclose(statistics.fmean(values), sig["mean"], abs_tol=1e-12)
            assert math.isclose(statistics.pstdev(values), sig["stdev"], abs_tol=1e-12)
            assert abs(sig["z_score"]) >= 2 and trade["side"] * sig["z_score"] < 0
            assert math.isclose((sig["signal_mid_close"] - sig["mean"]) / sig["stdev"], sig["z_score"])
            start = entry.astimezone(NEW_YORK).date()
            end = exit_.astimezone(NEW_YORK).date()
            if trade["reason"] == "five-weekday cap":
                assert len(list(weekdays(start, end))) >= 6
            cutoffs = sum(3 if day.weekday()==2 else 1
                          for day in weekdays(start,end-timedelta(days=1)))
            for mode, (latency, usd_fee, slip, swap) in MODELS.items():
                m = trade["models"][mode]
                fee = usd_fee * m["entry_midquote"]
                assert math.isclose(m["commission_pips"], fee)
                assert m["rollover_units"] == cutoffs
                assert math.isclose(m["financing_debit_pips"], cutoffs * swap)
                for edge, anchor in (("entry",entry),("exit",exit_)):
                    fill = datetime.fromisoformat(m[edge+"_time_utc"])
                    wait = round((fill-anchor).total_seconds()*1000)
                    assert latency <= wait <= 60_000
                gross = (m["exit_bid_ask_quote"]-m["entry_bid_ask_quote"])*trade["side"]*10_000
                net = gross - fee - slip*2 - swap*cutoffs
                assert math.isclose(net,m["net_pips"],abs_tol=1e-8)
                total[mode] += m["net_pips"]
        for mode, summary in cohort["models"].items():
            daily = list(summary["daily"].values())
            assert math.isclose(total[mode],summary["net_pips"],abs_tol=1e-8)
            assert math.isclose(sum(d["change_pips"] for d in daily),summary["net_pips"],abs_tol=1e-8)
            assert math.isclose(max(d["running_drawdown_pips"] for d in daily),
                                summary["max_drawdown_pips"],abs_tol=1e-8)
        if not cohort["ledger"]:
            continue
        example = cohort["ledger"][0]
        for event in ("entry","exit"):
            anchor = datetime.fromisoformat(example["intended_"+event+"_utc"])
            local = anchor-timedelta(hours=5)
            path = ROOT/"work"/"quotes"/f"{symbol}_{local:%Y%m}.zip"
            second = local.strftime("%Y%m%d %H%M%S").encode()
            cap = (local+timedelta(seconds=60)).strftime("%Y%m%d %H%M%S").encode()+b"000"
            with ZipFile(path) as z:
                with z.open(next(n for n in z.namelist() if n.endswith(".csv"))) as f:
                    found = [line.split(b",") for line in f if second<=line[:18]<=cap]
            found.sort(key=lambda x:x[0])
            direction = example["side"] if event=="entry" else -example["side"]
            for mode,(latency,*_) in MODELS.items():
                threshold = second+f"{latency:03}".encode() if latency<1000 else (
                    local+timedelta(seconds=1)).strftime("%Y%m%d %H%M%S").encode()+b"000"
                line = next(x for x in found if x[0]>=threshold and 0<float(x[1])<=float(x[2]))
                price = float(line[2 if direction>0 else 1])
                event_time = datetime.strptime(line[0].decode(),"%Y%m%d %H%M%S%f")+timedelta(hours=5)
                used = datetime.fromisoformat(example["models"][mode][event+"_time_utc"]).replace(tzinfo=None)
                assert used == event_time
                assert example["models"][mode][event+"_bid_ask_quote"] == price
                raw_checks += 1
print("Verified 24 archives, timestamps, rollover units, trade arithmetic, daily equity, and",
      raw_checks, "fills read independently from the raw archives.")


