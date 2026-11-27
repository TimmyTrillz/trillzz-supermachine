"""P1 worst-case stress test against BOTH internal stops ($50 daily, $150 overall). Prices/replay exposure only.
Shocks: worst observed 2023-24 open gap, worst 15-minute adverse move, worst daily close move (from scenario_numbers.json)
and the hypothetical 5% shock, applied instantaneously to (a) full P1 capacity $5,000 and (b) the largest concurrent
notional each strategy actually reached in the P1 replay. Writes outputs/v9/P1_STRESS_TEST.csv and p1_stress.json."""
import csv, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
O = os.path.join(ROOT, "outputs")
sc = json.load(open(os.path.join(O, "v8", "scenario_numbers.json")))
shocks = {"worst_open_gap": max(v["pct"] for v in sc["INFO_post_first_run_worst_open_gap_vs_prev_close"].values()) / 100,
          "worst_15min_move": max(v["pct"] for v in sc["worst_adverse_15min_move"].values()) / 100,
          "worst_daily_close_move": max(v["pct"] for v in sc["worst_daily_close_move"].values()) / 100,
          "hypothetical_5pct": 0.05}
rows = [["FULL P1 CAPACITY", 5000.0]]
for r in csv.DictReader(open(os.path.join(O, "RISK_COMPLIANT_REPLAY.csv"))):
    if r["scenario"] == "P1" and r["sizing"] == "FIXED_MIN" and r["strategy_id"] not in ("S008", "S008R_V1CMP"):
        rows.append([r["strategy_id"], float(r["max_concurrent_notional_usd"] or 0)])
out = []
for name, n in rows:
    rec = [name, f"{n:.0f}"]
    for k, s in shocks.items():
        loss = n * s
        rec += [f"{loss:.2f}", "BREACH" if loss > 50 else "ok", "BREACH" if loss > 150 else "ok"]
    out.append(rec)
hdr = ["book", "notional_usd"]
for k in shocks:
    hdr += [f"{k}_loss_usd", f"{k}_vs_50_daily", f"{k}_vs_150_overall"]
with open(os.path.join(O, "v9", "P1_STRESS_TEST.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(hdr); w.writerows(out)
lim = {k: {"max_notional_within_50": 50 / s, "max_notional_within_150": 150 / s} for k, s in shocks.items()}
json.dump({"shocks": shocks, "notional_limits": lim}, open(os.path.join(O, "v9", "p1_stress.json"), "w"), indent=1)
print(json.dumps({"shocks": shocks, "limits": lim}, indent=1)); [print(r) for r in out]
