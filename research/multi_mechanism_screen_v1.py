"""Three pre-frozen H1 mechanism SCREENERS on already-used EV development data.

NOT a funded backtest. Hypothetical events may overlap, and events after a
permanent funded-account halt are included. The only intent is to reject
nonviable signal families cheaply, before account-engineering or new OOS data.

All rules use completed bars and enter at the next available H1 OPEN only
when exact next-hour timestamp exists. Side-specific Bid/Ask, roundtrip
commission and 0/1/2-pip additional slippage on EACH side are modeled.
Future bar HIGH/LOW are adverse mark approximations, NOT broker fill sequences.
"""
import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime,timezone
from decimal import Decimal as D
import json
from pathlib import Path
from statistics import median

from research.h1_failed_auction_v1 import (
    SYMBOLS,YEARS,PIP,HOUR,HOLD_HOURS,STOP_PIPS,SLIPPAGES,
    USD_UNITS,COMMISSION_RT,PER_TRADE_RISK_CAP,NOTIONAL_CAP,
    parse_ev_bundle,risk_day,pnl_for_quote,reservation_usd
)
from research.fx_weekly_admission import from_epoch_seconds

MECHANISMS=("compression_breakout","range_impulse_continuation","usd_cross_dispersion_reversal")
SPREAD_LIMIT=D("2")
COMPRESSION_RATIO=D(".70")
COMPRESSION_BARS=12
PREV_COMPRESSION_BARS=36
BREAK_CONFIRM_PIPS=D(1)
IMPULSE_MULTIPLIER=D("2.5")
IMPULSE_LOOKBACK=24
IMPULSE_CLOSE_QUANTILE=D(".20")
CROSS_WINDOW=6
CROSS_BASELINE=24
CROSS_STANDARD_SCORE=D("1.2")
CROSS_MIN_RELATIVE_SCORE=D(".5")


@dataclass(frozen=True)
class Candidate:
    mechanism:str
    t:int
    symbol:str
    direction:int


def history(bars,t,n):
    """Previous n complete consecutive H1 bars only (before current t)."""
    x=[bars.get(t-k*HOUR) for k in range(1,n+1)]
    return x if all(a is not None for a in x) else None


def _range(b):
    return b.bh-b.bl


def compression_breakout(bars,symbol,t):
    """Volatility compression then break from prior 12-hour Bid range."""
    old=history(bars,t,COMPRESSION_BARS+PREV_COMPRESSION_BARS)
    b=bars.get(t)
    if old is None or b is None:
        return None
    first=old[:COMPRESSION_BARS]
    earlier=old[COMPRESSION_BARS:]
    recent_mean=sum((_range(x) for x in first),D(0))/len(first)
    older_mean=sum((_range(x) for x in earlier),D(0))/len(earlier)
    if older_mean<=0 or recent_mean>COMPRESSION_RATIO*older_mean:
        return None
    ceiling=max(x.bh for x in first)
    floor=min(x.bl for x in first)
    margin=BREAK_CONFIRM_PIPS*PIP[symbol]
    high=b.bc>=ceiling+margin
    low=b.bc<=floor-margin
    if high==low:
        return None
    return Candidate("compression_breakout",t+HOUR,symbol,1 if high else -1)


def range_impulse_continuation(bars,symbol,t):
    """Unusually large completed H1 range closes near extreme => continuation."""
    old=history(bars,t,IMPULSE_LOOKBACK)
    b=bars.get(t)
    if old is None or b is None:
        return None
    typical=D(str(median(_range(x) for x in old)))
    current=_range(b)
    if typical<=0 or current<IMPULSE_MULTIPLIER*typical:
        return None
    high=(b.bc-b.bl)/current
    if high>=D(1)-IMPULSE_CLOSE_QUANTILE:
        direction=1
    elif high<=IMPULSE_CLOSE_QUANTILE:
        direction=-1
    else:
        return None
    return Candidate("range_impulse_continuation",t+HOUR,symbol,direction)


