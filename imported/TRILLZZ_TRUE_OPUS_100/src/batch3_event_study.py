"""Batch 3 causal event study: does cross-pair liquidity-stress (proxy) predict a 3-trading-day AUDUSD reversal?

Everything here is fixed by outputs/BATCH3_FROZEN_REGISTER.md (hashed before this script was first run).
Outputs: outputs/BATCH3_EVENT_STUDY.csv, outputs/BATCH3_CONTROL_COMPARISON.csv, outputs/BATCH3_COMPLETE_RESULTS.csv,
outputs/batch3/batch3_numbers.json
"""
import csv
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, PIP
from fxlab.engine import Signal, BASE, STRESS, ZERO
from fxlab import engine_v4 as E4, engine_v5 as E5
from fxlab import batch3_liquidity as L
from fxlab.strategies.common import Context

OUT = os.path.join(ROOT, "outputs")
THR = 2.0                 # frozen primary threshold
SENS_THR = (1.5, 2.5)     # descriptive sensitivity only (cannot change the decision)
HOLD_SLOTS = 288          # 3 trading days on the market clock
GAP = 3                   # declustering: ignore shocks within 3 trading days after an accepted one
K_CTRL = 5
SEED = 20261121
N_BOOT = 10000
HUGE = 100000             # pure-horizon measurement: stops/targets never hit
Q = timedelta(minutes=15)
REG_STOP_ATR, REG_STOP_CAP, REG_TGT_ATR = 1.5, 125, 3.0   # strategy rule, used ONLY if all diagnostic gates pass


def ols(X, y):
    k = len(X[0])
    A = [[sum(r[i] * r[j] for r in X) for j in range(k)] for i in range(k)]
    b = [sum(r[i] * v for r, v in zip(X, y)) for i in range(k)]
    for c in range(k):  # Gauss-Jordan with partial pivoting
        p = max(range(c, k), key=lambda r: abs(A[r][c]))
        A[c], A[p] = A[p], A[c]; b[c], b[p] = b[p], b[c]
        if abs(A[c][c]) < 1e-12:
            return None
        for r in range(k):
            if r != c:
                f = A[r][c] / A[c][c]
                A[r] = [x - f * y_ for x, y_ in zip(A[r], A[c])]; b[r] -= f * b[c]
    return [b[i] / A[i][i] for i in range(k)]


