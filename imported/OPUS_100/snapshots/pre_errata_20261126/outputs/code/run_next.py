"""Batch 3 (post-diagnostics): implements ONLY the pre-registered, diagnostic-supported leg(s): S034 leg A (EURUSD SELL, broker 09:00-15:00).
One configuration, no variants. Simulated with engine_v2 (primary) and v1 (continuity). Writes NEXT_BATCH_RESULTS.csv covering EVERY
diagnostic and every strategy trial of this phase, appends S034 rows to TRIAL_LEDGER.csv, writes signals/S034.csv and trades/S034_trades_v2.csv."""
import os, sys, csv, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, engine_v2 as V
from engine import load, stats, ROOT, Emitter, write_signals, PIP
OUT = os.path.join(ROOT, "outputs")
REG = open(os.path.join(OUT, "NEXT_BATCH_REGISTER.sha256")).read().split()[0]
assert hashlib.sha256(open(os.path.join(OUT, "NEXT_BATCH_REGISTER.csv"), "rb").read()).hexdigest() == REG
D = json.load(open(os.path.join(OUT, "data_checks", "diagnostics_next.json")))
VER = D["VERDICTS"]

# ---------- S034 leg A: pre-registered config ----------
def s034_legA():
    em = Emitter("S034"); b = load("EURUSD")
    for i in range(b.n - 1):
        if not (b.hour[i] == 8 and b.minute[i] == 45) or b.wd[i] >= 5: continue
        if b.t[i + 1][11:16] != "09:00": continue        # next bar must be the 09:00 bar (no gap)
        em.emit(b, i, "SELL", 50, 100, 24)
    return em.rows
rows = s034_legA()
write_signals("S034", rows)
legA_supported = VER["S034"]["EURUSD legA_local-session SELL"]["SUPPORTED"]
assert legA_supported, "S034 leg A was not supported by pre-registered diagnostics; must not be implemented"
res = {}
for sc in ("base", "stress"):
    t2 = V.simulate_v2(rows, sc); t1 = E.simulate(rows, sc)
    eq, mdd, endbal = V.daily_equity_v2(t2, scen=sc)
    res[sc] = dict(v2=t2, v1=t1, mdd=round(mdd, 2), end=round(endbal, 2))
