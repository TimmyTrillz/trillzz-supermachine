"""Execution-cost regression of the FROZEN strategies (diagnostic only; never used to select or promote a rule).

Engine v6 trade paths (unconstrained, 0.01 lot) are re-run with alternative cost models; engines and frozen files are
unchanged. The observed models use HistData bid/ask quotes sampled in 2023-24 (outputs/v11/OBSERVED_SPREAD_BY_HOUR.json):
per pair and broker hour, the median (OBS_MEDIAN) or 90th percentile (OBS_P90) minute-sampled spread. These are
third-party quotes, not FundedNext prices; commission and slippage remain assumptions.
Writes outputs/v11/EXECUTION_REGRESSION.csv and outputs/v11/execution_regression.json.
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, PIP
from fxlab.engine import CostModel, BASE, STRESS, ZERO
from fxlab import engine_v4 as E4, engine_v6 as E6
from fxlab.strategies.common import Context
from fxlab.strategies import s011_fomc_short_usd as S011
from regression_v7 import load, IDS

# v12 addition (default unchanged): optional argv[1] = output dir relative to ROOT (reads its OBSERVED_SPREAD_BY_HOUR.json)
RDIR = os.path.join(ROOT, sys.argv[1]) if len(sys.argv) > 1 else os.path.join(ROOT, "outputs", "v11")
OBS = json.load(open(os.path.join(RDIR, "OBSERVED_SPREAD_BY_HOUR.json")))


class ObservedCost(CostModel):
    def __init__(self, name, q, **kw):
        super().__init__(name, dict(BASE.spread_pips), rollover_mult=1.0, use_recorded_max=False, **kw)
        self.q = q

    def spread(self, b, k):
        r = OBS.get(f"{b.symbol}|{b.ts[k].hour}")
        s = r[self.q] if r and r.get(self.q) is not None else BASE.spread_pips[b.symbol]
        return s * PIP


def variants():
    v = {"BASE (frozen assumption)": (BASE, "FAIL_CLOSED"),
         "BASE + commission $7/lot PER SIDE ($0.14 RT per 0.01)": (CostModel("BASE_COMM14", dict(BASE.spread_pips), commission_usd_rt=0.14), "FAIL_CLOSED"),
         "OBS_MEDIAN spreads (HistData 2023-24 by pair/hour), slip 0.1/0.3, comm $0.14": (ObservedCost("OBS_MEDIAN", "median", commission_usd_rt=0.14), "FAIL_CLOSED"),
         "OBS_P90 spreads, slip 0.1/0.3, comm $0.14": (ObservedCost("OBS_P90", "p90", commission_usd_rt=0.14), "FAIL_CLOSED"),
         "OBS_MEDIAN, zero slippage, comm $0.14": (ObservedCost("OBS_MED_NOSLIP", "median", entry_slip_pips=0.0, stop_slip_pips=0.0, commission_usd_rt=0.14), "FAIL_CLOSED"),
         "OBS_MEDIAN, slippage 0.5/1.5, comm $0.14": (ObservedCost("OBS_MED_SLIP", "median", entry_slip_pips=0.5, stop_slip_pips=1.5, commission_usd_rt=0.14), "FAIL_CLOSED"),
         "STRESS (frozen)": (STRESS, "FAIL_CLOSED"),
         "ZERO cost (gross diagnostic)": (ZERO, "FAIL_CLOSED"),
         "BASE, missing-bar policy FIRST_AVAILABLE (v4-style late fill)": (BASE, "FIRST_AVAILABLE")}
    return v


def main():
    ctx = Context(); p = E4.PreparedV4(ctx.data)
    rows, out = [], {}
    for sid in IDS:
        sigs = load(ctx, sid)
        ea = ({(g.symbol, g.i): S011._broker_from_ny(ctx.data[g.symbol].ts[g.i].date(), 14, 0) for g in sigs} if sid == "S011" else None)
        base = None
        for name, (cm, pol) in variants().items():
            res, _ = E6.run(p, sigs, cm, sid, ea, pol)
            m = E6.metrics(res)
            if base is None:
                base = m["realised_usd"]
            rows.append([sid, "INVALID_FOR_REGISTERED_STRATEGY" if sid == "S008" else "frozen (REJECTED/RESEARCH ONLY)", name, m["closed_trades"],
                         f"{m['realised_usd']:.2f}", f"{m['realised_usd'] - base:+.2f}", m["open_at_data_end"], m["not_filled_delayed_entry"],
                         f"{m['profit_factor']:.3f}" if m["profit_factor"] else ""])
            out[f"{sid}|{name}"] = m
        print(sid, [r[4] for r in rows if r[0] == sid], flush=True)
    with open(os.path.join(RDIR, "EXECUTION_REGRESSION.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy_id", "status", "cost_or_policy_variant", "closed_trades", "realised_usd", "delta_vs_BASE_usd", "open_at_data_end",
                    "not_filled_delayed_entry", "profit_factor"])
        w.writerows(rows)
    json.dump(out, open(os.path.join(RDIR, "execution_regression.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
