"""Batch 5 / S019: equally weighted currency carry against the USD (Burnside-Eichenbaum-Kleshchelski-Rebelo style),
four currencies, monthly, non-overlapping. Frozen in outputs/CARRY_FROZEN_REGISTER.md before `run` was executed.
  python src/carry_study_v10.py power  -> outputs/v10/carry_power.json  (no signed/carry returns used)
  python src/carry_study_v10.py run    -> diagnostics, benchmarks, stress, feasibility, decision

Return components per currency x in {AUD, EUR, GBP, NZD}, position s = sign(i_x - i_USD) (0 if equal), weight 1/4:
  A  spot return            s * (P_{t+1} / P_t - 1)                         (H.10 noon NY fixings; dev: M15 bid closes)
  B  gross rate differential |i_x - i_USD| * days / 365 / 100                (signal-time policy rates; PROXY)
  C  tradable forward carry  NOT OBSERVED (no free official forward points); B is used as a covered-parity PROXY
  D  broker swap             NOT OBSERVED (FundedNext publishes no swap table/history); scenarios S0-S3 below
  E  executable              A + D_scenario - transaction costs
Swap scenarios (per leg, per holding month):
  S0 proxy: broker pays/charges exactly the policy differential (= B)       -- optimistic, a proxy only
  S1 markup: B minus 1.0%/yr broker markup
  S2 no-credit: positive carry never credited; 0.5%/yr charge
  S3 project-conservative: 0.5 pip charge per calendar night (triple-Wednesday convention => 7 charges/week)
Costs: BASE round trip per active leg per month (spread + entry slip + commission), no netting (conservative).
"""
import csv
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all
from fxlab.engine import BASE

OUT = os.path.join(ROOT, "outputs")
V10 = os.path.join(OUT, "v10")
CCY = {"AUD": "AUDUSD", "EUR": "EURUSD", "GBP": "GBPUSD", "NZD": "NZDUSD"}
LAG_BD = 3
PRE_FIRST_OBS, PRE_LAST_EXIT = date(1999, 12, 1), date(2022, 9, 30)
ERAS = (("2000-2007 pre-crisis", date(2000, 1, 1), date(2007, 12, 31)), ("2008-2014 crisis and unwind", date(2008, 1, 1), date(2014, 12, 31)),
        ("2015-2022Q3", date(2015, 1, 1), date(2022, 9, 30)))
CRASHES = (("GFC carry crash 2008-08..2009-02", date(2008, 8, 1), date(2009, 2, 28)), ("Covid 2020-02..2020-03", date(2020, 2, 1), date(2020, 3, 31)),
           ("Aug 2011 risk-off", date(2011, 8, 1), date(2011, 9, 30)))
BLOCK, REPS, SEED = 12, 10000, 20261120
MIN_MONTHS = 240
MARKUP, NOCREDIT_CHARGE, S3_PIPS_NIGHT = 1.0, 0.5, 0.5
N_HYPOTHESES_PROJECT = 19  # S001-S019


def load_rates():
    r = {}
    for row in csv.DictReader(open(os.path.join(OUT, "v9", "POLICY_RATES_DAILY.csv"))):
        r[date.fromisoformat(row["date_in_force"])] = {c: (float(row[c]) if row[c] else None) for c in ("USD", "EUR", "GBP", "AUD", "NZD")}
    return r


def bd_back(d, n):
    while n > 0:
        d -= timedelta(days=1)
        if d.weekday() < 5:
            n -= 1
    return d


def signal_rates(rates, t):
    return rates[bd_back(t, LAG_BD)]


def h10_monthly():
    fx = defaultdict(dict)
    for row in csv.DictReader(open(os.path.join(OUT, "v9", "FX_H10_DAILY.csv"))):
        d = date.fromisoformat(row["date"])
        for x, p in CCY.items():
            if row[p]:
                fx[x][d] = float(row[p])
    days = sorted(set.intersection(*[set(v) for v in fx.values()]))
    me = {}
    for d in days:
        me[(d.year, d.month)] = d          # last common fixing in each month
    obs = sorted(me.values())
    return fx, [d for d in obs if d >= PRE_FIRST_OBS], days


def m15_monthly():
    data = load_all()
    fx = {x: {} for x in CCY}
    for x, p in CCY.items():
        b = data[p]
        last = {}
        for k in range(b.n):
            last[(b.ts[k].year, b.ts[k].month)] = (b.ts[k].date(), b.c[k])
        for (y, m), (d, c) in last.items():
            fx[x][d] = c
    common = sorted(set.intersection(*[set(v) for v in fx.values()]))
    obs = [d for d in common if d >= date(2022, 12, 1)]
    return fx, obs, data


