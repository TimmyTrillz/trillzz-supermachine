"""Run one preregistered batch of strategies end to end.

Usage: python src/run_batch.py <batch_no>

Writes (all under outputs/):
  signals/S###.csv                    primary-config signals actually accepted (non-overlapping per symbol, BASE costs)
  trades/S###_<COST>.csv              every simulated trade of the primary config per cost model
  batches/batch<N>_results.json       full metrics (primary, variants, costs, years, symbols, quarters, random baseline)
  TRIAL_LEDGER.csv                    appended: one row per (strategy, config, cost model)
  batches/batch<N>_hashes.json        SHA256 of sources, data and outputs
Decision rules are fixed in outputs/PREREGISTRATION_BATCH<N>.md before this script is first run.
"""
import csv
import hashlib
import importlib
import json
import os
import random
import sys
from collections import defaultdict
from datetime import date, datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, SYMBOLS
from fxlab.engine import BASE, STRESS, ZERO, accept_non_overlapping, simulate_fixed, Signal, USD_PER_PIP
from fxlab.metrics import trade_stats, equity_stats, bonferroni_t
from fxlab.strategies.common import Context, allowed

OUT = os.path.join(ROOT, "outputs")
BATCHES = {
    1: ["s001_tsmom", "s002_intraday_momentum", "s003_fix_reversal", "s004_month_end_hedging",
        "s005_asian_range_breakout", "s006_asian_reversion", "s007_aud_nzd_relative_value", "s008_xs_momentum",
        "s009_home_hours_segmentation", "s010_round_number_rejection"],
}
YEARS = (2023, 2024)
N_RANDOM = 40
RANDOM_SEED = 20261120


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def year_of(data, t):
    return data[t.symbol].ts[t.entry_i].year


def split_stats(ctx, trades, cost):
    d = ctx.data
    res = {"ALL": trade_stats(trades)}
    res["ALL"].update(equity_stats(d, trades, cost, date(2023, 1, 2), date(2024, 12, 31)))
    for y in YEARS:
        ty = [t for t in trades if year_of(d, t) == y]
        res[str(y)] = trade_stats(ty)
        res[str(y)].update(equity_stats(d, ty, cost, date(y, 1, 2), date(y, 12, 31)))
    for s in SYMBOLS:
        for y in YEARS:
            res[f"{s}_{y}"] = trade_stats([t for t in trades if t.symbol == s and year_of(d, t) == y])
    for q in range(4):
        tq = [t for t in trades if year_of(d, t) == 2024 and (d[t.symbol].ts[t.entry_i].month - 1) // 3 == q]
        res[f"2024Q{q+1}"] = trade_stats(tq)
    reasons = defaultdict(int)
    for t in trades:
        reasons[t.reason] += 1
    res["exit_reasons"] = dict(reasons)
    return res


def random_baseline(ctx, sigs, rng):
    """Same symbols/years/stop/target/hold profile; random allowed bar and random side. Overlaps allowed."""
    pools = {}
    for s in SYMBOLS:
        b = ctx.data[s]
        for y in YEARS:
            pools[(s, y)] = [i for i in range(b.n) if b.ts[i].year == y and allowed(ctx, s, i)]
    totals = []
    for _ in range(N_RANDOM):
        rs = []
        for g in sigs:
            y = ctx.data[g.symbol].ts[g.i].year
            i = rng.choice(pools[(g.symbol, y)])
            rs.append(Signal(g.symbol, i, rng.choice(("BUY", "SELL")), g.stop_pips, g.target_pips, g.max_hold))
        tr = simulate_fixed(ctx.data, rs, BASE, "RND")
        totals.append(sum(t.pnl_usd for t in tr))
    return sorted(totals)


def write_signals(ctx, sid, sigs):
    path = os.path.join(OUT, "signals", f"{sid}.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy_id", "symbol", "signal_bar_open", "side", "stop_pips", "target_pips", "max_hold_bars"])
        for g in sigs:
            w.writerow([sid, g.symbol, ctx.data[g.symbol].ts_str[g.i], g.side, g.stop_pips, g.target_pips, g.max_hold])
    return path


def write_trades(ctx, sid, cost, trades):
    os.makedirs(os.path.join(OUT, "trades"), exist_ok=True)
    path = os.path.join(OUT, "trades", f"{sid}_{cost.name}.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy_id", "symbol", "signal_bar_open", "entry_bar_open", "exit_bar_open", "side", "entry_px",
                    "exit_px", "stop_pips", "target_pips", "max_hold", "exit_reason", "pnl_pips", "pnl_usd_0.01lot"])
        for t in trades:
            b = ctx.data[t.symbol]
            w.writerow([sid, t.symbol, b.ts_str[t.sig_i], b.ts_str[t.entry_i], b.ts_str[t.exit_i], t.side,
                        f"{t.entry:.5f}", f"{t.exit:.5f}", t.stop_pips, t.target_pips, t.max_hold, t.reason,
                        f"{t.pnl_pips:.2f}", f"{t.pnl_usd:.4f}"])
    return path


