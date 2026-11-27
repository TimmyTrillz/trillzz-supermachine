"""Power-first gate for M61 (NEW): gold Asian-hours / overnight drift. Unconditional quantities only; no gold returns computed
(no gold M15 data is on disk and none is needed: the literature-effect condition fails for any plausible RMS, shown below)."""
import json, os, math
from statistics import NormalDist
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
M = 127                                   # last honest count in this workspace = 126 (EDGE2 gate) + M61
K = NormalDist().inv_cdf(1 - 0.05 / M) + 0.84
N = 10 * 250                              # one trade per trading day, time-of-day work 2015-2024 only (skill rule)
MDE = K / math.sqrt(N)                    # in RMS units
LIT = 1.61 / math.sqrt(252)               # best published figure: annual Sharpe 1.61 PRE-cost (Donati & Jung CBS thesis, abstract only) -> per-trade
# cost per 0.01 lot (1 oz) round trip: spread (conservative $0.30-0.40) + slippage $0.05-0.10/side + FundedNext metals commission 0.0016%/side
def cost(spread, slip, px=1600.0): return spread + 2 * slip + 2 * 0.000016 * px
rows = []
for rms in (6.0, 8.0, 10.0, 12.0):          # plausible 8-hour Asian-session RMS in $/oz over 2015-2024 (gold ~15%/yr vol, ~$1,600 average)
    for sp, sl, lab in ((0.40, 0.10, "conservative"), (0.30, 0.05, "optimistic")):
        c = cost(sp, sl) / rms
        rows.append(dict(rms_usd=rms, costs=lab, cost_over_rms=round(c, 3), mde_plus_cost=round(MDE + c, 3),
                         power_pass=MDE + c <= 0.15, literature_effect=round(LIT, 3), literature_pass=LIT >= MDE + c,
                         net_edge_sd_if_literature_true=round(LIT - c, 3)))
max_cost_for_lit = LIT - MDE
OUT = dict(M=M, K=round(K, 3), N=N, MDE_over_rms=round(MDE, 3), literature_per_trade=round(LIT, 3),
           cost_ceiling_over_rms_for_literature_pass=round(max_cost_for_lit, 4),
           rms_needed_for_that_with_optimistic_cost_usd=round(cost(0.30, 0.05) / max_cost_for_lit, 1), grid=rows)
json.dump(OUT, open(os.path.join(ROOT, "outputs", "dev", "m61_gold_asia_gate.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in OUT.items() if k != "grid"}, indent=1))
for r in rows: print(r)