def cross_dispersion(books,t):
    """USDJPY/USDCHF 6h returns strongly disagree in standardized pip units.

    Pick the stronger deviation's own USD-base symbol for a reversion fade.
    This is relative-directional dispersion, NOT same-direction USD lead to AUD.
    Not guaranteed independent of older relative-strength studies.
    """
    metrics={}
    for symbol in ("USDJPY","USDCHF"):
        bars=books[symbol]
        now=bars.get(t)
        old=history(bars,t,CROSS_BASELINE)
        if now is None or old is None:
            return None
        scale=D(str(median((_range(x)/PIP[symbol] for x in old))))
        if scale<=0:
            return None
        delta=(now.bc-old[CROSS_WINDOW-1].bc)/PIP[symbol]
        metrics[symbol]=delta/scale
    a,b=metrics["USDJPY"],metrics["USDCHF"]
    if a*b>=0 or abs(a)<CROSS_STANDARD_SCORE or abs(b)<CROSS_STANDARD_SCORE:
        return None
    if abs(abs(a)-abs(b))<CROSS_MIN_RELATIVE_SCORE:
        return None
    symbol="USDJPY" if abs(a)>abs(b) else "USDCHF"
    strongest=metrics[symbol]
    return Candidate("usd_cross_dispersion_reversal",t+HOUR,symbol,-1 if strongest>0 else 1)


def discover(books):
    sigs=[]
    by_mechanism=Counter()
    for symbol in SYMBOLS:
        bars=books[symbol]
        for t in sorted(bars):
            for rule in (compression_breakout,range_impulse_continuation):
                result=rule(bars,symbol,t)
                if result:
                    sigs.append(result)
                    by_mechanism[result.mechanism]+=1
    # Scanning only UTC timestamps available simultaneously in both USD pairs;
    # the chosen leg is selected from already-closed data.
    for t in sorted(set(books["USDJPY"]) & set(books["USDCHF"])):
        result=cross_dispersion(books,t)
        if result:
            sigs.append(result)
            by_mechanism[result.mechanism]+=1
    return sorted(sigs,key=lambda x:(x.t,x.mechanism,x.symbol)),dict(by_mechanism)


def hypothetic_event(books,s,slip,reverse):
    side=-s.direction if reverse else s.direction
    sym=s.symbol
    pip=PIP[sym]
    ts=s.t
    calendar=from_epoch_seconds(ts,ts+HOLD_HOURS*HOUR,source_to_utc_verified=True)
    if not calendar["admitted"]:
        return "weekend",None
    if risk_day(ts)!=risk_day(ts+HOLD_HOURS*HOUR):
        return "risk_reset_crossing",None
    entry=books[sym].get(ts)
    if entry is None:
        return "no_next_hour_quote",None
    if entry.bo<=0 or entry.ao<=entry.bo or (entry.ao-entry.bo)/pip>SPREAD_LIMIT:
        return "spread",None
    notional=entry.ao*USD_UNITS if sym=="AUDUSD" else USD_UNITS
    if notional>NOTIONAL_CAP:
        return "notional",None
    reserve=reservation_usd(sym,entry.ao,slip)
    if reserve>PER_TRADE_RISK_CAP:
        return "reserve",None
    price=entry.ao+slip*pip if side==1 else entry.bo-slip*pip
    stop=price-side*STOP_PIPS*pip
    if side*((entry.bo if side==1 else entry.ao)-stop)<=0:
        return "stop_crossed_at_entry",None
    marked_loss=D(0)
    pnl=None
    cause=None
    for h in range(HOLD_HOURS):
        b=books[sym].get(ts+h*HOUR)
        if b is None:
            return "missing_held_hour",None
        adverse_quote=b.bl if side==1 else b.ah
        mark=pnl_for_quote(sym,side,price,adverse_quote,slip,b)
        marked_loss=max(marked_loss,-mark)
        if side*(adverse_quote-stop)<=0:
            pnl=mark;cause="adverse_h1_stop"
            break
    if pnl is None:
        b=books[sym].get(ts+HOLD_HOURS*HOUR)
        if b is None:
            return "missing_exit_hour",None
        closing=b.bo if side==1 else b.ao
        pnl=pnl_for_quote(sym,side,price,closing,slip,b)
        cause="timed_3h_exit"
    marked_loss=max(marked_loss,-pnl)
    return "settled",{
        "entry_s":ts,"year":datetime.fromtimestamp(ts,timezone.utc).year,
        "risk_day":risk_day(ts),"symbol":sym,"side":side,
        "pnl_usd":str(pnl),"max_modeled_adverse_loss_usd":str(marked_loss),
        "reserve_usd":str(reserve),"reserve_overrun":-pnl>reserve,
        "hard_12_50_overrun":-pnl>PER_TRADE_RISK_CAP,
        "exit":cause,"not_fundable_due_to_overlap_and_halts":True,
    }