with open(os.path.join(OUT, "trades", "S034_trades_v2_base.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["sid", "sym", "side", "signal_bar_open", "entry_bar", "exit_bar", "reason", "pips", "net_usd"])
    for t in res["base"]["v2"]: w.writerow([t["sid"], t["sym"], t["side"], t["sig_t"], t["entry_t"], t["exit_t"], t["reason"], round(t["pips"], 2), round(t["net"], 3)])
def ys(tr, y): return stats([t for t in tr if t["year"] == y])

# ---------- ledger append (original schema; engine noted in reason) ----------
LED = os.path.join(OUT, "TRIAL_LEDGER.csv"); cols = next(csv.reader(open(LED)))
have = {r["trial_id"] for r in csv.DictReader(open(LED))}
with open(LED, "a", newline="") as fh:
    w = csv.DictWriter(fh, cols)
    for sc in ("base", "stress"):
        tid = f"S034-V1-{sc}-engine_v2"
        if tid in have: continue
        t2 = res[sc]["v2"]; a, b_ = ys(t2, "2023"), ys(t2, "2024"); tot = stats(t2)
        w.writerow(dict(trial_id=tid, strategy_id="S034", variant=1, params=json.dumps(dict(legA="EURUSD SELL 09:00-15:00 broker", stop=50, target=100, hold=24)), scenario=sc, signals=len(rows),
                        n_2023=a["n"], net_2023=a["net"], exp_pips_2023=a["exp_pips"], t_2023=a["t"], n_2024=b_["n"], net_2024=b_["net"], exp_pips_2024=b_["exp_pips"], t_2024=b_["t"],
                        net_total=tot["net"], pf_total=tot["pf"], net_by_pair=json.dumps({"EURUSD": tot["net"]}), role="pre_registered_single_config",
                        decision_reason="engine v2.0.0; pre-registered config (register sha256 " + REG[:12] + ")"))

# ---------- NEXT_BATCH_RESULTS.csv ----------
H = ["record_id", "hypothesis_id", "record_type", "decisive", "detail", "pair", "n_2023", "stat_2023", "n_2024", "stat_2024", "n_total", "stat_total", "stat_unit", "ci95_lo", "ci95_hi", "ci90_lo", "ci90_hi", "break_even_pips", "t_naive", "effect_size_mean_over_sd", "verdict", "reason"]
R = []
def add(**k): R.append({h: k.get(h, "") for h in H})
n = 0
def rid():
    global n; n += 1; return f"NB{n:03d}"
for sym, r in D["S034"].items():
    for leg in [k for k in r if k.startswith("leg")]:
        v = r[leg]; p = v["pooled"]; dec = (sym == "EURUSD")
        verd = VER["S034"].get(f"{sym} {leg}", None)
        verdict = ("SUPPORTED" if verd["SUPPORTED"] else "NOT_SUPPORTED") if verd else "secondary_diagnostic_no_decision"
        add(record_id=rid(), hypothesis_id="S034", record_type="diagnostic_event_study", decisive="yes" if dec else "no", detail=leg, pair=sym, n_2023=v["y2023"]["n"], stat_2023=v["y2023"]["mean"], n_2024=v["y2024"]["n"], stat_2024=v["y2024"]["mean"], n_total=p["n"], stat_total=p["mean"], stat_unit="traded-direction mean pips (gross, per trade)",
            ci95_lo=p["ci95"][0], ci95_hi=p["ci95"][1], ci90_lo=p["ci90"][0], ci90_hi=p["ci90"][1], break_even_pips=v["break_even_pips"], t_naive=p["t_naive"], effect_size_mean_over_sd=p["effect_size_mean_over_sd"], verdict=verdict,
            reason=("passed all 4 pre-registered criteria (2023>0, 2024>0, 95%%CI lower>0, mean>=break-even); CI lower bound only +%.3f pip" % p["ci95"][0]) if verdict == "SUPPORTED" else ("failed: " + ", ".join(c for c, ok in zip(VER["S034"][f"{sym} {leg}"]["criteria"], VER["S034"][f"{sym} {leg}"]["passed"]) if not ok)) if verd else "non-primary pair/leg; reported for completeness; paper found only EURUSD profitable after costs")
for key, v in D["S035"].items():
    p = v["pooled"]; dec = v["decisive"]
    vd = VER["S035"] if dec else None
    add(record_id=rid(), hypothesis_id="S035", record_type="diagnostic_predictive_weekly", decisive="yes" if dec else "no", detail=f"TSMOM sign({key}) -> next-week return", pair="pooled 4 pairs", n_2023=v["y2023"]["n"], stat_2023=v["y2023"]["mean"], n_2024=v["y2024"]["n"], stat_2024=v["y2024"]["mean"], n_total=p["n"], stat_total=p["mean"], stat_unit="mean pips per week (pooled over pairs, continuation-signed, gross)",
        ci95_lo=p["ci95"][0], ci95_hi=p["ci95"][1], ci90_lo=p["ci90"][0], ci90_hi=p["ci90"][1], break_even_pips=v["break_even_pips"], t_naive=p["t_naive"], effect_size_mean_over_sd=p["effect_size_mean_over_sd"],
        verdict=("NOT_SUPPORTED" if not vd["SUPPORTED"] else "SUPPORTED") if dec else "sensitivity_non_decisive",
        reason=("failed: " + ", ".join(c for c, ok in zip(vd["criteria"], vd["passed"]) if not ok)) if dec else ("sign/size differs by lookback; CI includes 0; multiple-comparison, not used for selection"))
h3 = D["S036"]
add(record_id=rid(), hypothesis_id="S036", record_type="diagnostic_overlay", decisive="yes", detail="TSMOM(J=8) mean by trailing-4w-vol tercile; diff (low+mid)-high", pair="pooled", n_total=h3["diff_lowmid_minus_high"]["n_pairweeks"], stat_total=h3["diff_lowmid_minus_high"]["point"], stat_2023=h3["diff_2023"], stat_2024=h3["diff_2024"],
    stat_unit="difference in mean pips (low+mid minus high)", ci90_lo=h3["diff_lowmid_minus_high"]["ci90"][0], ci90_hi=h3["diff_lowmid_minus_high"]["ci90"][1], verdict="NOT_SUPPORTED",
    reason="wrong sign / CI includes 0; expanding tercile classification put 241 of 334 pair-weeks in 'low' and only 10 in 'high' (2023-24 vol below the 2022 history) so the test is nearly uninformative; overlay on an unsupported base signal; no strategy")
for k, nm in (("S037", "dollar-factor weekly trend (J=4w)"), ("S039", "cross-sectional momentum top-minus-bottom (J=4w)")):
    v = D[k]; p = v["pooled"]
    add(record_id=rid(), hypothesis_id=k, record_type="diagnostic_predictive_weekly", decisive="yes", detail=nm, pair="4 pairs (factor)" if k == "S037" else "top/bottom of 4", n_2023=v["y2023"]["n"], stat_2023=v["y2023"]["mean"], n_2024=v["y2024"]["n"], stat_2024=v["y2024"]["mean"], n_total=p["n"], stat_total=p["mean"], stat_unit="mean pips per week (gross)",
        ci95_lo=p["ci95"][0], ci95_hi=p["ci95"][1], ci90_lo=p["ci90"][0], ci90_hi=p["ci90"][1], break_even_pips=v["break_even_pips"], t_naive=p["t_naive"], effect_size_mean_over_sd=p["effect_size_mean_over_sd"], verdict="NOT_SUPPORTED",
        reason="failed: " + ", ".join(c for c, ok in zip(VER[k]["criteria"], VER[k]["passed"]) if not ok))
for sc in ("base", "stress"):
    t2 = res[sc]["v2"]; t1 = res[sc]["v1"]; a, b_ = ys(t2, "2023"), ys(t2, "2024"); tot = stats(t2); a1, b1 = ys(t1, "2023"), ys(t1, "2024")
    ok = tot["net"] > 0 and a["net"] > 0 and b_["net"] > 0
    add(record_id=rid(), hypothesis_id="S034", record_type="strategy_backtest_engine_v2", decisive="yes", detail=f"S034 EURUSD SELL 09:00-15:00 broker, stop50/target100/hold24, {sc} costs", pair="EURUSD", n_2023=a["n"], stat_2023=a["net"], n_2024=b_["n"], stat_2024=b_["net"], n_total=tot["n"], stat_total=tot["net"], stat_unit="net USD at 0.01 lot",
        t_naive=tot["t"], verdict=("PASS_BOTH_YEARS" if ok else "FAIL"),
        reason=f"win {tot['win']}, PF {tot['pf']}, max daily-equity DD ${res[sc]['mdd']}, v1-engine net 2023/2024 = {a1['net']}/{b1['net']}")
VERD_S034 = {sc: stats(res[sc]["v2"]) for sc in res}
json.dump({sc: dict(n=len(res[sc]["v2"]), net=VERD_S034[sc]["net"], by_year={y: ys(res[sc]["v2"], y) for y in ("2023", "2024")}, mdd=res[sc]["mdd"], exits={k: sum(1 for t in res[sc]["v2"] if t["reason"] == k) for k in {t["reason"] for t in res[sc]["v2"]}}) for sc in res}, open(os.path.join(OUT, "data_checks", "s034_backtest.json"), "w"), indent=1)
with open(os.path.join(OUT, "NEXT_BATCH_RESULTS.csv"), "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, H); w.writeheader(); w.writerows(R)
for r in R:
    if r["record_type"].startswith("strategy"): print(r["detail"], r["n_total"], r["stat_2023"], r["stat_2024"], r["stat_total"], r["verdict"], r["reason"])
print("rows", len(R), "signals", len(rows), "sha", hashlib.sha256(open(os.path.join(OUT, "signals", "S034.csv"), "rb").read()).hexdigest()[:16])
