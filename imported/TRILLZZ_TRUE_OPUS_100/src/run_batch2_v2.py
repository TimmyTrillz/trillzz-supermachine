"""Batch 2 runner on engine v2 (batch 1 runner `run_batch.py` and engine v1 are preserved unchanged).

Usage: python src/run_batch2_v2.py
Gates are pre-registered in outputs/BATCH2_PREREGISTRATION.md (written and hashed before this script was first run).
Also re-simulates the FROZEN batch-1 signal files under v2 for information only (batch-1 decisions stand).
"""
import csv
import hashlib
import importlib
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, SYMBOLS
from fxlab.engine import Signal, BASE, STRESS, ZERO
from fxlab import engine_v2 as E
from fxlab.metrics import bonferroni_t
from fxlab.strategies.common import Context, allowed

OUT = os.path.join(ROOT, "outputs")
V2 = os.path.join(OUT, "v2")
BATCH = 2
MODULES = ["s011_fomc_short_usd", "s012_us_data_shock_drift", "s013_month_end_fix_reversal"]
BLOCKED_MODULE = "s014_016_blocked"
BATCH1_IDS = ["S001", "S002", "S003", "S005", "S006", "S007", "S008", "S009", "S010"]
YEARS = (2023, 2024)
N_RANDOM = 40
SEED = 20261120 + BATCH
SPAN = {2023: (date(2023, 1, 2), date(2023, 12, 31)), 2024: (date(2024, 1, 1), date(2024, 12, 31)),
        "ALL": (date(2023, 1, 2), date(2024, 12, 31))}


def sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def tstats(tr):
    n = len(tr)
    if not n:
        return {"n": 0, "win_pct": None, "gross_exp_pips": None, "net_exp_pips": None, "net_usd": 0.0, "pf": None,
                "t_stat": None}
    g = [t.gross_pips for t in tr]; x = [t.net_pips_incl_comm for t in tr]; u = [t.pnl_usd for t in tr]
    mu = sum(x) / n
    sd = (sum((v - mu) ** 2 for v in x) / (n - 1)) ** 0.5 if n > 1 else 0.0
    gw = sum(v for v in u if v > 0); gl = -sum(v for v in u if v < 0)
    return {"n": n, "win_pct": 100.0 * sum(1 for v in u if v > 0) / n, "gross_exp_pips": sum(g) / n,
            "net_exp_pips": mu, "net_usd": sum(u), "pf": gw / gl if gl > 0 else None,
            "t_stat": mu / (sd / math.sqrt(n)) if sd > 0 else None}


def year(prep, t):
    return prep.data[t.symbol].ts[t.entry_i].year


def full_stats(prep, tr, cost):
    r = {}
    for key in ("ALL",) + YEARS:
        sub = tr if key == "ALL" else [t for t in tr if year(prep, t) == key]
        st = tstats(sub)
        a = E.account_path(prep, sub, cost, *SPAN[key])
        st.update({k: v for k, v in a.items() if k != "series"})
        if key == "ALL":
            r["_series"] = [(d.isoformat(), round(v, 4)) for d, v in a["series"]]
            r["funded_feasibility_0.5pct"] = E.funded_feasibility(sub, a, 0.5)
        r[str(key)] = st
    for s in SYMBOLS:
        for y in YEARS:
            r[f"{s}_{y}"] = tstats([t for t in tr if t.symbol == s and year(prep, t) == y])
    reasons = defaultdict(int)
    for t in tr:
        reasons[t.reason] += 1
    r["exit_reasons"] = dict(reasons)
    return r


