"""Batch 7: S004 power reassessment for ~84 month-ends (2018-2024), using the ACTUAL distribution of relative equity
returns (OECD monthly share-price indices via FRED; local currency; monthly AVERAGES, so used only to estimate signal
magnitudes, never as the trading signal) and observed fix-hour volatility and costs.

No equity signal is combined with any FX return; no directional S004 return is computed (the data gate Q3 fails).
The paper's panel slope beta = -0.0142 (Melvin-Prins 2013 draft) is taken as TRUE (optimistic: published effects tend
to shrink out of sample).
Writes outputs/b7/s004_power_reassessment.json and outputs/b7/RELATIVE_EQUITY_MONTHLY.csv (derived differences only).
"""
import csv
import glob
import json
import math
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all, PIP
import s004_equity_sources as EQ

B7 = os.path.join(ROOT, "outputs", "b7")
BETA = 0.0142
T_CRIT, Z_POW = 2.5, 0.84
AVG_FACTOR = math.sqrt(2 / 3)       # sd(change of monthly averages) ~ sqrt(2/3) * sd(point-to-point change) for a random walk
OECD = {"US": "SPASTT01USM661N", "EUR": "SPASTT01EZM661N", "GBP": "SPASTT01GBM661N", "AUD": "SPASTT01AUM661N", "NZD": "SPASTT01NZM661N"}
PAIR = {"EUR": "EURUSD", "GBP": "GBPUSD", "AUD": "AUDUSD", "NZD": "NZDUSD"}


def get_oecd():
    out = {}
    for k, sid in OECD.items():
        p = os.path.join(EQ.RAW, f"fred_{sid}", "sample.csv")
        if not os.path.exists(p):
            EQ.fetch("fred", sid, f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd=2017-12-01&coed={EQ.LAST}", k,
                     "OECD MEI share prices (monthly average, local currency, 2015=100) via FRED; used ONLY for magnitude estimates")
        rows = list(csv.reader(open(p)))[1:]
        out[k] = {r[0][:7]: float(r[1]) for r in rows if r[1] not in ("", ".") and r[0] <= "2024-12-31"}
    return out


def mean(v):
    return sum(v) / len(v)


def sd(v):
    m = mean(v); return math.sqrt(sum((x - m) ** 2 for x in v) / (len(v) - 1))


def corr(a, b):
    ma, mb = mean(a), mean(b)
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sum((x - ma) ** 2 for x in a) * sum((y - mb) ** 2 for y in b))


def fix_hour_rms_hist():
    """RMS of 15:00-16:00 London (broker 17:00-18:00) bid returns on ALL weekdays in cached HistData March files 2018-2022
    (v12 convention bars) vs the project's 2023-24 candles: a volatility-regime ratio (unconditional magnitudes only)."""
    res = {}
    d = load_all()
    for pair in PAIR.values():
        hist = []
        for p in glob.glob(os.path.join(ROOT, "outputs", "v12", "ticks_v12", "BIDASK_M15_SAMPLE", f"{pair}_20[12][0-9]03_BIDASK_M15_broker.csv")):
            if int(os.path.basename(p).split("_")[1]) > 202203:
                continue
            rows = {r["broker_time"][:16]: r for r in csv.DictReader(open(p))}
            for k, r in rows.items():
                if k.endswith("17:00"):
                    z = rows.get(k[:11] + "17:45")
                    if z:
                        hist.append((float(z["bid_c"]) - float(r["bid_o"])) / PIP)
        b = d[pair]; idx = {t: i for i, t in enumerate(b.ts)}; proj = []
        for i, t in enumerate(b.ts):
            if t.year in (2023, 2024) and t.hour == 17 and t.minute == 0:
                j = idx.get(t.replace(minute=45))
                if j is not None:
                    proj.append((b.c[j] - b.o[i]) / PIP)
        rh, rp = math.sqrt(mean([x * x for x in hist])), math.sqrt(mean([x * x for x in proj]))
        res[pair] = {"hist_2018_22_march_all_weekdays_rms": rh, "n_hist": len(hist), "proj_2023_24_all_weekdays_rms": rp, "n_proj": len(proj), "ratio": rh / rp}
    return res