def cost_ret(x, price):
    pips = BASE.spread_pips[CCY[x]] + BASE.entry_slip_pips + BASE.commission_usd_rt / 0.10
    return pips * 0.0001 / price


def build(rates, fx, obs):
    """Monthly records: carry legs, benchmarks and all return components."""
    rows = []
    for t0, t1 in zip(obs, obs[1:]):
        sr = signal_rates(rates, t0)
        days = (t1 - t0).days
        rec = {"t0": t0, "t1": t1, "days": days, "legs": {}}
        for x in CCY:
            p0, p1 = fx[x][t0], fx[x][t1]
            d = sr[x] - sr["USD"]
            s = 0 if abs(d) < 1e-9 else (1 if d > 0 else -1)
            spot = p1 / p0 - 1
            fin_long = d * days / 365 / 100                      # financing of a LONG foreign position (can be negative)
            rec["legs"][x] = {"s": s, "d": d, "spot": spot, "fin_long": fin_long, "p0": p0}
        rows.append(rec)
    return rows


def series(rows):
    """Return dict of monthly series."""
    out = defaultdict(list)
    for r in rows:
        L = r["legs"]; n = len(L)
        A = sum(v["s"] * v["spot"] for v in L.values()) / n
        B = sum(abs(v["fin_long"]) * (v["s"] != 0) for v in L.values()) / n
        cost = sum(cost_ret(x, v["p0"]) * (v["s"] != 0) for x, v in L.items()) / n
        act = sum(1 for v in L.values() if v["s"] != 0)
        d1 = MARKUP * r["days"] / 365 / 100
        s1 = sum((abs(v["fin_long"]) - d1) * (v["s"] != 0) for v in L.values()) / n
        s2 = sum((-NOCREDIT_CHARGE * r["days"] / 365 / 100) * (v["s"] != 0) for v in L.values()) / n
        s3 = sum((-S3_PIPS_NIGHT * r["days"] * 0.0001 / v["p0"]) * (v["s"] != 0) for v in L.values()) / n
        ew_tr = sum(v["spot"] + v["fin_long"] for v in L.values()) / n          # passive long all four (short USD), total return
        ew_spot = sum(v["spot"] for v in L.values()) / n
        net = sum(v["s"] for v in L.values()) / n                               # net foreign exposure of the carry book
        out["t0"].append(r["t0"]); out["A_spot"].append(A); out["B_gross_diff"].append(B); out["TR_theoretical"].append(A + B)
        out["E_S0_proxy"].append(A + B - cost); out["E_S1_markup"].append(A + s1 - cost); out["E_S2_nocredit"].append(A + s2 - cost)
        out["E_S3_conservative"].append(A + s3 - cost); out["cost"].append(cost); out["active_legs"].append(act)
        out["EW_long_foreign_TR"].append(ew_tr); out["EW_long_foreign_spot"].append(ew_spot)
        out["long_USD_TR"].append(-ew_tr)
        out["AUD_long_TR"].append(L["AUD"]["spot"] + L["AUD"]["fin_long"]); out["NZD_long_TR"].append(L["NZD"]["spot"] + L["NZD"]["fin_long"])
        out["AUD_long_spot"].append(L["AUD"]["spot"]); out["NZD_long_spot"].append(L["NZD"]["spot"])
        out["USD_matched_control"].append(net * ew_tr)
        out["carry_minus_control"].append(A + B - net * ew_tr)
        out["net_foreign_exposure"].append(net)
        out["zero_carry_spot_same_signs"].append(A)
    return out


def mean(v):
    return sum(v) / len(v)


def sd(v):
    m = mean(v); return (sum((x - m) ** 2 for x in v) / (len(v) - 1)) ** 0.5


def block_boot_p(v, block=BLOCK, reps=REPS, seed=SEED):
    """One-sided p for H0: mean <= 0, circular block bootstrap of the de-meaned series."""
    n = len(v); m = mean(v); c = [x - m for x in v]
    rng = random.Random(seed); hits = 0
    nb = math.ceil(n / block)
    for _ in range(reps):
        s = 0.0; k = 0
        for _b in range(nb):
            st = rng.randrange(n)
            for j in range(block):
                if k >= n:
                    break
                s += c[(st + j) % n]; k += 1
        if s / n >= m:
            hits += 1
    return (hits + 1) / (reps + 1)


