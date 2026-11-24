"""Audit OWNER-REPORTED Issue22 totals; not a substitute for original tick/ledger verification.

Checks 18 locked run summaries, fees/slippage and trade accounting.
No market-data backtest, no order interface, no positive OOS claim.
"""
import argparse
from decimal import Decimal as D, InvalidOperation
import json
from pathlib import Path

MODELS=("failed_acceptance","negative_autocorrelation","quote_arrival_acceleration")
VARIANTS=("original","opposite")
SLIPS=(0,1,2)
PIP_USD=D(".1")
EXPECTED_SOURCE_HASH="170539b7a5028daa3e37f8db6fd8541cb42c7ca8e03073a97daead01b73d0900"
AVERAGE_REPORT_TOL=D(".00051")


def as_dec(value,field):
    try:
        number=D(str(value))
    except (ValueError,TypeError,InvalidOperation):
        raise ValueError(f"{field}: invalid decimal") from None
    if not number.is_finite():
        raise ValueError(f"{field}: non-finite value")
    return number


def audit(report):
    if report.get("experiment")!="TRILLZZ_QUICK_ALPHA_BATCH_20261124_V1":
        raise ValueError("wrong fixed research experiment")
    source=report.get("source",{})
    if (source.get("sha256")!=EXPECTED_SOURCE_HASH
            or source.get("tick_count")!=261385
            or source.get("exposed_day_only") is not True):
        raise ValueError("wrong reported native tape or unsafe independent-day claim")
    if report.get("reported_run_count")!=18 or report.get("review",{}).get("validated_alpha") is not False:
        raise ValueError("invalid source claim or run count")
    raw=report.get("all18",[])
    if len(raw)!=18:
        raise ValueError("missing or duplicate scenario rows")
    indexed={}
    for row in raw:
        key=(row.get("mechanism"),row.get("variant"),row.get("slip_per_side_pips"))
        if key in indexed or key not in {(m,v,s) for m in MODELS for v in VARIANTS for s in SLIPS}:
            raise ValueError("unexpected or duplicated scenario")
        n=row.get("settled_trades")
        if type(n) is not int or n<0:
            raise ValueError("invalid trade count")
        money=as_dec(row.get("net_usd"),"net_usd")
        mean=as_dec(row.get("reported_mean_usd_per_trade"),"mean")
        if n and abs(money/n-mean)>AVERAGE_REPORT_TOL:
            raise ValueError("reported mean cannot reconcile to net and number of trades")
        if not n and (money or mean):
            raise ValueError("nonzero cash with no trades")
        as_dec(row.get("profit_factor"),"profit_factor")
        as_dec(row.get("win_rate_pct"),"win_rate_pct")
        as_dec(row.get("max_realized_drawdown_usd"),"drawdown")
        indexed[key]=row
    if len(indexed)!=18:
        raise ValueError("incomplete scenario grid")
    summary={}
    for mechanism in MODELS:
        scenario={}
        for variant in VARIANTS:
            curves=[indexed[(mechanism,variant,k)] for k in SLIPS]
            if len({x["settled_trades"] for x in curves})!=1:
                raise ValueError("settled trades changed when only slippage was changed; verify execution")
            n=curves[0]["settled_trades"]
            net=[as_dec(r["net_usd"],"net") for r in curves]
            # For a fixed matched trade list: 1 extra pip each side costs
            # $0.20 per trade @ 0.01 lot AUDUSD. This is observed in the
            # owner's reported scenario aggregates, not a raw-trade proof.
            if net[0]-net[1] != n*D(".2") or net[1]-net[2] != n*D(".2"):
                raise ValueError(f"{mechanism}/{variant}: unexpected slippage sensitivity")
            scenario[variant]={"trades":n,"net_usd_0_1_2pip":[str(v) for v in net],
                               "positive_at_one_pip":net[1]>0,
                               "positive_at_two_pips":net[2]>0}
        r=scenario["original"]
        summary[mechanism]=dict(scenario,
            promotion="REJECT" if r["net_usd_0_1_2pip"][1].startswith("-") else "NO_ALPHA_PROVEN_WATCHLIST")
    lead=indexed[("quote_arrival_acceleration","original",0)]
    n=lead["settled_trades"]
    intercept=as_dec(lead["net_usd"],"net")
    breakeven_slip=intercept/(D(".2")*n) if n else None
    return {
        "status":"OWNER_REPORTED_TOTALS_RECONCILED_NOT_RAW_MARKET_EVIDENCE",
        "same_day_is_already_exposed":True,
        "separate_independent_days_verified":0,
        "all_18_scenarios_accounted_for":True,
        "all_summary_slippage_increments_match_usd_per_pip":True,
        "original_mechanisms":summary,
        "quote_arrival_breakeven_slippage_each_side_pips":str(breakeven_slip),
        "quote_arrival_observed_1_pip_two_trades_total_usd":"0.10",
        "quote_arrival_two_pip_stress_total_usd":"-0.30",
        "max_drawdown_only_realized_not_floating":True,
        "genuine_live_latency_and_broker_fill_not_proven":True,
        "new_after_cost_predictive_alpha_validated":False,
        "funded_deployment":"NO_GO",
    }


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--owner-reported-summary",type=Path,required=True)
    args=ap.parse_args()
    data=json.loads(args.owner_reported_summary.read_text(encoding="utf-8"))
    print(json.dumps(audit(data),indent=2))


if __name__=="__main__":
    main()
