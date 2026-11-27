"""Parity diagnostic: engine v7 vs engine v8 at P0 with v8's NEW protections switched off (aggregate stop-risk cap, loss
stops/headroom and margin limit set to non-binding values). Remaining differences can only come from v8's corrected
mechanics: Q2 causal spread at admission, Q7 'reject units that cannot fit alone first', Q8 capacity release at the
exit bar close. Each admission difference is classified. Writes outputs/v8/PARITY_V7_V8.csv. FIXED_MIN, BASE costs.
"""
import csv
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT
from fxlab.engine import BASE
from fxlab import engine_v4 as E4, engine_v7 as E7, engine_v8 as E8
from fxlab.portfolio_policy_v7 import build_intents
from fxlab.strategies.common import Context
from fxlab.strategies import s011_fomc_short_usd as S011
from regression_v7 import load, IDS

LIVE7 = ("CLOSED", "OPEN_AT_DATA_END", "UNRESOLVED_EVENT_QUOTE")


def main():
    ctx = Context(); p = E4.PreparedV4(ctx.data)
    rows = []
    for sid in IDS:
        sigs = load(ctx, sid)
        ea = ({(g.symbol, g.i): S011._broker_from_ny(ctx.data[g.symbol].ts[g.i].date(), 14, 0) for g in sigs} if sid == "S011" else None)
        ints = build_intents(sid, sigs, p, ea)
        o7 = E7.run_portfolio(p, ints, BASE)
        pol = E8.RiskPolicyV8("P0-parity", 1000.0, agg_stop_risk_cap_usd=1e9, daily_loss_stop_usd=1e9, overall_dd_stop_usd=1e9,
                              margin_util_limit=1e9)
        o8, _ = E8.run(p, ints, BASE, pol)
        a7 = {(o.intent.signal.symbol, o.intent.signal.i): o for o in o7}
        cls = Counter()
        for o in o8:
            k = (o["intent"].signal.symbol, o["intent"].signal.i)
            x7 = a7[k]
            l7, l8 = x7.status in LIVE7, o["status"] in E8.LIVE
            if l7 == l8:
                continue
            r7 = x7.cash_risk_est > 12.50 + 1e-9; r8 = o["risk_usd"] > 12.50 + 1e-9
            if r7 != r8:
                cls["Q2 causal-spread cash-risk decision differs"] += 1
            elif l8 and not l7:
                cls["admitted in v8 only (Q7/Q8 capacity release or alone-first rule)"] += 1
            else:
                cls["admitted in v7 only (capacity consequence of earlier differences)"] += 1
        r7 = sum(o.result.realised_usd for o in o7 if o.status == "CLOSED")
        r8 = sum(o["realised_usd"] for o in o8 if o["status"] == "CLOSED")
        rows.append([sid, sum(1 for o in o7 if o.status in LIVE7), f"{r7:.2f}", sum(1 for o in o8 if o["status"] in E8.LIVE), f"{r8:.2f}",
                     sum(cls.values()), "; ".join(f"{k}: {v}" for k, v in cls.items())])
        print(rows[-1])
    with open(os.path.join(ROOT, "outputs", "v8", "PARITY_V7_V8.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy_id", "v7_executed", "v7_realised_usd", "v8_parity_executed", "v8_parity_realised_usd", "admission_differences",
                    "classification"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