def random_baseline(ctx, prep, sigs, rng):
    pools = {(s, y): [i for i in range(ctx.data[s].n) if ctx.data[s].ts[i].year == y and allowed(ctx, s, i)]
             for s in SYMBOLS for y in YEARS}
    tot = []
    for _ in range(N_RANDOM):
        rs = [Signal(g.symbol, rng.choice(pools[(g.symbol, ctx.data[g.symbol].ts[g.i].year)]),
                     rng.choice(("BUY", "SELL")), g.stop_pips, g.target_pips, g.max_hold) for g in sigs]
        tot.append(sum(t.pnl_usd for t in E.simulate_fixed(prep, rs, BASE, "RND")))
    return sorted(tot)


def decide(r, var_usd, pct):
    """Pre-registered gates (BATCH2_PREREGISTRATION.md), identical in substance to batch 1, net-of-commission units."""
    b, s = r["BASE"], r["STRESS"]
    if b["2023"]["n"] < 30 or b["2023"]["net_usd"] <= 0:
        return "REJECT_DEV", f"2023 BASE net ${b['2023']['net_usd']:.2f} (n={b['2023']['n']}); gate: net>0 and n>=30"
    if b["2024"]["n"] < 30 or b["2024"]["net_usd"] <= 0 or (b["2024"]["pf"] or 0) <= 1.05:
        return "REJECT_VAL", (f"2024 BASE net ${b['2024']['net_usd']:.2f}, PF {b['2024']['pf']}, n={b['2024']['n']}; "
                              "gate: net>0, PF>1.05, n>=30")
    if s["ALL"]["net_usd"] <= 0:
        return "REJECT_ROBUST", f"STRESS 2023-24 net ${s['ALL']['net_usd']:.2f} <= 0"
    if not any(v > 0 for v in var_usd):
        return "REJECT_ROBUST", "no pre-registered neighbour variant net positive at BASE"
    if b["ALL"]["breach_hyp_max_dd_10pct"] or b["ALL"]["breach_hyp_daily_loss_5pct"]:
        return "REJECT_RISK", "breaches hypothetical 10% max-DD or 5% daily-loss limit at 0.01 lot"
    if pct < 90 or (b["ALL"]["t_stat"] or 0) < 2.0:
        return "WATCHLIST", f"passes dev/val/stress; random-entry pct {pct:.0f} or t {(b['ALL']['t_stat'] or 0):.2f} weak"
    return "CANDIDATE", "passes all pre-registered gates (2024 = validation, not holdout; not a profitability claim)"


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.writer(f); w.writerow(header); w.writerows(rows)
    return path


def trades_rows(prep, sid, tr):
    rows = []
    for t in tr:
        b = prep.data[t.symbol]
        rows.append([sid, t.symbol, b.ts_str[t.sig_i], b.ts_str[t.entry_i], b.ts_str[t.exit_i], t.side, f"{t.entry:.5f}",
                     f"{t.exit:.5f}", t.stop_pips, t.target_pips, t.max_hold, t.reason, f"{t.gross_pips:.2f}",
                     f"{t.pnl_pips:.2f}", f"{t.net_pips_incl_comm:.2f}", f"{t.pnl_usd:.4f}", f"{t.spread_entry_pips:.2f}",
                     f"{t.spread_exit_pips:.2f}", f"{t.slip_pips:.2f}", f"{t.commission_usd:.2f}"])
    return rows


TRADE_HDR = ["strategy_id", "symbol", "signal_bar_open", "entry_bar_open", "exit_bar_open", "side", "entry_px", "exit_px",
             "stop_pips", "target_pips", "max_hold", "exit_reason", "gross_pips", "pips_after_spread_slip",
             "net_pips_incl_commission", "pnl_usd_0.01lot", "spread_entry_pips", "spread_exit_pips", "slippage_pips",
             "commission_usd"]


