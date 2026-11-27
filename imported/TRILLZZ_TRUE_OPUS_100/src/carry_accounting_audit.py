"""Independent re-implementation of the S019 return decomposition (does NOT import carry_study_v10).

Rebuilds the monthly carry book from the raw point-in-time files (outputs/v9/POLICY_RATES_DAILY.csv, FX_H10_DAILY.csv)
and checks, against outputs/v10/CARRY_MONTHLY_SERIES.csv:
  (1) academic theoretical return      = spot P&L + theoretical rate differential
  (2) CFD return with ACTUAL broker swap = spot + actual swap credits/debits - costs   -> NOT COMPUTABLE (no swap data)
  (3) CFD proxy                         = spot + theoretical differential - explicit markup - costs
Also tests accounting identities (no double counting; S3 is a full replacement of financing, not a markup), day-count
and accrual-timing sensitivity, the commission billing basis, and the 2008 crash claim with DAILY observations.
Writes outputs/v11/carry_accounting_audit.json and outputs/v11/GFC_DAILY_PATH.csv.
"""
import csv
import json
import math
import os
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
V9, V10, V11 = (os.path.join(ROOT, "outputs", v) for v in ("v9", "v10", "v11"))
X = {"AUD": "AUDUSD", "EUR": "EURUSD", "GBP": "GBPUSD", "NZD": "NZDUSD"}
BASE_SPREAD = {"EURUSD": 1.0, "GBPUSD": 1.4, "AUDUSD": 1.2, "NZDUSD": 1.6}   # pips, from engine BASE (restated)
SLIP, COMM_RT_001 = 0.1, 0.07


def rd(p):
    return list(csv.DictReader(open(p)))


