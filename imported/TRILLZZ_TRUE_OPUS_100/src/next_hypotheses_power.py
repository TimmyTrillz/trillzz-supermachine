"""Power/feasibility inputs for the next-hypothesis shortlist. Uses ONLY unconditional magnitudes (event counts, gap sizes,
volatilities, observed spreads). No signed post-event returns are computed, so no hypothesis outcome is peeked at.
Writes outputs/v11/next_hypotheses_power.json.
"""
import csv
import json
import math
import os
import sys
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all

OUT = os.path.join(ROOT, "outputs", "v11")
SYM = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")


def mde(sd, n, t=2.5):
    return (t + 0.84) * sd / math.sqrt(n)


def main():
    d = load_all(); res = {}
    # H1 weekend reopen gaps: Friday last bar close -> Monday first bar open (broker time), 2023-24
    gaps = {}
    for s in SYM:
        b = d[s]; g = []
        for k in range(1, b.n):
            if b.ts[k].year >= 2023 and (b.ts[k] - b.ts[k - 1]) > timedelta(hours=40):
                g.append((b.o[k] - b.c[k - 1]) / 0.0001)
        ab = sorted(abs(x) for x in g)
        # sd of a 4-hour post-open return (unconditional, all Mondays 00:00-04:00 broker): needed for MDE of a reversal test
        r4 = []
        for k in range(b.n - 16):
            if b.ts[k].year >= 2023 and b.ts[k].weekday() == 0 and b.ts[k].hour == 0 and b.ts[k].minute == 0:
                r4.append((b.c[k + 15] - b.o[k]) / 0.0001)
        sd4 = (sum(x * x for x in r4) / len(r4)) ** 0.5 if r4 else None
        gaps[s] = {"weekends": len(g), "abs_gap_median_pips": ab[len(ab) // 2], "abs_gap_p90_pips": ab[int(.9 * len(ab))],
                   "share_gaps_ge_10pips": sum(1 for x in ab if x >= 10) / len(ab), "monday_first_4h_return_sd_pips": sd4,
                   "MDE_pips_all_weekends_t2.5": mde(sd4, len(g)) if sd4 else None}
    res["H1_weekend_reopen"] = gaps
    # H2 non-US central-bank announcements at verified times (RBA 2.30 pm Sydney verified; ECB 14:15 CET from summary)
    res["H2_announcements_2023_24_counts"] = {"RBA decisions (incl. holds), verified list": 19, "ECB decisions 2023-24 (dates not verified; holds missing)": "~16",
                                             "BoE decisions (times not verified)": "~16"}
    sd1h = {}
    for s in ("AUDUSD", "EURUSD"):
        b = d[s]; r = [(b.c[k + 3] - b.o[k]) / 0.0001 for k in range(0, b.n - 4, 4) if b.ts[k].year >= 2023]
        sd1h[s] = (sum(x * x for x in r) / len(r)) ** 0.5
    res["H2_unconditional_1h_sd_pips"] = sd1h
    res["H2_MDE_pips_RBA_19_events_using_3x_event_vol"] = mde(3 * sd1h["AUDUSD"], 19)
    # H3 volatility-managed exposure: monthly obs available (H.10 2000-2022 = 273; dev 24)
    res["H3_volatility_managed_months_pretest"] = 273
    res["H3_note"] = "MDE for Sharpe improvement ~ needs >20 years; only H.10 daily pre-test is informative"
    # observed spread context
    obs = list(csv.DictReader(open(os.path.join(ROOT, "outputs", "EXECUTION_COST_DISTRIBUTIONS.csv"))))
    res["observed_spread_context"] = {f"{r['pair']}|{r['sample_era']}|{r['session_utc']}": r["spread_median_pips"] for r in obs if r["sample_era"] == "2023-24"}
    json.dump(res, open(os.path.join(OUT, "next_hypotheses_power.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