def main():
    t0 = datetime.utcnow()
    ctx = Context()
    prep = E.Prepared(ctx.data)
    rng = random.Random(SEED)
    hashes = {"engine_version": E.ENGINE_VERSION, "source": {}, "outputs": {}}
    for f in ("src/fxlab/engine_v2.py", "src/fxlab/engine.py", "src/fxlab/engine_v1_frozen.py", "src/fxlab/data.py",
              "src/fxlab/tz.py", "src/fxlab/indicators.py", "src/fxlab/strategies/common.py", "src/run_batch2_v2.py"):
        hashes["source"][f] = sha(os.path.join(ROOT, f))
    results, ledger = {}, []
    for m in MODULES:
        mod = importlib.import_module(f"fxlab.strategies.{m}")
        sid = mod.SPEC["id"]
        cp = f"src/fxlab/strategies/{m}.py"
        hashes["source"][cp] = sha(os.path.join(ROOT, cp))
        raw = mod.generate(ctx, mod.PARAMS)
        sigs, base_tr, rej = E.accept_non_overlapping(prep, raw, BASE, sid)
        r = {"spec": mod.SPEC, "params": mod.PARAMS, "code_path": cp, "engine": E.ENGINE_VERSION,
             "raw_signal_count": len(raw), "accepted_signal_count": len(sigs), "rejected": rej}
        sp = write_csv(os.path.join(OUT, "signals", f"{sid}.csv"),
                       ["strategy_id", "symbol", "signal_bar_open", "side", "stop_pips", "target_pips", "max_hold_bars"],
                       [[sid, g.symbol, ctx.data[g.symbol].ts_str[g.i], g.side, g.stop_pips, g.target_pips, g.max_hold]
                        for g in sigs])
        hashes["outputs"][os.path.relpath(sp, ROOT).replace("\\", "/")] = sha(sp)
        for cost, tr in ((BASE, base_tr), (STRESS, E.simulate_fixed(prep, sigs, STRESS, sid)),
                         (ZERO, E.simulate_fixed(prep, sigs, ZERO, sid))):
            r[cost.name] = full_stats(prep, tr, cost)
            tp = write_csv(os.path.join(V2, "trades", f"{sid}_{cost.name}.csv"), TRADE_HDR, trades_rows(prep, sid, tr))
            hashes["outputs"][os.path.relpath(tp, ROOT).replace("\\", "/")] = sha(tp)
        var_usd, r["variants"] = [], []
        for k, vp in enumerate(mod.VARIANTS, 1):
            vs, vtr, _ = E.accept_non_overlapping(prep, mod.generate(ctx, vp), BASE, f"{sid}v{k}")
            vb = full_stats(prep, vtr, BASE); vst = full_stats(prep, E.simulate_fixed(prep, vs, STRESS, sid), STRESS)
            vz = full_stats(prep, E.simulate_fixed(prep, vs, ZERO, sid), ZERO)
            for x in (vb, vst, vz):
                x.pop("_series", None)
            var_usd.append(vb["ALL"]["net_usd"])
            r["variants"].append({"params": vp, "BASE": vb, "STRESS": vst, "ZERO_DIAGNOSTIC": vz})
            for nm, a in (("BASE", vb), ("STRESS", vst)):
                ledger.append([sid, f"VARIANT_{k}@v2", json.dumps(vp), nm, a["ALL"]["n"], f"{a['2023']['net_usd']:.2f}",
                               f"{a['2024']['net_usd']:.2f}", f"{a['ALL']['net_usd']:.2f}", f"{a['ALL']['pf'] or 0:.3f}",
                               f"{a['ALL']['t_stat'] or 0:.2f}", f"{a['ALL']['max_dd_usd']:.2f}", "SENSITIVITY_ONLY",
                               "pre-registered neighbour; never used for selection"])
        rnd = random_baseline(ctx, prep, sigs, rng)
        pct = 100.0 * sum(1 for v in rnd if v < r["BASE"]["ALL"]["net_usd"]) / len(rnd)
        r["random_baseline"] = {"n_sets": len(rnd), "mean": sum(rnd) / len(rnd), "p10": rnd[len(rnd) // 10],
                                "p90": rnd[int(len(rnd) * 0.9)], "actual_percentile": pct}
        r["decision"], r["decision_reason"] = decide(r, var_usd, pct)
        for nm in ("BASE", "STRESS", "ZERO_DIAGNOSTIC"):
            a = r[nm]
            ledger.append([sid, "PRIMARY@v2", json.dumps(mod.PARAMS), nm, a["ALL"]["n"], f"{a['2023']['net_usd']:.2f}",
                           f"{a['2024']['net_usd']:.2f}", f"{a['ALL']['net_usd']:.2f}", f"{a['ALL']['pf'] or 0:.3f}",
                           f"{a['ALL']['t_stat'] or 0:.2f}", f"{a['ALL']['max_dd_usd']:.2f}",
                           r["decision"] if nm == "BASE" else "", r["decision_reason"] if nm == "BASE" else ""])
        results[sid] = r
        b = r["BASE"]
        print(f"{sid}: n={b['ALL']['n']} 23=${b['2023']['net_usd']:.2f} 24=${b['2024']['net_usd']:.2f} "
              f"STRESS=${r['STRESS']['ALL']['net_usd']:.2f} gross={b['ALL']['gross_exp_pips']:.2f}p "
              f"net={b['ALL']['net_exp_pips']:.2f}p t={b['ALL']['t_stat']} rnd={pct:.0f} -> {r['decision']}")
    blk = importlib.import_module(f"fxlab.strategies.{BLOCKED_MODULE}")
    hashes["source"][f"src/fxlab/strategies/{BLOCKED_MODULE}.py"] = sha(os.path.join(ROOT, "src/fxlab/strategies",
                                                                                     f"{BLOCKED_MODULE}.py"))
    for spec in blk.BLOCKED:
        results[spec["id"]] = {"spec": spec, "status": "BLOCKED_DATA"}
        ledger.append([spec["id"], "PRIMARY", "", "N/A", 0, "", "", "", "", "", "", "BLOCKED_DATA", spec["blocker"]])
    # ---- information-only: frozen batch-1 signals re-simulated under v2 ----
    reeval = {}
    for sid in BATCH1_IDS:
        with open(os.path.join(OUT, "signals", f"{sid}.csv")) as f:
            rows = list(csv.DictReader(f))
        idx = {s: {t: i for i, t in enumerate(ctx.data[s].ts_str)} for s in SYMBOLS}
        sigs = [Signal(x["symbol"], idx[x["symbol"]][x["signal_bar_open"]], x["side"], int(x["stop_pips"]),
                       int(x["target_pips"]), int(x["max_hold_bars"])) for x in rows]
        rr = {}
        for cost in (BASE, STRESS, ZERO):
            tr = E.simulate_fixed(prep, sigs, cost, sid)
            rr[cost.name] = full_stats(prep, tr, cost)
            if cost is not BASE:
                rr[cost.name].pop("_series", None)
        rr["v1_signal_count"] = len(sigs)
        reeval[sid] = rr
        a = rr["BASE"]
        ledger.append([sid, "PRIMARY_REEVAL@v2", "frozen batch-1 signal file", "BASE", a["ALL"]["n"],
                       f"{a['2023']['net_usd']:.2f}", f"{a['2024']['net_usd']:.2f}", f"{a['ALL']['net_usd']:.2f}",
                       f"{a['ALL']['pf'] or 0:.3f}", f"{a['ALL']['t_stat'] or 0:.2f}", f"{a['ALL']['max_dd_usd']:.2f}",
                       "INFO_ONLY", "batch-1 v1 decision stands; v2 re-simulation for comparison"])
    # ---- write results ----
    rp = os.path.join(OUT, "batches", "batch2_results.json")
    with open(rp, "w") as f:
        json.dump({"batch": BATCH, "engine": E.ENGINE_VERSION, "started_utc": t0.isoformat(),
                   "finished_utc": datetime.utcnow().isoformat(), "costs": [BASE.describe(), STRESS.describe(),
                                                                            ZERO.describe()],
                   "results": results, "batch1_reeval_v2": reeval}, f, indent=1, default=str)
    hashes["outputs"]["outputs/batches/batch2_results.json"] = sha(rp)
    lp = os.path.join(OUT, "TRIAL_LEDGER.csv")
    with open(lp, "a", newline="") as f:
        w = csv.writer(f)
        for row in ledger:
            w.writerow(row + [BATCH, t0.isoformat(timespec="seconds")])
    # ---- complete results CSV ----
    hdr = ["strategy_id", "name", "engine", "cost_model", "trades_total", "trades_2023", "trades_2024", "net_usd_2023",
           "net_usd_2024", "net_usd_total", "win_pct", "profit_factor", "gross_expectancy_pips", "net_expectancy_pips_incl_comm",
           "t_stat_net", "max_dd_usd_daily_mtm", "max_dd_pct_of_5000", "worst_day_usd", "max_concurrent_positions",
           "hyp_10pct_dd_breach", "funded_lot_for_0.5pct_risk", "funded_scaled_max_dd_pct", "funded_would_breach_10pct_dd",
           "funded_would_breach_5pct_daily", "random_entry_percentile", "decision", "decision_reason"]
    rows = []
    for sid, r in results.items():
        if r.get("status"):
            rows.append([sid, r["spec"]["name"], "-", "N/A"] + [""] * 21 + ["BLOCKED_DATA", r["spec"]["blocker"]])
            continue
        for nm in ("BASE", "STRESS", "ZERO_DIAGNOSTIC"):
            a = r[nm]; ff = a["funded_feasibility_0.5pct"] or {}
            rows.append([sid, r["spec"]["name"], E.ENGINE_VERSION, nm, a["ALL"]["n"], a["2023"]["n"], a["2024"]["n"],
                         f"{a['2023']['net_usd']:.2f}", f"{a['2024']['net_usd']:.2f}", f"{a['ALL']['net_usd']:.2f}",
                         f"{a['ALL']['win_pct']:.1f}", f"{a['ALL']['pf'] or 0:.3f}", f"{a['ALL']['gross_exp_pips']:.3f}",
                         f"{a['ALL']['net_exp_pips']:.3f}", f"{a['ALL']['t_stat'] or 0:.2f}", f"{a['ALL']['max_dd_usd']:.2f}",
                         f"{a['ALL']['max_dd_pct']:.2f}", f"{a['ALL']['worst_day_usd']:.2f}",
                         a["ALL"]["max_concurrent_positions"], a["ALL"]["breach_hyp_max_dd_10pct"],
                         ff.get("lot_for_risk"), f"{ff.get('scaled_max_dd_pct', 0):.2f}", ff.get("would_breach_10pct_dd"),
                         ff.get("would_breach_5pct_daily"), f"{r['random_baseline']['actual_percentile']:.0f}",
                         r["decision"] if nm == "BASE" else "(see BASE row)", r["decision_reason"] if nm == "BASE" else ""])
    cp = write_csv(os.path.join(OUT, "BATCH2_COMPLETE_RESULTS.csv"), hdr, rows)
    hashes["outputs"]["outputs/BATCH2_COMPLETE_RESULTS.csv"] = sha(cp)
    with open(os.path.join(OUT, "batches", "batch2_hashes.json"), "w") as f:
        json.dump(hashes, f, indent=1)
    n_cfg = sum(1 for row in csv.reader(open(lp)) if len(row) > 3 and row[3] == "BASE" and "REEVAL" not in row[1])
    print(f"BASE configs in ledger (excl. info-only re-evals): {n_cfg}; Bonferroni |t|: {bonferroni_t(n_cfg):.2f}")
    print("batch-1 v2 re-eval BASE net:", {k: round(v["BASE"]["ALL"]["net_usd"], 2) for k, v in reeval.items()})


if __name__ == "__main__":
    main()
