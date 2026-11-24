"""Uncensored SIGNAL-LEVEL diagnostic for frozen Issue #25 failed-auction rule.

CRITICAL: NOT an account backtest, NOT eligible FundedNext P/L.
Includes mutually overlapping trades, hypothetical positions that a funded
account must NEVER enter after a loss-reserve or risk halt. The original 6
shared-account NO-GO ledgers stay untouched.

Purpose: determine whether after-cost signal expectancy in the already-exposed
2017-20 DEVELOPMENT period deserves any future independent investigation.
"""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from decimal import Decimal as D
import argparse
import json
from pathlib import Path

from research.fx_weekly_admission import from_epoch_seconds
from research.h1_failed_auction_v1 import (
    SYMBOLS, YEARS, PIP, HOUR, HOLD_HOURS, STOP_PIPS,
    SLIPPAGES, USD_UNITS, COMMISSION_RT, NOTIONAL_CAP,
    PER_TRADE_RISK_CAP, START_EQUITY, Bar, Candidate,
    candidate_stream, convert_quote_pnl, pnl_for_quote,
    reservation_usd, risk_day, parse_ev_bundle,
)


def diagnostic_trade(books, cand, slip, *, opposite=False):
    """One hypothetical independent event, no portfolio/account continuity."""
    symbol=cand.symbol
    side=(-cand.direction if opposite else cand.direction)
    bars=books[symbol]
    window=from_epoch_seconds(cand.ts,cand.ts+HOLD_HOURS*HOUR,
                              source_to_utc_verified=True)
    if not window["admitted"]:
        return "pre_entry_weekend_blackout",None
    if risk_day(cand.ts)!=risk_day(cand.ts+HOLD_HOURS*HOUR):
        return "risk_day_reset_crossing",None
    entry=bars.get(cand.ts)
    if entry is None:
        return "missing_next_hour_entry",None
    pip=PIP[symbol]
    spread=(entry.ao-entry.bo)/pip
    if entry.bo<=0 or entry.ao<=entry.bo or spread>D(2):
        return "invalid_or_wide_entry_spread",None
    notional=entry.ao*USD_UNITS if symbol=="AUDUSD" else USD_UNITS
    if notional>NOTIONAL_CAP:
        return "over_notional",None
    reserve=reservation_usd(symbol,entry.ao,slip)
    if reserve>min(PER_TRADE_RISK_CAP,START_EQUITY*D(".0025"),START_EQUITY-D(4850)):
        return "ineligible_pretrade_reserve",None
    opened=(entry.ao+slip*pip if side==1 else entry.bo-slip*pip)
    stop=opened-side*STOP_PIPS*pip
    if side*((entry.bo if side==1 else entry.ao)-stop)<=0:
        return "stop_already_breached_on_entry",None

    outcome=None
    reason=None
    extreme_loss=D(0)
    for h in range(HOLD_HOURS):
        b=bars.get(cand.ts+h*HOUR)
        if b is None:
            return "unresolved_held_h1_quote",None
        adverse_quote=b.bl if side==1 else b.ah
        marked=pnl_for_quote(symbol,side,opened,adverse_quote,slip,b)
        extreme_loss=max(extreme_loss,-marked)
        if side*(adverse_quote-stop)<=0:
            outcome=marked
            reason="conservative_h1_extreme_stop"
            break

    if outcome is None:
        exit_bar=bars.get(cand.ts+HOLD_HOURS*HOUR)
        if exit_bar is None:
            return "unresolved_scheduled_exit_quote",None
        exit_quote=exit_bar.bo if side==1 else exit_bar.ao
        outcome=pnl_for_quote(symbol,side,opened,exit_quote,slip,exit_bar)
        reason="next_h1_open_after_3h"
    extreme_loss=max(extreme_loss,-outcome)
    return "settled",{
        "symbol":symbol,
        "entry_server_epoch_s":cand.ts,
        "signal_server_epoch_s":cand.signal_bar_ts,
        "year":datetime.fromtimestamp(cand.ts,timezone.utc).year,
        "risk_day":risk_day(cand.ts),
        "side":side,
        "slip_pips_per_side":str(slip),
        "pnl_usd":str(outcome),
        "reserve_usd":str(reserve),
        "reserve_overrun":-outcome>reserve,
        "hard_risk_cap_overrun":-outcome>PER_TRADE_RISK_CAP,
        "worst_hourly_extreme_loss_usd":str(extreme_loss),
        "execution":reason,
        "is_not_portfolio_tradable":True,
    }