def decide(r, variants_all_usd, rnd_pct):
    """Pre-registered decision rules (see PREREGISTRATION_BATCH1.md)."""
    b, s = r["BASE"], r["STRESS"]
    y23, y24 = b["2023"], b["2024"]
    if y23["n"] < 30 or y23["net_usd"] <= 0:
        return "REJECT_DEV", "2023 BASE net <= 0 or n < 30"
    if y24["n"] < 30 or y24["net_usd"] <= 0 or (y24["pf"] or 0) <= 1.05:
        return "REJECT_VAL", "2024 chronological validation failed (net<=0, PF<=1.05 or n<30)"
    if s["ALL"]["net_usd"] <= 0:
        return "REJECT_ROBUST", "STRESS-cost 2023-24 net <= 0"
    if not any(v > 0 for v in variants_all_usd):
        return "REJECT_ROBUST", "no pre-registered neighbour variant positive"
    if rnd_pct < 90 or (b["ALL"]["t_stat"] or 0) < 2.0:
        return "WATCHLIST", f"passes dev/val/stress but random-entry percentile {rnd_pct:.0f} or t {(b['ALL']['t_stat'] or 0):.2f} weak"
    return "CANDIDATE", "passes all pre-registered gates (still in-sample for 2023; 2024 = validation, not holdout)"


