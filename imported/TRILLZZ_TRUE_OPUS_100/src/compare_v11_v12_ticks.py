"""Quantify what the v12 time-zone convention changes in the v11 tick-derived outputs (same 52 files).
Reads outputs/v11/* (preserved) and outputs/v12/ticks_v12/*; writes outputs/v12/V11_V12_TICK_COMPARISON.json.
"""
import csv
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = os.path.join(ROOT, "outputs", "v11"); B = os.path.join(ROOT, "outputs", "v12", "ticks_v12")


def rows(p):
    return list(csv.DictReader(open(p)))


def main():
    res = {}
    qa, qb = rows(os.path.join(A, "TICK_QC.csv")), rows(os.path.join(B, "TICK_QC.csv"))
    res["weekend_window_ticks"] = {"v11_NY_LOCAL": sum(int(r["weekend_ticks"]) for r in qa), "v12": sum(int(r["weekend_ticks"]) for r in qb)}
    res["intraweek_gaps_over_10min"] = {"v11": sum(int(r["intraweek_gaps_over_10min"]) for r in qa), "v12": sum(int(r["intraweek_gaps_over_10min"]) for r in qb)}
    res["embargo_ticks"] = {"v11": sum(int(r["embargo_ticks_2025plus"]) for r in qa), "v12": sum(int(r["embargo_ticks_2025plus"]) for r in qb)}
    ra, rb = rows(os.path.join(A, "M15_RECONCILIATION.csv")), rows(os.path.join(B, "M15_RECONCILIATION.csv"))
    k = "best_hour_shift (0 = broker UTC+2/+3 confirmed)"
    res["reconciliation"] = [{"pair": x["pair"], "month": x["month"], "v11_median_close_diff": x["close_absdiff_median_pips"],
                              "v12_median_close_diff": y["close_absdiff_median_pips"], "v11_matched": x["matched_bars"], "v12_matched": y["matched_bars"],
                              "v11_shift": x[k], "v12_shift": y[k]} for x, y in zip(ra, rb)
                             if (x["close_absdiff_median_pips"], x["matched_bars"]) != (y["close_absdiff_median_pips"], y["matched_bars"])]
    ca, cb = rows(os.path.join(ROOT, "outputs", "EXECUTION_COST_DISTRIBUTIONS.csv")), rows(os.path.join(B, "EXECUTION_COST_DISTRIBUTIONS.csv"))
    ia = {(r["pair"], r["sample_era"], r["session_utc"]): r for r in ca}
    diffs = []
    for r in cb:
        x = ia.get((r["pair"], r["sample_era"], r["session_utc"]))
        if x:
            for f in ("spread_median_pips", "spread_p90_pips", "spread_p99_pips"):
                d = float(r[f]) - float(x[f])
                if abs(d) >= 0.05:
                    diffs.append([r["pair"], r["sample_era"], r["session_utc"], f, x[f], r[f]])
    res["session_spread_changes_ge_0.05pips"] = diffs
    ha, hb = json.load(open(os.path.join(A, "OBSERVED_SPREAD_BY_HOUR.json"))), json.load(open(os.path.join(B, "OBSERVED_SPREAD_BY_HOUR.json")))
    res["hourly_2023_24_max_abs_change_pips"] = {"median": max(abs(hb[k2]["median"] - ha[k2]["median"]) for k2 in ha),
                                                "p90": max(abs(hb[k2]["p90"] - ha[k2]["p90"]) for k2 in ha)}
    def totals(path):
        t = {}
        for r in rows(path):
            if r["strategy_id"] != "S008":                 # S008 frozen file is INVALID; excluded as in v11
                t[r["cost_or_policy_variant"]] = round(t.get(r["cost_or_policy_variant"], 0) + float(r["realised_usd"]), 2)
        return t
    ta, tb = totals(os.path.join(A, "EXECUTION_REGRESSION.csv")), totals(os.path.join(B, "EXECUTION_REGRESSION.csv"))
    res["execution_regression_totals_excl_S008"] = {v: {"v11": ta[v], "v12": tb[v], "change": round(tb[v] - ta[v], 2)} for v in ta}
    json.dump(res, open(os.path.join(ROOT, "outputs", "v12", "V11_V12_TICK_COMPARISON.json"), "w"), indent=1)
    print(json.dumps(res, indent=1)[:6000])


if __name__ == "__main__":
    main()