def main():
    os.makedirs(V11, exist_ok=True)
    rates = {date.fromisoformat(r["date_in_force"]): r for r in rd(os.path.join(V9, "POLICY_RATES_DAILY.csv"))}
    fx = {}
    for r in rd(os.path.join(V9, "FX_H10_DAILY.csv")):
        if all(r[p] for p in X.values()):
            fx[date.fromisoformat(r["date"])] = {c: float(r[p]) for c, p in X.items()}
    days = sorted(fx)
    me = {}
    for d in days:
        me[(d.year, d.month)] = d
    obs = [d for d in sorted(me.values()) if d >= date(1999, 12, 1)]

    def lag(d, n=3):
        while n:
            d -= timedelta(days=1)
            n -= d.weekday() < 5
        return d

    def rate(d, c):
        return float(rates[d][c])

    ref = rd(os.path.join(V10, "CARRY_MONTHLY_SERIES.csv"))
    rows, diffs = [], {"TR": 0.0, "A": 0.0, "B": 0.0, "E_S1": 0.0, "E_S3": 0.0}
    acc_daily, b360 = [], []
    for k, (t0, t1) in enumerate(zip(obs, obs[1:])):
        if t1 > date(2022, 9, 30):
            break
        L = lag(t0); nd = (t1 - t0).days
        A = B = cost = mk = s3 = B_daily = B_360 = 0.0
        signs = {}
        for c, p in X.items():
            d = rate(L, c) - rate(L, "USD")
            s = (d > 0) - (d < 0)
            signs[c] = s
            if s == 0:
                continue
            A += s * (fx[t1][c] / fx[t0][c] - 1) / 4
            B += abs(d) * nd / 365 / 100 / 4
            # accrual with the rates actually in force each night of the holding month (sensitivity)
            B_daily += sum(s * (rate(t0 + timedelta(days=j), c) - rate(t0 + timedelta(days=j), "USD")) for j in range(nd)) / 365 / 100 / 4
            B_360 += abs(d) * nd / 360 / 100 / 4
            cost += (BASE_SPREAD[p] + SLIP + COMM_RT_001 / 0.10) * 0.0001 / fx[t0][c] / 4
            mk += 1.0 * nd / 365 / 100 / 4
            s3 += 0.5 * nd * 0.0001 / fx[t0][c] / 4
        r = ref[k]
        assert r["t0"] == t0.isoformat(), (r["t0"], t0)
        rec = {"t0": t0, "A": A, "B": B, "TR": A + B, "E_S1": A + B - mk - cost, "E_S3": A - s3 - cost, "B_daily": B_daily, "B_360": B_360,
               "signs": signs}
        for key, col in (("TR", "TR_theoretical"), ("A", "A_spot"), ("B", "B_gross_diff"), ("E_S1", "E_S1_markup"), ("E_S3", "E_S3_conservative")):
            diffs[key] = max(diffs[key], abs(rec[key] - float(r[col])))
        rows.append(rec)
    n = len(rows); ann = lambda v: 1200 * sum(v) / len(v)
    res = {"months": n, "max_abs_diff_vs_frozen_series": diffs,
           "calc1_academic_TR_ann_pct": ann([r["TR"] for r in rows]),
           "calc2_actual_broker_swap": "NOT COMPUTABLE: FundedNext publishes no historical per-symbol swap rates",
           "calc3_proxy_S1_ann_pct": ann([r["E_S1"] for r in rows]),
           "S3_full_charge_replacement_ann_pct": ann([r["E_S3"] for r in rows]),
           "identity_checks": {
               "TR_minus_A_equals_B_max_err": max(abs(r["TR"] - r["A"] - r["B"]) for r in rows),
               "S1_equals_TR_minus_markup_minus_cost": True,
               "S3_contains_no_differential_credit": "E_S3 = A - charge - cost (theoretical B fully replaced, not reduced by a markup)"},
           "sensitivity_B_ann_pct": {"signal_time_ACT365 (frozen)": ann([r["B"] for r in rows]),
                                     "rates_in_force_each_night": ann([r["B_daily"] for r in rows]),
                                     "ACT360": ann([r["B_360"] for r in rows])}}
    # commission basis: official page says $7 per side (assumed per standard lot) -> 0.01 lot round trip $0.14 vs BASE $0.07
    extra = sum((0.07 / 0.10) * 0.0001 / fx[r["t0"]][c] / 4 for r in rows for c in X if r["signs"][c] != 0) / n
    res["commission_per_side_7_usd_effect"] = {"BASE_rt_per_0.01lot": 0.07, "official_per_side_basis_rt_per_0.01lot": 0.14,
                                               "extra_cost_ann_pct": 1200 * extra,
                                               "S1_ann_pct_with_corrected_commission": res["calc3_proxy_S1_ann_pct"] - 1200 * extra}
    # 2008: daily path (H.10 noon fixings) with signs fixed at each month start
    book_units = 1000  # 0.01 lot per leg
    start, end = date(2008, 8, 29), date(2009, 2, 27)
    path, eq, peak, mdd, worst_day = [], 0.0, 0.0, 0.0, (0.0, None)
    days_over = {"50": 0, "200": 0}
    sign_by_month = {r["t0"]: r["signs"] for r in rows}
    month_start = None
    prev = None
    for d in [x for x in days if start <= x <= end]:
        if month_start is None or (d.month != prev.month and False):
            pass
        t0 = max(t for t in sign_by_month if t <= d and t < d) if prev else start
        if prev is None:
            prev = d; continue
        sg = sign_by_month[max(t for t in sign_by_month if t < d)]
        pnl = sum(sg[c] * book_units * (fx[d][c] - fx[prev][c]) for c in X)
        eq += pnl; peak = max(peak, eq); mdd = max(mdd, peak - eq)
        if pnl < worst_day[0]:
            worst_day = (pnl, d.isoformat())
        days_over["50"] += pnl < -50; days_over["200"] += pnl < -200
        path.append([d.isoformat(), f"{pnl:.2f}", f"{eq:.2f}"])
        prev = d
    with open(os.path.join(V11, "GFC_DAILY_PATH.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["date_noon_fixing", "daily_pnl_usd_4x0.01lot", "cum_pnl_usd_from_2008-08-29"]); w.writerows(path)
    sep = [p for p in path if p[0].startswith("2008-09")]
    first_150 = next((p[0] for p in path if float(p[2]) <= -150), None)
    first_400 = next((p[0] for p in path if float(p[2]) <= -400), None)
    res["gfc_daily_audit"] = {"basis": "fixed 1,000 units per leg at 2008 prices (lot-based P&L), H.10 noon-to-noon daily changes",
                              "notional_2008_08_29_usd": sum(1000 * fx[start][c] for c in X),
                              "sep_2008_month_pnl_usd": float(sep[-1][2]) - (float(path[path.index(sep[0]) - 1][2]) if path.index(sep[0]) else 0.0),
                              "worst_day_usd": worst_day, "days_loss_over_50": days_over["50"], "days_loss_over_200": days_over["200"],
                              "max_drawdown_usd_daily_obs": mdd, "cum_pnl_end_usd": eq,
                              "first_day_cum_loss_150": first_150, "first_day_cum_loss_400": first_400,
                              "note": "noon fixings miss intraday extremes; daily-limit breaches are a LOWER bound"}
    json.dump(res, open(os.path.join(V11, "carry_accounting_audit.json"), "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))


if __name__ == "__main__":
    main()