def summarize_one(books,all_signals,slip,opposite=False):
    reasons=Counter()
    events=[]
    every_signal=len(all_signals)
    for cand in all_signals:
        reason,trade=diagnostic_trade(books,cand,slip,opposite=opposite)
        reasons[reason]+=1
        if trade is not None:
            events.append(trade)
    if sum(reasons.values())!=every_signal:
        raise ValueError("silent signal drop")
    win=[D(t["pnl_usd"]) for t in events if D(t["pnl_usd"])>0]
    loss=[-D(t["pnl_usd"]) for t in events if D(t["pnl_usd"])<0]
    net=sum(win,D(0))-sum(loss,D(0))
    n=len(events)
    yearly={str(y):[t for t in events if t["year"]==y] for y in YEARS}
    return {
        "direction":"opposite_control" if opposite else "original",
        "slippage_pips_per_side":str(slip),
        "all_source_signals":every_signal,
        "settled_hypothetical_signals":n,
        "unmodeled_due_to_missing_quotes":reasons["unresolved_held_h1_quote"]+reasons["unresolved_scheduled_exit_quote"],
        "all_reason_counts":dict(reasons),
        "by_year":{str(y):{
            "hypothetical_settled_events":len(v),
            "independent_risk_days_with_events":len({t["risk_day"] for t in v}),
            "net_sum_over_overlapping_hypothetical_events_usd":str(sum((D(t["pnl_usd"]) for t in v),D(0))),
            "mean_event_pnl_usd":str(sum((D(t["pnl_usd"]) for t in v),D(0))/len(v)) if v else None,
            } for y,v in ((y,yearly[str(y)]) for y in YEARS)},
        "net_sum_over_overlapping_hypothetical_events_usd":str(net),
        "mean_event_net_usd":str(net/n) if n else None,
        "profit_factor_event_level":str(sum(win,D(0))/sum(loss,D(0))) if loss else None,
        "win_rate_event_level":str(D(len(win))/n) if n else None,
        "events_with_reserve_overrun":sum(t["reserve_overrun"] for t in events),
        "events_with_hard_12_50_usd_loss":sum(t["hard_risk_cap_overrun"] for t in events),
        "worst_single_hypothetical_net_usd":str(min((D(t["pnl_usd"]) for t in events),default=D(0))),
        "maximum_marked_intrabar_event_loss_usd":str(max((D(t["worst_hourly_extreme_loss_usd"]) for t in events),default=D(0))),
        "stop_events":sum(t["execution"]=="conservative_h1_extreme_stop" for t in events),
        "events":events,
        "portfolio_equity_or_drawdown_computed":False,
        "trades_after_original_permanent_halt_are_NOT_authorized":True,
    }


def run(books):
    signals,counts=candidate_stream(books)
    runs=[summarize_one(books,signals,slip,opposite=opposite)
          for slip in SLIPPAGES for opposite in (False,True)]
    return {
        "classification":"UNFUNDED_SIGNAL_ONLY_OVERLAPPING_CENSORED_ACCOUNT_DIAGNOSTIC",
        "source":"already-opened 2017–20 EV attributed H1 development BID_ASK OHLC",
        "hypothesis":"H1_PRIOR_12H_FAILED_AUCTION_V1 unchanged",
        "original_shared_account_verdict":"NO_GO_ALL_SIX_LOSE_HALT_IN_2017",
        "original_portfolio_risk_controls_relaxed":False,
        "portfolio_risk_simulated":False,
        "yearly_event_units_are_NOT_independent":True,
        "new_alpha_evidence":False,
        "data_snooping_warning":"This same strategy and development data have already been used; apparent successes cannot be promoted and must not justify retuning",
        "candidate_signals_per_symbol":counts,
        "signals_total":len(signals),
        "scenarios":runs,
        "funded_deployment":"NO_GO",
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ev-bundle",type=Path,required=True)
    p.add_argument("--bundle-sha256",required=True)
    p.add_argument("--confirm-ev-utc-schema",action="store_true")
    a=p.parse_args()
    if not a.confirm_ev_utc_schema:
        raise SystemExit("EV historical UTC schema verification explicitly required")
    books, member_hashes=parse_ev_bundle(a.ev_bundle,a.bundle_sha256)
    report=run(books)
    report["source_zip_sha256"]=a.bundle_sha256.lower()
    report["member_sha256"]=member_hashes
    print(json.dumps(report,indent=2))


if __name__=="__main__":
    main()