def main():
    ctx = Context(); data = ctx.data; p4 = E4.PreparedV4(data)
    A = data["AUDUSD"]
    rng = random.Random(SEED)
    # ---------- daily AUD and reference features (causal) ----------
    first, last = {}, {}
    for s, b in data.items():
        for k in range(b.n):
            d = b.ts[k].date()
            first.setdefault((s, d), k); last[(s, d)] = k
    days = sorted({d for (s, d) in first if s == "AUDUSD" and d.weekday() < 5})
    di = {d: n for n, d in enumerate(days)}
    ret = lambda s, d: (data[s].c[last[(s, d)]] - data[s].o[first[(s, d)]]) / PIP if (s, d) in first else None
    logret = lambda s, d: 1e4 * math.log(data[s].c[last[(s, d)]] / data[s].o[first[(s, d)]]) if (s, d) in first else None
    cs_z = L.cross_pair_mean_z(data, "cs"); rv_z = L.cross_pair_mean_z(data, "rv"); spr_z = L.cross_pair_mean_z(data, "spr")

    def features(d):
        n = di[d]
        if n < 60:
            return None
        atr = ctx.atrd["AUDUSD"][last[("AUDUSD", d)]]
        r = ret("AUDUSD", d)
        if not atr or r is None or r == 0:
            return None
        prev = [ret("AUDUSD", days[n - j]) for j in range(1, 6)]
        hist20 = [ret("AUDUSD", days[n - j]) for j in range(1, 21)]
        hist60 = [ret("AUDUSD", days[n - j]) for j in range(1, 61)]
        if None in prev or None in hist20 or None in hist60:
            return None
        sd = lambda v: (sum((x - sum(v) / len(v)) ** 2 for x in v) / (len(v) - 1)) ** 0.5
        return {"ret": r, "atr": atr, "f1": abs(r) / atr, "f2": sum(prev) * (1 if r > 0 else -1) / atr,
                "f3": sd(hist20) / sd(hist60), "fri": d.weekday() == 4}

    def signal_index(d):
        n = di[d]
        if n + 1 >= len(days):
            return None
        nd = days[n + 1]
        for mm in range(45, 165, 15):  # 00:45 ... 02:30 on the next trading day; first printed bar
            t = datetime(nd.year, nd.month, nd.day) + timedelta(minutes=mm)
            i = p4.idx["AUDUSD"].get(t)
            if i is not None:
                return i
        return None

    def outcome(d, side, feats):
        i = signal_index(d)
        if i is None:
            return None
        g = Signal("AUDUSD", i, side, HUGE, HUGE, HOLD_SLOTS)
        z = E4.simulate_one(p4, g, ZERO, "B3")
        if z is None or z.reason not in ("TIME", "TIME_LATE_MISSING_BAR"):
            return None
        b5 = E5.simulate_one(p4, g, BASE, "B3", E5.SWAP_MODELS["SWAP_BASE"])
        s5 = E5.simulate_one(p4, g, STRESS, "B3", E5.SWAP_MODELS["SWAP_STRESS"])
        x5 = E5.simulate_one(p4, g, STRESS, "B3", E5.SWAP_MODELS["SWAP_BOUND"])
        # adverse excursion (bid path, side-adjusted) for execution feasibility
        mae = 0.0
        for k in range(z.entry_i, z.exit_i + 1):
            mv = (A.l[k] - A.o[z.entry_i]) / PIP if side == "BUY" else (A.o[z.entry_i] - A.h[k]) / PIP
            mae = min(mae, mv)
        # USD-factor-neutral residual reversal (bps): AUD minus mean of reference pairs over the same window
        res = None
        refs_h = []
        for s in L.REFS:
            j = p4.idx[s].get(A.ts[i])
            if j is None:
                break
            zr = E4.simulate_one(p4, Signal(s, j, "BUY", HUGE, HUGE, HOLD_SLOTS), ZERO, "B3")
            if zr is None or zr.exit_fill_time != z.exit_fill_time:
                break
            refs_h.append(1e4 * math.log(zr.exit / zr.entry))
        if len(refs_h) == 3:
            aud_h = 1e4 * math.log(z.exit / z.entry) if side == "BUY" else 1e4 * math.log(z.entry / z.exit)
            aud_h_long = aud_h if side == "BUY" else -aud_h
            res_d = logret("AUDUSD", d) - sum(logret(s, d) for s in L.REFS) / 3
            res_h = aud_h_long - sum(refs_h) / 3
            res = -math.copysign(1, res_d) * res_h if res_d else None
        return {"gross": z.gross_pips, "base": b5.net_pips_all_in, "stress": s5.net_pips_all_in, "bound": x5.net_pips_all_in,
                "base_usd": b5.pnl_usd_all_in, "nights": b5.swap_nights, "weekend": b5.crosses_weekend,
                "entry": A.ts[z.entry_i], "exit": z.exit_fill_time, "late_exit": z.reason == "TIME_LATE_MISSING_BAR",
                "mae": mae, "residual_bps": res, "notional": 1000 * z.entry, "entry_px": z.entry}

    def side_of(f):
        return "SELL" if f["ret"] > 0 else "BUY"   # reversal of the shock-day AUD move (frozen)

    eval_days = [d for d in days if d.year >= 2023]
    shock_all = {d for d in eval_days if cs_z.get(d, -9) >= THR}

    def decluster(cands):
        acc = []
        for d in sorted(cands):
            if acc and di[d] - di[acc[-1]] <= GAP:
                continue
            acc.append(d)
        return acc

    def build(group, cands):
        rows = []
        for d in decluster(cands):
            f = features(d)
            if f is None:
                continue
            o = outcome(d, side_of(f), f)
            if o is None:
                continue
            rows.append({"group": group, "day": d, "year": d.year, "cs_z": cs_z.get(d), "rv_z": rv_z.get(d),
                         "spr_z": spr_z.get(d), "side": side_of(f), **f, **o})
        return rows

    groups = {}
    groups["SHOCK_CS"] = build("SHOCK_CS", shock_all)
    groups["BENCH_RV_SHOCK"] = build("BENCH_RV_SHOCK", {d for d in eval_days if rv_z.get(d, -9) >= THR and d not in shock_all})
    lm = set()
    for d in eval_days:
        f = features(d)
        if f and f["f1"] >= 1.5 and d not in shock_all:
            lm.add(d)
    groups["BENCH_LARGE_MOVE"] = build("BENCH_LARGE_MOVE", lm)
    groups["PLACEBO_LAG5"] = build("PLACEBO_LAG5", {days[di[e["day"]] + 5] for e in groups["SHOCK_CS"]
                                                     if di[e["day"]] + 5 < len(days) and cs_z.get(days[di[e["day"]] + 5], 9) < 1.0})
    groups["DESC_SPR_SHOCK"] = build("DESC_SPR_SHOCK", {d for d in eval_days if spr_z.get(d, -9) >= THR})
    for t in SENS_THR:
        groups[f"DESC_CS_THR_{t}"] = build(f"DESC_CS_THR_{t}", {d for d in eval_days if cs_z.get(d, -9) >= t})
    # ---------- matched controls ----------
    near_shock = set()
    for d in shock_all:
        for j in range(-GAP, GAP + 1):
            if 0 <= di[d] + j < len(days):
                near_shock.add(days[di[d] + j])
    pool = []
    for d in eval_days:
        if d in near_shock or cs_z.get(d, 9) >= 1.0:
            continue
        f = features(d)
        if f is None:
            continue
        o = outcome(d, side_of(f), f)
        if o is not None:
            pool.append({"day": d, "year": d.year, **f, **o})
    sds = {k: (sum((p[k] - sum(q[k] for q in pool) / len(pool)) ** 2 for p in pool) / (len(pool) - 1)) ** 0.5
           for k in ("f1", "f2", "f3")}
    ctrl_rows, diffs = [], []
    for e in groups["SHOCK_CS"]:
        cand = [p for p in pool if p["year"] == e["year"] and p["fri"] == e["fri"]]
        cand.sort(key=lambda p: sum(((p[k] - e[k]) / sds[k]) ** 2 for k in ("f1", "f2", "f3")))
        cs_ = cand[:K_CTRL]
        mg = sum(c["gross"] for c in cs_) / len(cs_)
        mb = sum(c["base"] for c in cs_) / len(cs_)
        mr = [c["residual_bps"] for c in cs_ if c["residual_bps"] is not None]
        diffs.append((e["day"], e["gross"] - mg))
        ctrl_rows.append([e["day"].isoformat(), e["year"], f"{e['cs_z']:.2f}", e["side"], f"{e['f1']:.2f}", f"{e['f2']:.2f}",
                          f"{e['f3']:.2f}", e["fri"], f"{e['gross']:.2f}", f"{mg:.2f}", f"{e['gross']-mg:.2f}",
                          f"{e['base']:.2f}", f"{mb:.2f}",
                          f"{e['residual_bps']:.2f}" if e["residual_bps"] is not None else "",
                          f"{sum(mr)/len(mr):.2f}" if mr else "",
                          ";".join(c["day"].isoformat() for c in cs_),
                          ";".join(f"{c['gross']:.1f}" for c in cs_),
                          ";".join(f"{c['f1']:.2f}/{c['f2']:.2f}/{c['f3']:.2f}" for c in cs_)])

    def month_boot(pairs):
        bym = defaultdict(list)
        for d, v in pairs:
            bym[(d.year, d.month)].append(v)
        months = list(bym)
        if not months:
            return None
        res = []
        for _ in range(N_BOOT):
            vals = []
            for _m in range(len(months)):
                vals += bym[rng.choice(months)]
            res.append(sum(vals) / len(vals))
        res.sort()
        return {"mean": sum(v for _, v in pairs) / len(pairs), "ci95": [res[int(.025 * N_BOOT)], res[int(.975 * N_BOOT)]],
                "p_one_le0": sum(1 for x in res if x <= 0) / N_BOOT, "months": len(months), "n": len(pairs)}

    inc = month_boot(diffs)
    # ---------- pooled regression with month-block bootstrap ----------
    reg = []
    for d in eval_days:
        if d not in cs_z or d not in rv_z:
            continue
        f = features(d)
        if f is None:
            continue
        o = outcome(d, side_of(f), f)
        if o is None:
            continue
        reg.append((d, [1.0, 1.0 if d in shock_all else 0.0, f["f1"], f["f2"], rv_z[d], 1.0 if f["fri"] else 0.0], o["gross"]))
    beta = ols([x for _, x, _ in reg], [y for _, _, y in reg])
    bym = defaultdict(list)
    for d, x, y in reg:
        bym[(d.year, d.month)].append((x, y))
    months = list(bym)
    bs = []
    for _ in range(2000):
        rows = []
        for _m in months:
            rows += bym[rng.choice(months)]
        bb = ols([x for x, _ in rows], [y for _, y in rows])
        if bb:
            bs.append(bb[1])
    bs.sort()
    reg_res = {"n_days": len(reg), "coef": dict(zip(["const", "shock", "abs_ret_atr", "prior5_aligned_atr", "rv_z", "friday"], beta)),
               "shock_ci95_monthblock": [bs[int(.025 * len(bs))], bs[int(.975 * len(bs))]],
               "shock_p_one_le0": sum(1 for x in bs if x <= 0) / len(bs),
               "note": "outcomes of consecutive days overlap (3-day horizon); inference uses month-block bootstrap"}

    # ---------- summaries ----------
    def summ(rows, key):
        v = [r[key] for r in rows if r.get(key) is not None]
        if not v:
            return None
        m = sum(v) / len(v)
        sd = (sum((x - m) ** 2 for x in v) / (len(v) - 1)) ** 0.5 if len(v) > 1 else 0.0
        return {"n": len(v), "mean": m, "t": (m / (sd / math.sqrt(len(v))) if sd > 0 else None),
                "pos": sum(1 for x in v if x > 0)}
    summary = {}
    for g, rows in groups.items():
        summary[g] = {}
        for yr in ("ALL", 2023, 2024):
            rr = rows if yr == "ALL" else [r for r in rows if r["year"] == yr]
            summary[g][str(yr)] = {k: summ(rr, k) for k in ("gross", "base", "stress", "bound", "residual_bps")}
    summary["MATCHED_CONTROL_POOL"] = {"ALL": {k: summ(pool, k) for k in ("gross", "base")}, "pool_days": len(pool)}
    sh = groups["SHOCK_CS"]
    n23 = sum(1 for r in sh if r["year"] == 2023); n24 = sum(1 for r in sh if r["year"] == 2024)
    g = lambda grp, yr: (summary[grp][str(yr)]["gross"] or {}).get("mean")
    mean_cost = (sum(r["gross"] - r["base"] for r in sh) / len(sh)) if sh else None
    gates = {
        "D1_min_sample (>=20 independent, >=8 each year)": {"value": f"{len(sh)} ({n23} / {n24})",
                                                             "pass": len(sh) >= 20 and n23 >= 8 and n24 >= 8},
        "D2_gross_reversal_positive_both_years": {"value": f"2023 {g('SHOCK_CS', 2023)}, 2024 {g('SHOCK_CS', 2024)}",
                                                  "pass": bool(g("SHOCK_CS", 2023) and g("SHOCK_CS", 2023) > 0 and
                                                               g("SHOCK_CS", 2024) and g("SHOCK_CS", 2024) > 0)},
        "D3_incremental_vs_matched_controls (month-block CI95 lower > 0)": {"value": inc, "pass": bool(inc and inc["ci95"][0] > 0)},
        "D4_beats_alternative_explanations": {
            "value": {"shock_mean": g("SHOCK_CS", "ALL"), "rv_bench_mean": g("BENCH_RV_SHOCK", "ALL"),
                      "large_move_mean": g("BENCH_LARGE_MOVE", "ALL"), "reg_shock_coef": reg_res["coef"]["shock"],
                      "reg_shock_ci95": reg_res["shock_ci95_monthblock"]},
            "pass": bool(g("SHOCK_CS", "ALL") is not None and g("BENCH_RV_SHOCK", "ALL") is not None and
                         g("BENCH_LARGE_MOVE", "ALL") is not None and
                         g("SHOCK_CS", "ALL") > g("BENCH_RV_SHOCK", "ALL") and
                         g("SHOCK_CS", "ALL") > g("BENCH_LARGE_MOVE", "ALL") and reg_res["shock_ci95_monthblock"][0] > 0)},
        "D5_economic (mean gross >= 2 x mean BASE all-in cost incl. swap)": {
            "value": {"mean_gross": g("SHOCK_CS", "ALL"), "mean_cost_pips": mean_cost},
            "pass": bool(mean_cost is not None and g("SHOCK_CS", "ALL") is not None and g("SHOCK_CS", "ALL") >= 2 * mean_cost)},
    }
    all_pass = all(v["pass"] for v in gates.values())
    decision = "DIAGNOSTIC_PASS_IMPLEMENT_S017" if all_pass else "REJECT"
    strategy = None
    if all_pass:  # frozen single configuration; executed only if every diagnostic gate passes
        st = []
        for e in sh:
            i = signal_index(e["day"])
            stop = min(REG_STOP_ATR * e["atr"], REG_STOP_CAP)
            sig = Signal("AUDUSD", i, e["side"], max(1, int(round(stop))), max(1, int(round(REG_TGT_ATR * e["atr"]))), HOLD_SLOTS)
            for nm, cost, sw in (("BASE", BASE, "SWAP_BASE"), ("STRESS", STRESS, "SWAP_STRESS"), ("BOUND", STRESS, "SWAP_BOUND")):
                t = E5.simulate_one(p4, sig, cost, "S017", E5.SWAP_MODELS[sw])
                st.append((nm, e["year"], t))
        strategy = {nm: {yr: sum(t.pnl_usd_all_in for n_, y_, t in st if n_ == nm and (yr == "ALL" or y_ == yr))
                         for yr in ("ALL", 2023, 2024)} for nm in ("BASE", "STRESS", "BOUND")}
    # ---------- write ----------
    hdr = ["group", "shock_day_broker", "year", "cs_stress_z", "rv_stress_z", "spr_stress_z", "aud_shock_day_ret_pips", "atr20_pips",
           "abs_ret_over_atr", "prior5_ret_aligned_over_atr", "rv20_over_rv60", "friday_shock", "side", "entry_broker",
           "exit_broker", "late_exit", "gross_pips_3d", "net_pips_BASE_incl_swap", "net_pips_STRESS_incl_swap",
           "net_pips_BOUND_swap2", "net_usd_BASE_0.01lot", "swap_nights", "crosses_weekend", "max_adverse_excursion_pips",
           "usd_neutral_residual_reversal_bps", "notional_usd_0.01lot"]
    with open(os.path.join(OUT, "BATCH3_EVENT_STUDY.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(hdr)
        for gname, rows in groups.items():
            for r in rows:
                w.writerow([gname, r["day"].isoformat(), r["year"], f"{r['cs_z']:.3f}" if r["cs_z"] is not None else "",
                            f"{r['rv_z']:.3f}" if r["rv_z"] is not None else "", f"{r['spr_z']:.3f}" if r["spr_z"] is not None else "",
                            f"{r['ret']:.1f}", f"{r['atr']:.1f}", f"{r['f1']:.2f}", f"{r['f2']:.2f}", f"{r['f3']:.2f}", r["fri"],
                            r["side"], r["entry"].strftime("%Y-%m-%d %H:%M"), r["exit"].strftime("%Y-%m-%d %H:%M"), r["late_exit"],
                            f"{r['gross']:.2f}", f"{r['base']:.2f}", f"{r['stress']:.2f}", f"{r['bound']:.2f}",
                            f"{r['base_usd']:.4f}", r["nights"], r["weekend"], f"{r['mae']:.1f}",
                            f"{r['residual_bps']:.2f}" if r["residual_bps"] is not None else "", f"{r['notional']:.2f}"])
    with open(os.path.join(OUT, "BATCH3_CONTROL_COMPARISON.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["shock_day", "year", "cs_stress_z", "side", "abs_ret_over_atr", "prior5_aligned_over_atr", "rv20_over_rv60",
                    "friday", "event_gross_pips", "matched_control_mean_gross_pips", "incremental_gross_pips",
                    "event_net_BASE_pips", "control_mean_net_BASE_pips", "event_usd_neutral_residual_bps",
                    "control_mean_residual_bps", "control_days", "control_gross_pips", "control_features_f1/f2/f3"])
        w.writerows(ctrl_rows)
    with open(os.path.join(OUT, "BATCH3_COMPLETE_RESULTS.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["section", "group_or_gate", "year", "metric", "n", "mean", "t_stat", "positive", "pass"])
        for gname, byyr in summary.items():
            if gname == "MATCHED_CONTROL_POOL":
                for k, v in byyr["ALL"].items():
                    if v:
                        w.writerow(["group", gname, "ALL", k + "_pips", v["n"], f"{v['mean']:.3f}", f"{(v['t'] or 0):.3f}", v["pos"], ""])
                continue
            for yr, mets in byyr.items():
                for k, v in mets.items():
                    if v:
                        w.writerow(["group", gname, yr, k + ("_bps" if k == "residual_bps" else "_pips"), v["n"],
                                    f"{v['mean']:.3f}", f"{(v['t'] or 0):.3f}", v["pos"], ""])
        if inc:
            w.writerow(["incremental", "SHOCK_minus_matched_controls", "ALL", "gross_pips", inc["n"], f"{inc['mean']:.3f}",
                        f"CI95 [{inc['ci95'][0]:.2f}, {inc['ci95'][1]:.2f}] p={inc['p_one_le0']:.3f} months={inc['months']}", "", ""])
        w.writerow(["regression", "shock_coefficient", "ALL", "gross_pips", reg_res["n_days"], f"{reg_res['coef']['shock']:.3f}",
                    f"CI95 [{reg_res['shock_ci95_monthblock'][0]:.2f}, {reg_res['shock_ci95_monthblock'][1]:.2f}] "
                    f"p={reg_res['shock_p_one_le0']:.3f}", "", ""])
        for gk, gv in gates.items():
            w.writerow(["gate", gk, "", json.dumps(gv["value"], default=str), "", "", "", "", gv["pass"]])
        w.writerow(["decision", decision, "", "", "", "", "", "", all_pass])
        if strategy:
            for nm, v in strategy.items():
                w.writerow(["strategy_S017", nm, "ALL/2023/2024", f"{v['ALL']:.2f}/{v[2023]:.2f}/{v[2024]:.2f}", "", "", "", "", ""])
    nums = {"generated_utc": datetime.utcnow().isoformat(timespec="seconds"), "summary": summary, "incremental": inc,
            "regression": reg_res, "gates": gates, "decision": decision, "strategy": strategy,
            "counts": {g_: len(r_) for g_, r_ in groups.items()}, "control_pool_days": len(pool),
            "shock_days_all_nondeclustered": sorted(d.isoformat() for d in shock_all),
            "first_eval_day_with_z": min(d for d in cs_z if d.year >= 2023).isoformat()}
    os.makedirs(os.path.join(OUT, "batch3"), exist_ok=True)
    json.dump(nums, open(os.path.join(OUT, "batch3", "batch3_numbers.json"), "w"), indent=1, default=str)
    print(json.dumps({k: nums[k] for k in ("counts", "incremental", "decision", "strategy", "first_eval_day_with_z")}, indent=1, default=str))
    print(json.dumps(gates, indent=1, default=str))
    for gname in groups:
        a = summary[gname]["ALL"]
        print(gname, {k: (round(v["mean"], 2), v["n"]) for k, v in a.items() if v},
              "| 2023", (summary[gname]["2023"]["gross"] or {}).get("mean"), "| 2024", (summary[gname]["2024"]["gross"] or {}).get("mean"))
    print("regression", reg_res)


if __name__ == "__main__":
    main()
