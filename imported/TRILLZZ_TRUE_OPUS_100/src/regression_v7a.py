"""v7 POLICY AMENDMENT A1 (disclosed, post-run): an ALL_OR_NONE basket whose frozen signal file contains fewer legs
than the strategy SPEC requires is rejected (REJECTED_INCOMPLETE_BASKET_IN_FROZEN_FILE) instead of being executed
with the legs that happen to be present.

Found during the v7 rerun: v1's per-symbol overlap filter (batch 1) dropped one leg of S008's weekly long/short pair
whenever that symbol was still occupied by the previous week's position. 42 of 82 S008 weeks in the frozen file are
single-leg remnants. Required legs from SPEC text: S007 = 2, S008 = 2, S011 = 4, S003 = 4 ("BUY all four").
Writes outputs/v7/V7A_INCOMPLETE_BASKET_AMENDMENT.csv. The original v7 results remain in V6_GUARDED_RESULTS.csv.
"""
import csv
import os
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from fxlab.engine import BASE
from fxlab import engine_v4 as E4, engine_v7 as E7
from fxlab.portfolio_policy_v7 import build_intents
from fxlab.strategies.common import Context
from fxlab.strategies import s011_fomc_short_usd as S011
from regression_v7 import load

REQUIRED_LEGS = {"S003": 4, "S007": 2, "S008": 2, "S011": 4}


def main():
    ctx = Context(); p = E4.PreparedV4(ctx.data)
    rows = []
    for sid, need in REQUIRED_LEGS.items():
        sigs = load(ctx, sid)
        ea = ({(g.symbol, g.i): S011._broker_from_ny(ctx.data[g.symbol].ts[g.i].date(), 14, 0) for g in sigs} if sid == "S011" else None)
        intents = build_intents(sid, sigs, p, ea)
        by = defaultdict(list)
        for it in intents:
            by[it.basket_id].append(it)
        complete = [it for b, legs in by.items() if len(legs) == need for it in legs]
        incomplete = [it for b, legs in by.items() if len(legs) != need for it in legs]
        outs_all = E7.run_portfolio(p, intents, BASE)
        outs_a1 = E7.run_portfolio(p, complete, BASE)
        r_all = sum(o.result.realised_usd for o in outs_all if o.status == "CLOSED")
        r_a1 = sum(o.result.realised_usd for o in outs_a1 if o.status == "CLOSED")
        n_a1 = sum(1 for o in outs_a1 if o.status == "CLOSED")
        rej = Counter(o.reason for o in outs_a1 if o.status in ("REJECTED", "NOT_FILLED"))
        rej["REJECTED_INCOMPLETE_BASKET_IN_FROZEN_FILE"] = len(incomplete)
        rows.append([sid, need, len(by), sum(1 for legs in by.values() if len(legs) != need), len(incomplete),
                     f"{r_all:.2f}", sum(1 for o in outs_all if o.status == "CLOSED"), f"{r_a1:.2f}", n_a1, dict(rej)])
        print(sid, "baskets", len(by), "incomplete", rows[-1][3], "| v7", r_all, "-> v7a", r_a1, n_a1, dict(rej))
    os.makedirs(os.path.join(ROOT, "outputs", "v7"), exist_ok=True)
    with open(os.path.join(ROOT, "outputs", "v7", "V7A_INCOMPLETE_BASKET_AMENDMENT.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy_id", "required_legs_per_spec", "baskets_in_frozen_file", "incomplete_baskets", "incomplete_leg_signals",
                    "v7_compliant_realised_usd", "v7_closed", "v7a_compliant_realised_usd", "v7a_closed", "v7a_blocked_by_reason"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
