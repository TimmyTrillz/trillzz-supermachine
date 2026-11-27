"""Power-first gate for M62 (NEW): US macro-release-day currency premium. Unconditional quantities only; no returns computed.
Source (read in full this session, pdftotext): Krohn & Mueller, 'Uncovered interest parity in high frequency' (Nov 2024),
Table IV Panel B: dollar portfolio (DOL, long 9 G10 currencies vs USD) SPOT return on FOMC + major US macro days ('Ann',
998 of 5,989 days, Jan 1999-Dec 2023): +2.37% annualised contribution, t = 3.20. Mid quotes, no costs."""
import json, os, math
from statistics import NormalDist
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M = 128; K = NormalDist().inv_cdf(1 - 0.05 / M) + 0.84
ANN_DAYS, YEARS, T = 998, 25.0, 3.20
lit_sd = T / math.sqrt(ANN_DAYS)                 # mean / SD per event implied by the t-stat (gross, frictionless)
per_month = ANN_DAYS / YEARS / 12
N = round(ANN_DAYS / YEARS * 15)                 # events in the allowed 2010-2024 sample (FOMC days included)
MDE = K / math.sqrt(N)
# cost relative to RMS: 5-pair equal-weight USD basket, ~3.0-3.8 pips per pair round trip vs ~50-77 pips daily RMS per pair
# (v6_power_check.json); averaging across correlated pairs (avg corr ~0.6) shrinks basket RMS to ~sqrt(0.6+0.4/5)=0.82 of a pair.
cost_pair = 0.055; cost_basket = cost_pair / math.sqrt(0.6 + 0.4 / 5)
OUT = dict(M=M, K=round(K, 3), events_per_month=round(per_month, 2), N_2010_2024=N, MDE_over_rms=round(MDE, 3),
           literature_effect_sd_per_event_gross=round(lit_sd, 3), cost_over_rms_basket=round(cost_basket, 3),
           mde_plus_cost=round(MDE + cost_basket, 3), power_pass=MDE + cost_basket <= 0.15,
           literature_pass=lit_sd >= MDE + cost_basket, net_edge_sd_if_literature_true=round(lit_sd - cost_basket, 3),
           mde_even_with_all_998_events=round(K / math.sqrt(ANN_DAYS), 3))
json.dump(OUT, open(os.path.join(ROOT, "outputs", "dev", "m62_release_day_gate.json"), "w"), indent=1)
print(json.dumps(OUT, indent=1))
