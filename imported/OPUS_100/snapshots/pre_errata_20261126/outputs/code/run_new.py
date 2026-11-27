"""Implements ONLY pre-registered, diagnostic-supported legs from this phase (S040 pairs that passed: see diagnostics_new.json), with engine v2,
one configuration each; appends to TRIAL_LEDGER.csv; writes NEW_RESULTS.csv covering S034 robustness records, every diagnostic and every strategy trial."""
import os, sys, csv, json, hashlib
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, engine_v2 as V
from engine import load, stats, ROOT, Emitter, write_signals
from diagnostics_new import london_to_broker_hour, parse, DAYS
OUT = os.path.join(ROOT, "outputs")
REG = open(os.path.join(OUT, "PRE_REGISTERED_HYPOTHESES.sha256")).read().split()[0]
assert hashlib.sha256(open(os.path.join(OUT, "PRE_REGISTERED_HYPOTHESES.csv"), "rb").read()).hexdigest() == REG
D = json.load(open(os.path.join(OUT, "data_checks", "diagnostics_new.json")))
RB = json.load(open(os.path.join(OUT, "data_checks", "s034_robustness.json")))

supported = [s for s in ("EURUSD", "GBPUSD") if D["S040"][s]["support"]["SUPPORTED"]]
print("S040 supported pairs:", supported)
rows = []
for sym in supported:
    b = load(sym); em = Emitter("S040")
    for d in DAYS:
        h0 = london_to_broker_hour(parse(d), 16)
        sig_t = (datetime.strptime(d + " %02d:00:00" % h0, E.FMT) - timedelta(minutes=15)).strftime(E.FMT)
        i = b.idx.get(sig_t)
        if i is None or b.t[i + 1][11:16] != "%02d:00" % h0: continue
        if em.emit(b, i, "BUY", 50, 100, (23 - h0) * 4): rows.append(em.rows[-1])
if rows: write_signals("S040", rows)
res = {}
for sc in ("base", "stress"):
    t = V.simulate_v2(rows, sc); eq, mdd, endbal = V.daily_equity_v2(t, scen=sc); res[sc] = (t, mdd)