def main():
    os.makedirs(B7, exist_ok=True)
    eq = get_oecd()
    months = sorted(set.intersection(*[set(v) for v in eq.values()]))
    rets = {k: {m2: math.log(v[m2] / v[m1]) for m1, m2 in zip(months, months[1:])} for k, v in eq.items()}
    ms = [m for m in months[1:] if "2018-01" <= m <= "2024-12"]
    dd = {c: [rets[c][m] - rets["US"][m] for m in ms] for c in PAIR}
    with open(os.path.join(B7, "RELATIVE_EQUITY_MONTHLY.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["month"] + [f"{c}_minus_US_logret_monthly_avg_basis" for c in PAIR])
        for i, m in enumerate(ms):
            w.writerow([m] + [f"{dd[c][i]:.5f}" for c in PAIR])
    gate6 = json.load(open(os.path.join(ROOT, "outputs", "s004", "s004_power_gate.json")))
    regime = fix_hour_rms_hist()
    # cross-pair correlation of fix-hour returns on 2023-24 month-ends (unsigned second moments, no equity information)
    d = load_all(); days = gate6["event_days"]; fr = {}
    for c, pair in PAIR.items():
        b = d[pair]; idx = {t: i for i, t in enumerate(b.ts)}; v = []
        for s in days:
            t0 = datetime.fromisoformat(s).replace(hour=17); i = idx[t0]; j = idx[t0.replace(minute=45)]
            v.append((b.c[j] - b.o[i]) / PIP)
        fr[c] = v
    cs = list(PAIR)
    rho_fx = mean([corr(fr[a], fr[b]) for i, a in enumerate(cs) for b in cs[i + 1:]])
    rho_sig = mean([corr(dd[a], dd[b]) for i, a in enumerate(cs) for b in cs[i + 1:]])
    m_eff = 4 / (1 + 3 * max(rho_fx, 0))
    res = {"months": len(ms), "first_month": ms[0], "last_month": ms[-1], "beta_assumed_true": BETA,
           "avg_to_point_factor": AVG_FACTOR, "crosspair_corr_fix_hour_returns_2023_24_month_ends": rho_fx,
           "crosspair_corr_relative_equity_signals": rho_sig, "effective_independent_pairs_per_month": m_eff,
           "volatility_regime_check": regime, "per_pair": {}}
    for c, pair in PAIR.items():
        g = gate6["per_pair"][pair]; P = g["avg_price_2023_24"]; cost = g["round_trip_cost_BASE_pips"]
        v = dd[c]; vp = [x / AVG_FACTOR for x in v]
        ar1 = corr(v[:-1], v[1:]); ar1_abs = corr([abs(x) for x in v[:-1]], [abs(x) for x in v[1:]])
        rms_fix = g["rms_fix_hour_return_pips"] * max(1.0, regime[pair]["ratio"])
        sig = rms_fix * PIP / P                                  # fix-hour return sd in log units (regime-adjusted, conservative)
        out = {"abs_rel_equity_mean": mean([abs(x) for x in vp]), "abs_rel_equity_median": sorted(abs(x) for x in vp)[len(vp) // 2],
               "abs_rel_equity_p90": sorted(abs(x) for x in vp)[int(.9 * len(vp))], "share_months_abs_ge_10pct": sum(abs(x) >= .10 for x in vp) / len(vp),
               "sd_rel_equity": sd(vp), "ar1_signal": ar1, "ar1_abs_signal": ar1_abs,
               "fix_hour_rms_pips_used": rms_fix, "round_trip_cost_BASE_pips": cost}
        gross = [BETA * abs(x) * P / PIP for x in vp]
        out["expected_gross_pips_per_trade_mean"] = mean(gross)
        out["expected_gross_pips_per_trade_median"] = sorted(gross)[len(gross) // 2]
        out["expected_net_pips_per_trade_mean_BASE"] = mean(gross) - cost
        out["share_months_expected_gross_exceeds_cost"] = sum(x > cost for x in gross) / len(gross)
        out["expected_net_pips_trade_only_when_gross_gt_cost"] = mean([x - cost for x in gross if x > cost]) if any(x > cost for x in gross) else None
        for n in (24, 60, 84):
            out[f"expected_t_single_pair_{n}m"] = BETA * sd(vp) * math.sqrt(n) / sig
            out[f"MDE_net_pips_{n}m"] = (T_CRIT + Z_POW) * rms_fix / math.sqrt(n)
        out["power_80pct_single_pair_84m"] = out["expected_t_single_pair_84m"] >= T_CRIT + Z_POW
        out["Q4b_preserved_threshold_84m_vs_10pct_ceiling"] = out["MDE_net_pips_84m"] + cost <= g["ceiling_10pct_equity_move_pips"]
        out["typical_effect_vs_MDE_84m"] = mean(gross) / out["MDE_net_pips_84m"]
        res["per_pair"][pair] = out
    tp = [res["per_pair"][p]["expected_t_single_pair_84m"] for p in PAIR.values()]
    res["expected_panel_t_84m_approx"] = mean(tp) * math.sqrt(m_eff)
    res["Q1_preserved_threshold_84_ge_60"] = len(ms) >= 60
    res["Q3_still_failing"] = True
    json.dump(res, open(os.path.join(B7, "s004_power_reassessment.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
