"""10-minute feasibility screen for a TRILLZZ idea (stdlib; `python -I`). Uses COUNTS and COSTS only - never returns.

python -I screen.py --hold 1d --per-year 150 --markets 7 --rho 0.5 --years 15 [--cost-rms 0.07] [--tests 40]

--hold        holding period: 15m, 1h, 4h, 1d, 1w, 1m (sets a default cost/RMS from trillzz-costs measurements)
--per-year    independent signals per market per year (after no-overlap rules)
--markets     number of markets traded on the same signal dates
--rho         assumed mean |correlation| between those markets (measure it in the real gate)
--years       years of usable data with the inputs the idea needs
Prints N_eff, S_req vs the 0.150 ceiling, the years needed, and the challenge-speed implication.
"""
import argparse
import math
from statistics import NormalDist

# cost / RMS of the holding-window move, conservative, from project measurements (trillzz-costs, M22, M63, batch 7)
COST_RMS = {"15m": 0.50, "1h": 0.30, "4h": 0.15, "1d": 0.07, "1w": 0.034, "1m": 0.015}
CEIL = 0.150


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hold", required=True, choices=list(COST_RMS))
    ap.add_argument("--per-year", type=float, required=True)
    ap.add_argument("--markets", type=int, default=1)
    ap.add_argument("--rho", type=float, default=0.5)
    ap.add_argument("--years", type=float, required=True)
    ap.add_argument("--cost-rms", type=float)
    ap.add_argument("--tests", type=int, default=40, help="project-wide hypotheses tested so far, incl. this one")
    a = ap.parse_args()
    c = a.cost_rms if a.cost_rms is not None else COST_RMS[a.hold]
    K = NormalDist().inv_cdf(1 - 0.05 / a.tests) + 0.8416
    factor = a.markets / (1 + (a.markets - 1) * a.rho)
    neff_year = a.per_year * factor
    neff = neff_year * a.years
    print(f"K={K:.3f}  cost/RMS={c:.3f}  independent bets per signal date={factor:.2f}  N_eff/yr={neff_year:.0f}  N_eff={neff:.0f}")
    if c >= CEIL:
        print(f"FAIL: costs alone ({c:.3f}) use up the 0.150 ceiling at this holding period. Hold longer.")
        return
    need = (K / (CEIL - c)) ** 2
    s_req = K / math.sqrt(neff) + c if neff > 0 else float("inf")
    print(f"S_req={s_req:.3f}  (needs <= 0.150)  N_eff needed={need:.0f}  years needed={need / neff_year:.1f}")
    print("VERDICT:", "PASSES counting" if s_req <= CEIL and neff >= 300 else "FAILS counting")
    tpm = a.per_year * a.markets / 12
    print(f"challenge speed: about {tpm:.0f} trades/month across markets. Check pass odds with trillzz-challenge-math "
          f"(roughly Sharpe >= 1.2 needed at 20/month for 50% in 6 months; luck alone passes ~22%).")


if __name__ == "__main__":
    main()
