"""S019 fixed-lot (0.01 lot per active leg) dollar reconstruction, month by month, 2000-2022 (pre-test) and 2023-24 (dev).

Same signals as the frozen S019 (signs from policy rates 3 business days before each month-end observation), but P&L is
computed per physical position in USD - NOT by scaling the equal-dollar research returns. Broker swaps remain UNKNOWN;
S1 (theoretical financing - 1%/yr markup) and S3 (flat 0.5 pip/night charge) are labelled scenarios. Commission is
shown at $0.07 (frozen BASE) and $0.14 (official "$7 per side" reading). These are UNSTOPPED positions: the results are
not risk-compliant profits (the $12.50/$25 stop budgets would have stopped 56-70% of legs; see CARRY_RISK_AND_EXECUTION).
Writes outputs/v11/S019_FIXED_LOT_MONTHLY.csv, outputs/v11/s019_fixed_lot.json.
"""
import csv
import json
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from fxlab.carry_accounting import fixed_lot_leg_usd, FIXED_LOT
import carry_study_v10 as C10   # signal construction reused (frozen); P&L computed here

SPREAD = {"AUDUSD": 1.2, "EURUSD": 1.0, "GBPUSD": 1.4, "NZDUSD": 1.6}
SLIP = 0.1
P1_CAP = 5000.0


def run_sample(rates, fx, obs, last_exit, comm):
    rows = []
    for t0, t1 in zip(obs, obs[1:]):
        if t1 > last_exit:
            break
        sr = C10.signal_rates(rates, t0); nd = (t1 - t0).days
        tot = {"spot": 0.0, "fin": 0.0, "markup": 0.0, "cost": 0.0, "s3": 0.0, "notional": 0.0}
        legs = {}
        for x, p in C10.CCY.items():
            d = sr[x] - sr["USD"]; s = (d > 0) - (d < 0)
            leg = fixed_lot_leg_usd(s, fx[x][t0], fx[x][t1], d, nd, SPREAD[p], SLIP, comm)
            legs[x] = s
            for k in tot:
                tot[k] += leg[k]
        rows.append({"t0": t0, "t1": t1, "signs": legs, **tot, "TR": tot["spot"] + tot["fin"],
                     "S1": tot["spot"] + tot["fin"] - tot["markup"] - tot["cost"], "S3": tot["spot"] - tot["s3"] - tot["cost"]})
    return rows


def summarise(rows, years):
    worst = min(rows, key=lambda r: r["TR"])
    over = [r for r in rows if r["notional"] > P1_CAP + 1e-9]
    return {"months": len(rows), "years": years,
            "TR_usd_per_year": sum(r["TR"] for r in rows) / years, "S1_usd_per_year": sum(r["S1"] for r in rows) / years,
            "S3_usd_per_year": sum(r["S3"] for r in rows) / years, "spot_usd_per_year": sum(r["spot"] for r in rows) / years,
            "fin_usd_per_year": sum(r["fin"] for r in rows) / years, "cost_usd_per_year": sum(r["cost"] for r in rows) / years,
            "worst_TR_month": {"opened": worst["t0"].isoformat(), "closed": worst["t1"].isoformat(), "usd": worst["TR"]},
            "months_notional_above_P1_5000": len(over), "max_notional_usd": max(r["notional"] for r in rows),
            "max_notional_month": max(rows, key=lambda r: r["notional"])["t0"].isoformat(),
            "months_notional_above_P0_1000": sum(1 for r in rows if r["notional"] > 1000)}


def main():
    rates = C10.load_rates(); fx, obs, _ = C10.h10_monthly()
    out = {"portfolio": FIXED_LOT, "note": "UNSTOPPED fixed-lot positions; broker swaps UNKNOWN; not risk-compliant profits"}
    pre = {}
    for comm in (0.07, 0.14):
        rows = run_sample(rates, fx, obs, C10.PRE_LAST_EXIT, comm)
        yrs = ((rows[-1]["t1"] - rows[0]["t0"]).days) / 365.25
        pre[comm] = (rows, summarise(rows, yrs))
    out["pretest_2000_2022_comm_0.07"] = pre[0.07][1]
    out["pretest_2000_2022_comm_0.14"] = pre[0.14][1]
    fxm, obsm, _ = C10.m15_monthly()
    dv = run_sample(rates, fxm, obsm, date(2024, 12, 31), 0.07)
    out["dev_2023_24_comm_0.07"] = summarise(dv, ((dv[-1]["t1"] - dv[0]["t0"]).days) / 365.25)
    # cross-check vs the equal-dollar research series: they MUST differ (different portfolios)
    eq = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "v10", "CARRY_MONTHLY_SERIES.csv"))))
    out["equal_dollar_research_scaled_by_3463_usd_per_year (WRONG for an account, kept for comparison)"] = sum(float(r["TR_theoretical"]) for r in eq) * 3463.16 / pre[0.07][1]["years"]
    out["referee_reported"] = {"TR_usd_per_year": 75.04, "S1_usd_per_year": 24.58, "S3_usd_per_year": -66.08, "worst_TR_month_usd": -511.79,
                               "months_above_5000": 13, "max_notional": 5282.50}
    with open(os.path.join(ROOT, "outputs", "v11", "S019_FIXED_LOT_MONTHLY.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["opened", "closed", "AUD", "EUR", "GBP", "NZD", "active_notional_usd", "spot_usd", "theoretical_financing_usd",
                    "markup_1pct_usd", "costs_usd_comm0.07", "s3_charge_usd", "TR_usd", "S1_usd", "S3_usd", "above_P1_5000"])
        for r in pre[0.07][0]:
            w.writerow([r["t0"], r["t1"]] + [r["signs"][x] for x in ("AUD", "EUR", "GBP", "NZD")] +
                       [f"{r[k]:.2f}" for k in ("notional", "spot", "fin", "markup", "cost", "s3", "TR", "S1", "S3")] + [r["notional"] > P1_CAP])
    json.dump(out, open(os.path.join(ROOT, "outputs", "v11", "s019_fixed_lot.json"), "w"), indent=1, default=str)
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