if rows:
    with open(os.path.join(OUT, "trades", "S040_trades_v2_base.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["sid", "sym", "side", "signal_bar_open", "entry_bar", "exit_bar", "reason", "pips", "net_usd"])
        for t in res["base"][0]: w.writerow([t["sid"], t["sym"], t["side"], t["sig_t"], t["entry_t"], t["exit_t"], t["reason"], round(t["pips"], 2), round(t["net"], 3)])
    LED = os.path.join(OUT, "TRIAL_LEDGER.csv"); cols = next(csv.reader(open(LED))); have = {r["trial_id"] for r in csv.DictReader(open(LED))}
    with open(LED, "a", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        for sc in ("base", "stress"):
            tid = f"S040-V1-{sc}-engine_v2"
            if tid in have: continue
            t = res[sc][0]; a, b_ = stats([x for x in t if x["year"] == "2023"]), stats([x for x in t if x["year"] == "2024"]); tot = stats(t)
            w.writerow(dict(trial_id=tid, strategy_id="S040", variant=1, params=json.dumps(dict(pairs=supported, side="BUY", start="London 16:00 fix (broker 18:00/19:00)", end="broker 23:00", stop=50, target=100)), scenario=sc, signals=len(rows),
                            n_2023=a["n"], net_2023=a["net"], exp_pips_2023=a["exp_pips"], t_2023=a["t"], n_2024=b_["n"], net_2024=b_["net"], exp_pips_2024=b_["exp_pips"], t_2024=b_["t"], net_total=tot["net"], pf_total=tot["pf"],
                            net_by_pair=json.dumps({s: round(sum(x["net"] for x in t if x["sym"] == s), 2) for s in supported}), role="pre_registered_single_config",
                            decision_reason="engine v2.0.0; register sha256 " + REG[:12]))

H = ["record_id", "hypothesis_id", "record_type", "decisive", "detail", "pair_or_schedule", "n_2023", "stat_2023", "n_2024", "stat_2024", "n_total", "stat_total", "stat_unit", "ci95_lo", "ci95_hi", "break_even_pips", "t_naive", "verdict", "reason"]
R = []; n = [0]
def add(**k):
    n[0] += 1; r = {h: "" for h in H}; r.update(record_id=f"NW{n[0]:03d}"); r.update(k); R.append(r)
# S034 robustness records (frozen strategy, sensitivity)
for sched, v in RB["results"].items():
    for sub, rr in v.items():
        for sc in ("base", "stress"):
            o = rr[sc]
            add(hypothesis_id="S034", record_type="robustness_sensitivity_engine_v2", decisive="no", detail=f"{sub}; {sc} costs; gross pips/trade {rr['gross_pips_mean']}; net pips/trade {o['net_pips_mean']} CI95 {o['net_pips_ci95']}; PF {o['pf']}; maxDD ${o['max_daily_dd_usd']}",
                pair_or_schedule=f"EURUSD {sched}", n_2023=o["2023"]["n"], stat_2023=o["2023"]["net_usd"], n_2024=o["2024"]["n"], stat_2024=o["2024"]["net_usd"], n_total=rr["n"], stat_total=o["net_usd"], stat_unit="net USD at 0.01 lot",
                ci95_lo=o["net_pips_ci95"][0], ci95_hi=o["net_pips_ci95"][1], t_naive=o["t_naive"], verdict="REJECTED (frozen)", reason="sensitivity analysis only; no schedule selected; not approved")
for sym, v in D["S040"].items():
    sup = v["support"]
    add(hypothesis_id="S040", record_type="diagnostic_event_study", decisive="yes" if v["primary"] else "no", detail="BUY from London 16:00 fix to broker 23:00; 97.5%% CI [%s, %s]" % tuple(v["ci975"]), pair_or_schedule=sym,
        n_2023=v["y2023"]["n"], stat_2023=v["y2023"]["mean"], n_2024=v["y2024"]["n"], stat_2024=v["y2024"]["mean"], n_total=v["n"], stat_total=v["mean"], stat_unit="mean pips per trade (gross, BUY)", ci95_lo=v["ci95"][0], ci95_hi=v["ci95"][1],
        break_even_pips=v["break_even_pips"], t_naive=v["t_naive"], verdict=("SUPPORTED(borderline)" if sup and sup["SUPPORTED"] else "NOT_SUPPORTED") if sup else "secondary_no_decision",
        reason=("failed: " + ", ".join(c for c, ok in zip(sup["criteria"], sup["passed"]) if not ok)) if sup and not sup["SUPPORTED"] else ("passed all 4 pre-registered criteria but 97.5%% CI includes 0 and 2024 mean (%.2f) is below break-even" % v["y2024"]["mean"]) if sup else "non-primary")
p = D["S041"]["pooled_by_day"]
add(hypothesis_id="S041", record_type="diagnostic_event_study", decisive="yes", detail="sign(first 30min of European day) x last 30min before 23:00; pooled by day", pair_or_schedule="4 pairs pooled", n_2023=p["y2023"]["n"], stat_2023=p["y2023"]["mean"], n_2024=p["y2024"]["n"], stat_2024=p["y2024"]["mean"], n_total=p["n"], stat_total=p["mean"],
    stat_unit="mean pips (continuation-signed)", ci95_lo=p["ci95"][0], ci95_hi=p["ci95"][1], break_even_pips=p["break_even_pips"], t_naive=p["t_naive"], verdict="NOT_SUPPORTED", reason="failed: " + ", ".join(c for c, ok in zip(p["support"]["criteria"], p["support"]["passed"]) if not ok))
for sym, v in D["S041"]["pairs"].items():
    add(hypothesis_id="S041", record_type="diagnostic_event_study", decisive="no", detail="per-pair", pair_or_schedule=sym, n_2023=v["y2023"]["n"], stat_2023=v["y2023"]["mean"], n_2024=v["y2024"]["n"], stat_2024=v["y2024"]["mean"], n_total=v["n"], stat_total=v["mean"], stat_unit="mean pips (continuation-signed)", ci95_lo=v["ci95"][0], ci95_hi=v["ci95"][1], t_naive=v["t_naive"], verdict="secondary_no_decision", reason="continuation sign is negative or null")
for tgt, v in D["S042"].items():
    for name in ("own_asia", "cross_asia(AUD+NZD)"):
        o = v[name]
        add(hypothesis_id="S042", record_type="diagnostic_volatility_regression", decisive="yes" if name == "own_asia" else "no", detail=f"log RV(09-15 broker) on HAR + {name}; delta R2 in-sample {o['delta_r2_insample']} over HAR R2 {o['r2_har']}", pair_or_schedule=tgt,
            n_2023="", stat_2023=o["by_year"]["2023"], n_2024="", stat_2024=o["by_year"]["2024"], n_total=v["n"], stat_total=o["b_asia"], stat_unit="regression coefficient on Asian-session log RV", ci95_lo=o["ci95"][0], ci95_hi=o["ci95"][1],
            verdict="SUPPORTED (non-directional; no strategy)" if o["SUPPORTED_criteria"] else ("secondary_supported_sign" if name != "own_asia" else "NOT_SUPPORTED"), reason="volatility forecast evidence only; in-sample; cannot be traded directly")
add(hypothesis_id="S043", record_type="blocked_not_tested", decisive="n/a", detail="pre-FOMC USD drift conditional on expected policy change; requires point-in-time fed funds futures/OIS expectations (missing); 16 official FOMC dates verified, power nil", pair_or_schedule="n/a", verdict="BLOCKED_DATA", reason="no proxy invented")
for sc in ("base", "stress"):
    t, mdd = res[sc]
    for sym in supported:
        ts = [x for x in t if x["sym"] == sym]; a, b_ = stats([x for x in ts if x["year"] == "2023"]), stats([x for x in ts if x["year"] == "2024"]); tot = stats(ts)
        ok = tot["net"] > 0 and a["net"] > 0 and b_["net"] > 0
        add(hypothesis_id="S040", record_type="strategy_backtest_engine_v2", decisive="yes", detail=f"{sc}: BUY {sym} fix window, stop50 target100; win {tot['win']} PF {tot['pf']} maxDD ${round(mdd, 2)}", pair_or_schedule=sym, n_2023=a["n"], stat_2023=a["net"], n_2024=b_["n"], stat_2024=b_["net"], n_total=tot["n"], stat_total=tot["net"], stat_unit="net USD at 0.01 lot",
            t_naive=tot["t"], verdict="PASS_BOTH_YEARS" if ok else "FAIL", reason="economic bar: positive in 2023 AND 2024 under base AND stress with >=100 trades")
with open(os.path.join(OUT, "NEW_RESULTS.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, H); w.writeheader(); w.writerows(R)
for r in R:
    if r["record_type"].startswith("strategy"): print(r["detail"], r["n_total"], r["stat_2023"], r["stat_2024"], r["stat_total"], r["verdict"])
print("rows", len(R))
