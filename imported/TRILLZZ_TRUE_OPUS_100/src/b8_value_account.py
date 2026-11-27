"""Batch 8: funded-account compatibility of a months-to-years value hold (no signal, no returns; volatility arithmetic only).

Constraints (unchanged): $12.50 cost-inclusive stop risk per trade, $25 aggregate, $50 daily, $150 overall; P0 $1,000 notional,
P1 $5,000 notional (research only). 0.01 lot = 1,000 base units; USD-quoted pairs: $0.10 per pip at 0.01 lot.
Swap: actual broker swaps UNKNOWN -> scenario S3 of the carry study (0.5 pip per night, 7 charges/week incl. triple Wednesday).
Stop-hit probabilities use a driftless Brownian approximation P(hit) = 2 * (1 - Phi(d / (sigma * sqrt(t)))).
Writes outputs/b8/value_account.json.
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, load_all, PIP

B8 = os.path.join(ROOT, "outputs", "b8")
COST_RT = {"AUDUSD": 3.05, "EURUSD": 2.2, "GBPUSD": 2.9, "NZDUSD": 3.05}
SWAP_PIPS_NIGHT = 0.5
HORIZONS = (3, 6, 12, 24, 36)


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def p_hit(d, sigma, years):
    return 1.0 if d <= 0 else 2 * (1 - phi(d / (sigma * math.sqrt(years))))


def main():
    pw = json.load(open(os.path.join(B8, "value_power.json")))
    d = load_all()
    res = {"assumptions": {"swap_pips_per_night_S3": SWAP_PIPS_NIGHT, "nights_per_year": 365, "lot": "0.01 (minimum assumed; broker spec unconfirmed)"}, "per_pair": {}}
    rho = pw["crosspair_corr_monthly"]
    for p in COST_RT:
        price = sum(c for t, c in zip(d[p].ts, d[p].c) if t.year in (2023, 2024)) / sum(1 for t in d[p].ts if t.year in (2023, 2024))
        sig_ann = pw["sig_h"]["12"][p]
        sig_pips = sig_ann * price / PIP
        notional = 1000 * price
        row = {"price_2023_24": price, "annual_vol_pct": 100 * sig_ann, "annual_vol_pips": sig_pips, "notional_usd_0.01lot": notional,
               "fits_P0_1000": notional <= 1000, "swap_S3_usd_per_year": SWAP_PIPS_NIGHT * 365 * 0.10, "horizons": {}}
        for h in HORIZONS:
            yrs = h / 12
            swap_pips = SWAP_PIPS_NIGHT * 365 * yrs
            stop_room = 125 - COST_RT[p] - swap_pips          # cost-inclusive $12.50 budget at $0.10/pip
            row["horizons"][h] = {"swap_pips_over_hold": swap_pips, "stop_room_pips_after_cost_and_swap": stop_room,
                                  "P_stop_hit_before_horizon": p_hit(stop_room, sig_pips, yrs),
                                  "one_sd_move_usd_0.01lot": sig_pips * math.sqrt(yrs) * 0.10,
                                  "P_single_leg_reaches_minus_150_usd": p_hit(150 / 0.10, sig_pips, yrs)}
        res["per_pair"][p] = row
    # P1 research book: 4 legs (time-series, all long or short vs USD: correlated) vs cross-sectional 2-long/2-short spread
    legs = res["per_pair"]
    s_usd = [legs[p]["annual_vol_pips"] * 0.10 for p in legs]
    var_ts = sum(a * b * (1 if i == j else rho) for i, a in enumerate(s_usd) for j, b in enumerate(s_usd))
    var_cs = sum(a * b * (1 if i == j else (rho if (i < 2) == (j < 2) else -rho)) for i, a in enumerate(s_usd) for j, b in enumerate(s_usd))
    res["P1_book"] = {}
    for name, var in (("4_legs_same_direction_vs_USD", var_ts), ("2_long_2_short_cross_section", var_cs)):
        s = math.sqrt(max(var, 1e-9))
        res["P1_book"][name] = {"annual_sd_usd": s, **{f"P_reach_minus_150_within_{h}m": p_hit(150, s, h / 12) for h in HORIZONS},
                                # P(at least one of 252 independent days loses more than $50) = 1 - P(day >= -50)^252
                                "P_any_day_below_minus_50_in_1y_approx": 1 - phi(50 / (s / math.sqrt(252))) ** 252}
    # $400 Phase-1 target under optimistic literature effects (no data returns): Model A Sharpe implied by expected t
    tA = pw["model_A"]["primary_1999_2024_4ccy"]["12"]["expected_t"]
    sr = tA / math.sqrt(26)
    s_cs = res["P1_book"]["2_long_2_short_cross_section"]["annual_sd_usd"]
    gain = sr * s_cs
    res["phase1_target"] = {"implied_annual_sharpe_modelA": sr, "expected_usd_per_year_P1_cross_section": gain,
                            "minus_swap_S3_4_legs_usd_per_year": gain - 4 * 18.25, "years_to_400_before_swaps": 400 / gain if gain > 0 else None}
    json.dump(res, open(os.path.join(B8, "value_account.json"), "w"), indent=1)
    print(json.dumps(res, indent=1)[:6000])


if __name__ == "__main__":
    main()