def evaluate(books,signals,mechanism,slip,reverse):
    selected=[s for s in signals if s.mechanism==mechanism]
    reasons=Counter();trades=[]
    for s in selected:
        reason,trade=hypothetic_event(books,s,slip,reverse)
        reasons[reason]+=1
        if trade is not None:
            trades.append(trade)
    gains=[D(x["pnl_usd"]) for x in trades if D(x["pnl_usd"])>0]
    losses=[-D(x["pnl_usd"]) for x in trades if D(x["pnl_usd"])<0]
    n=len(trades)
    total=sum(gains,D(0))-sum(losses,D(0))
    years={}
    for y in YEARS:
        year_trades=[x for x in trades if x["year"]==y]
        years[str(y)]={"settled_shadow_events":len(year_trades),
                       "distinct_risk_days":len({x["risk_day"] for x in year_trades}),
                       "mean_usd_per_event":str(sum((D(x["pnl_usd"]) for x in year_trades),D(0))/len(year_trades)) if year_trades else None}
    return {
        "mechanism":mechanism,"direction":"opposite_control" if reverse else "original",
        "slippage_pips_per_side":str(slip),"raw_signals":len(selected),
        "reason_counts":dict(reasons),"settled_shadow_events":n,
        "mean_usd_per_event":str(total/n) if n else None,
        "net_overlapping_shadow_event_sum_usd_NOT_PORTFOLIO_PNL":str(total),
        "profit_factor_event_level":str(sum(gains,D(0))/sum(losses,D(0))) if losses else None,
        "win_rate_event_level":str(D(len(gains))/n) if n else None,
        "modeled_stop_count":sum(x["exit"]=="adverse_h1_stop" for x in trades),
        "reserve_overrun_count":sum(x["reserve_overrun"] for x in trades),
        "hard_12_50_loss_count":sum(x["hard_12_50_overrun"] for x in trades),
        "worst_modelled_hourly_adverse_loss_usd":str(max((D(x["max_modeled_adverse_loss_usd"]) for x in trades),default=D(0))),
        "unique_risk_days":len({x["risk_day"] for x in trades}),
        "yearly":years,
        "trades":trades,
        "actual_funded_account_simulated":False
    }


def screen(books):
    signals,counts=discover(books)
    return {
        "classification":"DEVELOPMENT_ONLY_OVERLAPPING_SIGNAL_SCREEN_NO_ACCOUNT_COMPLIANCE",
        "economic_ideas_registered_before_local_real_data_evaluation":True,
        "source":"owner authorized EV-attributed three-pair 2017-20 H1 BidAsk OHLC (already mined development years)",
        "source_utc_calendar":"EV documented UTC Unix timestamp; NY DST-based conservative weekend veto",
        "matched_costs":"0.01lot, $0.14 roundtrip, 0/1/2 pip adverse each side, true open BidAsk, adverse H1 extreme stop",
        "signals_per_mechanism":{m:counts.get(m,0) for m in MECHANISMS},
        "data_is_independent_OOS":False,
        "hypothetic_events_cannot_be_aggregated_into_fundable_PNL":True,
        "screened_comparisons_not_independent":18,
        "must_reject_low_sample_or_negative_after_cost":True,
        "funded_deployment":"NO_GO",
        "runs":[evaluate(books,signals,m,slip,opp)
                for m in MECHANISMS for slip in SLIPPAGES for opp in (False,True)]
    }


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--ev-bundle",type=Path,required=True)
    ap.add_argument("--bundle-sha256",required=True)
    ap.add_argument("--confirm-ev-utc-schema",action="store_true")
    a=ap.parse_args()
    if not a.confirm_ev_utc_schema:
        raise SystemExit("Explicit EV UTC schema acknowledgement required")
    books,members=parse_ev_bundle(a.ev_bundle,a.bundle_sha256)
    result=screen(books)
    result["input_zip_sha256"]=a.bundle_sha256.lower()
    result["original_member_sha256"]=members
    print(json.dumps(result,indent=2))


if __name__=="__main__":
    main()