def main(batch_no):
    t0 = datetime.utcnow()
    ctx = Context()
    rng = random.Random(RANDOM_SEED + batch_no)
    results, ledger_rows, hashes = {}, [], {"data": {}, "source": {}, "outputs": {}}
    for s in SYMBOLS:
        hashes["data"][s] = sha(os.path.join(ROOT, "DATA", f"{s}_M15_BID_DEV_ONLY.csv"))
    for f in ("data.py", "engine.py", "metrics.py", "indicators.py", "tz.py", "strategies/common.py"):
        hashes["source"][f"src/fxlab/{f}"] = sha(os.path.join(ROOT, "src", "fxlab", f))
    hashes["source"]["src/run_batch.py"] = sha(os.path.abspath(__file__))
    for modname in BATCHES[batch_no]:
        mod = importlib.import_module(f"fxlab.strategies.{modname}")
        spec = mod.SPEC
        sid = spec["id"]
        src_path = f"src/fxlab/strategies/{modname}.py"
        hashes["source"][src_path] = sha(os.path.join(ROOT, src_path))
        if spec.get("status") == "BLOCKED_DATA":
            results[sid] = {"spec": spec, "status": "BLOCKED_DATA"}
            ledger_rows.append([sid, "PRIMARY", "", "N/A", 0, "", "", "", "", "", "", "BLOCKED_DATA", spec["blocker"]])
            print(f"{sid}: BLOCKED")
            continue
        r = {"spec": spec, "params": mod.PARAMS, "code_path": src_path}
        raw = mod.generate(ctx, mod.PARAMS)
        sigs, base_tr = accept_non_overlapping(ctx.data, raw, BASE, sid)
        r["raw_signal_count"], r["accepted_signal_count"] = len(raw), len(sigs)
        sig_path = write_signals(ctx, sid, sigs)
        hashes["outputs"][os.path.relpath(sig_path, ROOT).replace("\\", "/")] = sha(sig_path)
        for cost, trades in ((BASE, base_tr), (STRESS, simulate_fixed(ctx.data, sigs, STRESS, sid)),
                             (ZERO, simulate_fixed(ctx.data, sigs, ZERO, sid))):
            r[cost.name] = split_stats(ctx, trades, cost)
            tp = write_trades(ctx, sid, cost, trades)
            hashes["outputs"][os.path.relpath(tp, ROOT).replace("\\", "/")] = sha(tp)
            a = r[cost.name]
            ledger_rows.append([sid, "PRIMARY", json.dumps(mod.PARAMS, default=str), cost.name, a["ALL"]["n"],
                                f"{a['2023']['net_usd']:.2f}", f"{a['2024']['net_usd']:.2f}",
                                f"{a['ALL']['net_usd']:.2f}", f"{a['ALL']['pf'] or 0:.3f}",
                                f"{a['ALL']['t_stat'] or 0:.2f}", f"{a['ALL']['max_dd_usd']:.2f}", "", ""])
        # Variants: BASE and STRESS, accepted under BASE (same procedure as primary)
        var_all = []
        r["variants"] = []
        for vi, vp in enumerate(mod.VARIANTS, 1):
            vraw = mod.generate(ctx, vp)
            vs, vtr = accept_non_overlapping(ctx.data, vraw, BASE, f"{sid}v{vi}")
            vb = split_stats(ctx, vtr, BASE)
            vst = split_stats(ctx, simulate_fixed(ctx.data, vs, STRESS, sid), STRESS)
            var_all.append(vb["ALL"]["net_usd"])
            r["variants"].append({"params": vp, "BASE": vb, "STRESS": vst})
            for name, a in (("BASE", vb), ("STRESS", vst)):
                ledger_rows.append([sid, f"VARIANT_{vi}", json.dumps(vp, default=str), name, a["ALL"]["n"],
                                    f"{a['2023']['net_usd']:.2f}", f"{a['2024']['net_usd']:.2f}",
                                    f"{a['ALL']['net_usd']:.2f}", f"{a['ALL']['pf'] or 0:.3f}",
                                    f"{a['ALL']['t_stat'] or 0:.2f}", f"{a['ALL']['max_dd_usd']:.2f}",
                                    "SENSITIVITY_ONLY", "pre-registered neighbour; never used for selection"])
        rnd = random_baseline(ctx, sigs, rng)
        actual = r["BASE"]["ALL"]["net_usd"]
        pct = 100.0 * sum(1 for x in rnd if x < actual) / len(rnd)
        r["random_baseline"] = {"n_sets": len(rnd), "mean": sum(rnd) / len(rnd), "p10": rnd[len(rnd) // 10],
                                "p50": rnd[len(rnd) // 2], "p90": rnd[int(len(rnd) * 0.9)], "actual_percentile": pct}
        dec, why = decide(r, var_all, pct)
        r["decision"], r["decision_reason"] = dec, why
        # stamp decision into the primary ledger rows
        for row in ledger_rows:
            if row[0] == sid and row[1] == "PRIMARY":
                row[11], row[12] = dec, why
        results[sid] = r
        b = r["BASE"]
        print(f"{sid}: n={b['ALL']['n']} 2023=${b['2023']['net_usd']:.2f} 2024=${b['2024']['net_usd']:.2f} "
              f"STRESS=${r['STRESS']['ALL']['net_usd']:.2f} ZERO=${r['ZERO_DIAGNOSTIC']['ALL']['net_usd']:.2f} "
              f"t={b['ALL']['t_stat']} rnd%={pct:.0f} -> {dec}")
    # Passive benchmarks: 0.01 lot buy-and-hold / short-and-hold per calendar year at BASE cost
    bench = {}
    for s in SYMBOLS:
        b = ctx.data[s]
        for y in YEARS:
            ids = [i for i in range(b.n) if b.ts[i].year == y]
            i0, i1 = ids[0], ids[-1]
            sp0, sp1 = BASE.spread(b, i0), BASE.spread(b, i1)
            long_p = (b.c[i1] - (b.o[i0] + sp0)) / 0.0001
            short_p = (b.o[i0] - (b.c[i1] + sp1)) / 0.0001
            bench[f"{s}_{y}"] = {"buy_hold_usd": long_p * USD_PER_PIP, "short_hold_usd": short_p * USD_PER_PIP}
    os.makedirs(os.path.join(OUT, "batches"), exist_ok=True)
    rp = os.path.join(OUT, "batches", f"batch{batch_no}_results.json")
    with open(rp, "w") as f:
        json.dump({"batch": batch_no, "started_utc": t0.isoformat(), "finished_utc": datetime.utcnow().isoformat(),
                   "costs": [BASE.describe(), STRESS.describe(), ZERO.describe()], "benchmarks": bench,
                   "results": results}, f, indent=1, default=str)
    hashes["outputs"][os.path.relpath(rp, ROOT).replace("\\", "/")] = sha(rp)
    lp = os.path.join(OUT, "TRIAL_LEDGER.csv")
    new = not os.path.exists(lp)
    with open(lp, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["strategy_id", "config", "params_json", "cost_model", "trades_2023_24", "net_usd_2023",
                        "net_usd_2024", "net_usd_total", "profit_factor", "t_stat_trades", "max_dd_usd_daily_mtm",
                        "decision", "reason", "batch", "run_utc"])
        for row in ledger_rows:
            w.writerow(row + [batch_no, t0.isoformat(timespec="seconds")])
    with open(os.path.join(OUT, "batches", f"batch{batch_no}_hashes.json"), "w") as f:
        json.dump(hashes, f, indent=1)
    n_trials = sum(1 for row in ledger_rows if row[3] == "BASE")
    print(f"configs evaluated this batch (BASE rows): {n_trials}; Bonferroni |t| threshold for that count: "
          f"{bonferroni_t(n_trials):.2f}")


if __name__ == "__main__":
    main(int(sys.argv[1]))