def stats(v, t0s=None, boot=True):
    if len(v) < 3:
        return {"n": len(v)}
    eq, peak, mdd = 1.0, 1.0, 0.0
    for x in v:
        eq *= 1 + x; peak = max(peak, eq); mdd = max(mdd, 1 - eq / peak)
    m3 = sum((x - mean(v)) ** 3 for x in v) / len(v)
    s = sd(v)
    out = {"n": len(v), "mean_pct_month": 100 * mean(v), "ann_mean_pct": 1200 * mean(v), "ann_sd_pct": 100 * s * math.sqrt(12),
           "sharpe_ann": (mean(v) / s * math.sqrt(12)) if s > 0 else None, "worst_month_pct": 100 * min(v), "max_drawdown_pct": 100 * mdd,
           "skew": m3 / s ** 3 if s > 0 else None, "naive_t": mean(v) / (s / math.sqrt(len(v))) if s > 0 else None}
    if boot:
        out["block_boot_p_one_sided"] = block_boot_p(v)
    return out


def ols_alpha(y, X):
    """OLS y = a + X b (X list of regressors); returns a and b via normal equations (small k)."""
    n = len(y); k = len(X) + 1
    Z = [[1.0] + [X[j][i] for j in range(len(X))] for i in range(n)]
    ZtZ = [[sum(Z[i][a] * Z[i][b] for i in range(n)) for b in range(k)] for a in range(k)]
    Zty = [sum(Z[i][a] * y[i] for i in range(n)) for a in range(k)]
    M = [row[:] + [Zty[r]] for r, row in enumerate(ZtZ)]
    for c in range(k):
        p = max(range(c, k), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        for r in range(k):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [M[r][j] - f * M[c][j] for j in range(k + 1)]
    beta = [M[i][k] / M[i][i] for i in range(k)]
    resid = [y[i] - sum(Z[i][j] * beta[j] for j in range(k)) for i in range(n)]
    return beta, resid


def alpha_test(y, X):
    beta, resid = ols_alpha(y, X)
    a = beta[0]
    # block bootstrap of alpha: alpha + resid series, H0 alpha <= 0
    p = block_boot_p([a + e for e in resid])
    return {"alpha_pct_month": 100 * a, "alpha_ann_pct": 1200 * a, "betas": beta[1:], "block_boot_p_one_sided": p}


def power():
    rates = load_rates(); fx, obs, _ = h10_monthly()
    # unconditional, sign-free volatility: each pair's monthly spot return sd, and an equal-weight mixed-sign book proxy
    rows = build(rates, fx, obs)
    pair_sd = {x: sd([r["legs"][x]["spot"] for r in rows]) for x in CCY}
    ew = [sum(r["legs"][x]["spot"] for x in CCY) / 4 for r in rows]
    n = len(rows)
    sd_proxy = sd(ew)   # sign-free proxy for the book's monthly volatility (all-long basket; mixed signs would be lower)
    se = sd_proxy / math.sqrt(n)
    res = {"months_pretest": n, "pair_monthly_spot_sd_pct": {x: 100 * v for x, v in pair_sd.items()},
           "book_monthly_sd_proxy_pct": 100 * sd_proxy, "se_mean_pct_month": 100 * se,
           "MDE_ann_pct_at_80pct_power_one_sided_0.025": 1200 * (1.96 + 0.84) * se,
           "power_if_true_ann_sharpe_0.5": None, "note": "power uses spot volatility only; no carry signs or returns"}
    z = 0.5 * math.sqrt(n / 12)
    phi = lambda u: 0.5 * (1 + math.erf(u / math.sqrt(2)))
    res["power_if_true_ann_sharpe_0.5"] = 1 - phi(1.96 - z)
    res["power_if_true_ann_sharpe_0.3"] = 1 - phi(1.96 - 0.3 * math.sqrt(n / 12))
    os.makedirs(V10, exist_ok=True)
    json.dump(res, open(os.path.join(V10, "carry_power.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


def stop_feasibility(rates, fx_daily_days, fx):
    """Share of carry legs whose DAILY closing path would have hit a stop within the holding month, for stops that fit
    the risk budget at 0.01 lot: single leg $12.50 (~113 pips) and basket share $25/4 (~55 pips). Daily closes understate
    intraday hits."""
    out = {}
    _, obs, days = h10_monthly()
    idx = {d: i for i, d in enumerate(days)}
    for label, stop_pips in (("single_leg_12.50", 113), ("basket_share_6.25", 55)):
        hit = tot = 0
        for t0, t1 in zip(obs, obs[1:]):
            sr = signal_rates(rates, t0)
            for x in CCY:
                d = sr[x] - sr["USD"]
                if abs(d) < 1e-9:
                    continue
                s = 1 if d > 0 else -1
                p0 = fx[x][t0]; tot += 1
                for k in range(idx[t0] + 1, idx[t1] + 1):
                    if s * (fx[x][days[k]] - p0) / 0.0001 <= -stop_pips:
                        hit += 1; break
        out[label] = {"stop_pips": stop_pips, "leg_months": tot, "stopped_share_daily_closes": hit / tot}
    return out


def run():
    rates = load_rates(); fx, obs, days = h10_monthly()
    rows = build(rates, fx, obs)
    rows = [r for r in rows if r["t1"] <= PRE_LAST_EXIT]
    S = series(rows)
    res = {"months": len(rows), "first_hold": rows[0]["t0"], "last_exit": rows[-1]["t1"]}
    keys = ["TR_theoretical", "A_spot", "B_gross_diff", "E_S0_proxy", "E_S1_markup", "E_S2_nocredit", "E_S3_conservative",
            "carry_minus_control", "USD_matched_control", "EW_long_foreign_TR", "EW_long_foreign_spot", "long_USD_TR",
            "AUD_long_TR", "NZD_long_TR", "AUD_long_spot", "NZD_long_spot", "zero_carry_spot_same_signs"]
    full = {k: stats(S[k]) for k in keys}
    res["full"] = full
    eras = {}
    for name, a, b in ERAS:
        sel = [i for i, t in enumerate(S["t0"]) if a <= t <= b]
        eras[name] = {k: stats([S[k][i] for i in sel], boot=(k in ("TR_theoretical", "carry_minus_control", "E_S1_markup"))) for k in keys}
    res["eras"] = eras
    cr = {}
    for name, a, b in CRASHES:
        sel = [i for i, t in enumerate(S["t0"]) if a <= t <= b]
        cr[name] = {k: 100 * (math.prod(1 + S[k][i] for i in sel) - 1) for k in ("TR_theoretical", "E_S1_markup", "EW_long_foreign_TR", "AUD_long_TR")}
    res["crash_episodes_cum_pct"] = cr
    res["alpha_vs_AUD_NZD_EW"] = alpha_test(S["TR_theoretical"], [S["AUD_long_TR"], S["NZD_long_TR"], S["EW_long_foreign_TR"]])
    res["alpha_vs_EW_only"] = alpha_test(S["TR_theoretical"], [S["EW_long_foreign_TR"]])
    # --- preregistered gates ---
    p1 = full["TR_theoretical"]["block_boot_p_one_sided"]; p2 = full["carry_minus_control"]["block_boot_p_one_sided"]
    ps = sorted([("C1", p1), ("C2", p2)], key=lambda z: z[1])
    holm = {ps[0][0]: ps[0][1] <= 0.025, ps[1][0]: ps[1][1] <= 0.05 and ps[0][1] <= 0.025}
    g = {"C1_theoretical_total_return_positive_Holm": bool(holm["C1"] and full["TR_theoretical"]["mean_pct_month"] > 0),
         "C2_beyond_USD_exposure_Holm": bool(holm["C2"] and full["carry_minus_control"]["mean_pct_month"] > 0),
         "C3_positive_in_ge_2_of_3_eras": sum(1 for e in eras.values() if e["TR_theoretical"]["mean_pct_month"] > 0) >= 2,
         "C4_min_240_independent_months": len(rows) >= MIN_MONTHS,
         "C5_executable_S1_after_costs_positive_p_le_0.05": bool(full["E_S1_markup"]["mean_pct_month"] > 0 and full["E_S1_markup"]["block_boot_p_one_sided"] <= 0.05),
         "F_historical_broker_swaps_reconstructable": False}
    res["gates"] = g
    res["project_wide_bonferroni_alpha"] = 0.05 / N_HYPOTHESES_PROJECT
    res["C1_passes_project_wide"] = p1 <= 0.05 / N_HYPOTHESES_PROJECT
    if not (g["C1_theoretical_total_return_positive_Holm"] and g["C3_positive_in_ge_2_of_3_eras"] and g["C4_min_240_independent_months"]):
        dec = "REJECTED"
    elif all(g.values()):
        dec = "PASS_IMPLEMENT_ONE_FROZEN_STRATEGY"
    else:
        dec = "RESEARCH_ONLY"
    res["decision"] = dec
    # --- dev 2023-24 confirmation (M15 bid month-end closes) ---
    fxm, obsm, data = m15_monthly()
    drows = build(rates, fxm, obsm)
    D = series(drows)
    res["dev_2023_24"] = {"months": len(drows), "first": drows[0]["t0"], "last_exit": drows[-1]["t1"],
                          **{k: stats(D[k], boot=False) for k in ("TR_theoretical", "A_spot", "B_gross_diff", "E_S1_markup", "E_S3_conservative",
                                                                    "EW_long_foreign_TR", "carry_minus_control")},
                          "positions": [{x: r["legs"][x]["s"] for x in CCY} | {"t0": r["t0"]} for r in drows]}
    res["stop_feasibility_pretest"] = stop_feasibility(rates, days, fx)
    # --- account scaling (theoretical; P1 4 legs x 0.01 lot ~ notional of 4 x 1,000 units) ---
    notional = sum(1000 * fxm[x][obsm[-1]] for x in CCY)
    res["account_scaling_P1_4x0.01"] = {"notional_usd": notional,
                                        "TR_ann_usd": notional * full["TR_theoretical"]["ann_mean_pct"] / 100,
                                        "E_S1_ann_usd": notional * full["E_S1_markup"]["ann_mean_pct"] / 100,
                                        "E_S3_ann_usd": notional * full["E_S3_conservative"]["ann_mean_pct"] / 100,
                                        "worst_month_TR_usd": notional * full["TR_theoretical"]["worst_month_pct"] / 100,
                                        "max_drawdown_TR_usd": notional * full["TR_theoretical"]["max_drawdown_pct"] / 100,
                                        "gfc_crash_TR_usd": notional * cr["GFC carry crash 2008-08..2009-02"]["TR_theoretical"] / 100,
                                        "swap_S3_minus_S0_usd_per_month": notional * (mean(S["E_S3_conservative"]) - mean(S["E_S0_proxy"])),
                                        "P0_note": "4-leg basket needs ~$3,600 notional > $1,000: not executable under P0 without selecting currencies (forbidden)"}
    # --- outputs ---
    os.makedirs(V10, exist_ok=True)
    with open(os.path.join(OUT, "CARRY_DIAGNOSTIC_RESULTS.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample", "series", "months", "mean_pct_per_month", "ann_mean_pct", "ann_sd_pct", "sharpe_ann", "naive_t",
                    "block_bootstrap_p_one_sided", "worst_month_pct", "max_drawdown_pct", "skew", "component"])
        comp = {"TR_theoretical": "A+B theoretical total return", "A_spot": "A spot only", "B_gross_diff": "B gross differential (proxy for C)",
                "E_S0_proxy": "E with S0 swap proxy", "E_S1_markup": "E with S1 markup", "E_S2_nocredit": "E with S2 no credit",
                "E_S3_conservative": "E with S3 0.5 pip/night", "carry_minus_control": "carry beyond USD exposure"}
        for k, v in full.items():
            if k in comp:
                w.writerow(["PRETEST_2000_2022", k, v["n"], f"{v['mean_pct_month']:.4f}", f"{v['ann_mean_pct']:.3f}", f"{v['ann_sd_pct']:.3f}",
                            f"{v['sharpe_ann']:.3f}", f"{v['naive_t']:.2f}", f"{v.get('block_boot_p_one_sided', ''):.4f}",
                            f"{v['worst_month_pct']:.2f}", f"{v['max_drawdown_pct']:.2f}", f"{v['skew']:.2f}", comp[k]])
        for e, ev in eras.items():
            for k in ("TR_theoretical", "carry_minus_control", "E_S1_markup", "E_S3_conservative"):
                v = ev[k]
                w.writerow([f"ERA {e}", k, v["n"], f"{v['mean_pct_month']:.4f}", f"{v['ann_mean_pct']:.3f}", f"{v['ann_sd_pct']:.3f}",
                            f"{v['sharpe_ann']:.3f}", f"{v['naive_t']:.2f}", f"{v['block_boot_p_one_sided']:.4f}" if "block_boot_p_one_sided" in v else "",
                            f"{v['worst_month_pct']:.2f}", f"{v['max_drawdown_pct']:.2f}", f"{v['skew']:.2f}", comp.get(k, k)])
        for k in ("TR_theoretical", "A_spot", "B_gross_diff", "E_S1_markup", "E_S3_conservative", "carry_minus_control"):
            v = res["dev_2023_24"][k]
            w.writerow(["DEV_M15_2023_24", k, v["n"], f"{v['mean_pct_month']:.4f}", f"{v['ann_mean_pct']:.3f}", f"{v['ann_sd_pct']:.3f}",
                        f"{v['sharpe_ann']:.3f}" if v["sharpe_ann"] is not None else "", f"{v['naive_t']:.2f}" if v["naive_t"] is not None else "", "",
                        f"{v['worst_month_pct']:.2f}", f"{v['max_drawdown_pct']:.2f}", f"{v['skew']:.2f}" if v["skew"] is not None else "", comp.get(k, k)])
    with open(os.path.join(OUT, "CARRY_BENCHMARK_COMPARISON.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["sample", "series", "ann_mean_pct", "ann_sd_pct", "sharpe_ann", "block_bootstrap_p_one_sided", "worst_month_pct", "max_drawdown_pct", "skew"])
        for scope, src in [("PRETEST_2000_2022", full)] + [(f"ERA {e}", ev) for e, ev in eras.items()]:
            for k in ("TR_theoretical", "A_spot", "zero_carry_spot_same_signs", "EW_long_foreign_TR", "EW_long_foreign_spot", "long_USD_TR",
                      "AUD_long_TR", "AUD_long_spot", "NZD_long_TR", "NZD_long_spot", "USD_matched_control", "carry_minus_control"):
                v = src[k]
                w.writerow([scope, k, f"{v['ann_mean_pct']:.3f}", f"{v['ann_sd_pct']:.3f}", f"{v['sharpe_ann']:.3f}",
                            f"{v['block_boot_p_one_sided']:.4f}" if "block_boot_p_one_sided" in v else "", f"{v['worst_month_pct']:.2f}",
                            f"{v['max_drawdown_pct']:.2f}", f"{v['skew']:.2f}"])
        a = res["alpha_vs_AUD_NZD_EW"]; b = res["alpha_vs_EW_only"]
        w.writerow(["PRETEST_2000_2022", "REGRESSION alpha of TR on AUD, NZD, EW passive", f"{a['alpha_ann_pct']:.3f}", "", "", f"{a['block_boot_p_one_sided']:.4f}", "", "", ""])
        w.writerow(["PRETEST_2000_2022", "REGRESSION alpha of TR on EW passive only", f"{b['alpha_ann_pct']:.3f}", "", "", f"{b['block_boot_p_one_sided']:.4f}", "", "", ""])
    with open(os.path.join(V10, "CARRY_MONTHLY_SERIES.csv"), "w", newline="") as f:
        w = csv.writer(f)
        cols = [k for k in S if k != "t0"]
        w.writerow(["t0"] + cols)
        for i, t in enumerate(S["t0"]):
            w.writerow([t] + [f"{S[k][i]:.6f}" for k in cols])
    json.dump(res, open(os.path.join(V10, "carry_results.json"), "w"), indent=1, default=str)
    short = {k: v for k, v in res.items() if k in ("months", "gates", "decision", "project_wide_bonferroni_alpha", "C1_passes_project_wide",
                                                    "alpha_vs_AUD_NZD_EW", "alpha_vs_EW_only", "crash_episodes_cum_pct", "stop_feasibility_pretest", "account_scaling_P1_4x0.01")}
    print(json.dumps(short, indent=1, default=str))
    for k in ("TR_theoretical", "A_spot", "B_gross_diff", "E_S1_markup", "E_S3_conservative", "carry_minus_control", "EW_long_foreign_TR", "AUD_long_TR", "NZD_long_TR"):
        v = full[k]; print(f"{k:28s} ann {v['ann_mean_pct']:7.2f}% sd {v['ann_sd_pct']:6.2f}% SR {v['sharpe_ann']:5.2f} p {v['block_boot_p_one_sided']:.4f} mdd {v['max_drawdown_pct']:.1f}%")
    for e, ev in eras.items():
        print(e, {k: round(ev[k]["ann_mean_pct"], 2) for k in ("TR_theoretical", "carry_minus_control", "E_S1_markup")})
    print("dev", {k: round(res["dev_2023_24"][k]["ann_mean_pct"], 2) for k in ("TR_theoretical", "A_spot", "B_gross_diff", "E_S1_markup", "E_S3_conservative")})


if __name__ == "__main__":
    {"power": power, "run": run}[sys.argv[1]]()
