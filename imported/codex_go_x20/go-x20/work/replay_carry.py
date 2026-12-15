from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
import json
import math

import numpy as np

import carry_cache
from daily_breakout import (
    BEGIN, COHORTS, END, NEW_YORK, OUTPUT, at, bootstrap, digest, endpoints, load_tick_days, utc, weekdays,
)

PAIRS = ("AUDJPY", "GBPJPY")
USDJPY = "USDJPY"
MODES = {
    "spread_and_swap": (0, 0.0, 0.0, True),
    "base": (250, 0.2, 0.07, True),
    "stress": (1000, 0.5, 0.07, True),
    "severe": (1000, 1.0, 0.07, True),
    "stress_no_swap": (1000, 0.5, 0.07, False),
}
UNITS = 1_000
PIP_MICRO_YEN = 10_000
ORDER_WINDOW = 60_000
FRESH = 60_000
RATES_FILE = OUTPUT/"daily-fx-carry-verified-swap.json"


@dataclass(frozen=True)
class Fill:
    stamp: int
    quote_index: int
    micro_yen: int
    usd_bid: int
    usd_ask: int


@dataclass(frozen=True)
class Order:
    day: date
    hour: int
    symbol: str
    side: int
    fills: dict


@dataclass(frozen=True)
class Trade:
    open: Order
    close: Order
    source: dict


def published_rates():
    archive = json.loads(RATES_FILE.read_text())
    return {
        date.fromisoformat(row["date"]): row for row in archive["date_requests"]
        if row.get("same_17ny_close") and all(pair in row["pairs"] for pair in PAIRS)
    }


def choose(day, rates):
    decision = at(day,8,NEW_YORK)
    history = []
    for d, row in rates.items():
        stamp = int(datetime.fromisoformat(row["returned_timestamp"]).timestamp()*1000)
        if stamp < decision and decision-stamp <= 5*86_400_000:
            history.append((stamp,d,row))
    if not history:
        raise ValueError(f"No previously published financing snapshot near {day}")
    _, last_date, snapshot = max(history)
    eligible = []
    for i, symbol in enumerate(PAIRS):
        for side, name in ((1,"long"),(-1,"short")):
            rate = Decimal(snapshot["pairs"][symbol][name+"Rate"])
            if rate > 0:
                eligible.append((rate,-i,side,symbol))
    if not eligible:
        return None, {"funding_date":last_date.isoformat(), "stamp":snapshot["returned_timestamp"]}
    rate,_,side,symbol = max(eligible)
    return (symbol,side), {"funding_date":last_date.isoformat(),
                           "stamp":snapshot["returned_timestamp"], "rate":str(rate)}


def match_order(data, day, hour, symbol, side, preceding=None):
    quotes, fx = data[symbol][day], data[USDJPY][day]
    intended = at(day,hour,NEW_YORK)
    fills = {}
    for mode,(delay,*_) in MODES.items():
        arrival = intended+delay
        if preceding:
            arrival = max(arrival,preceding.fills[mode].stamp)
        i = int(np.searchsorted(quotes.t,arrival))
        if i == len(quotes) or quotes.t[i] > intended+ORDER_WINDOW:
            return None
        stamp = int(quotes.t[i])
        j = int(np.searchsorted(fx.t,stamp,side="right"))-1
        if j < 0 or stamp-fx.t[j] > FRESH:
            return None
        price = int(quotes.ask[i] if side>0 else quotes.bid[i])
        fills[mode] = Fill(stamp,i,price,int(fx.bid[j]),int(fx.ask[j]))
    return Order(day,hour,symbol,side,fills)


def orders(data,rates,days,selector=choose):
    current, decision_source = None,None
    trades, plan, misses = [],[],[]
    for day in days:
        target, source = selector(day,rates)
        current_pair = (current.symbol,current.side) if current else None
        plan.append({"date":day.isoformat(),"target":target,**source})
        if current_pair != target:
            close = (match_order(data,day,8,current.symbol,-current.side) if current else None)
            if current and close is None:
                misses.append({"date":day.isoformat(),"reason":"exit queue, retained position"})
                continue
            opening = match_order(data,day,8,*target,preceding=close) if target else None
            if target and opening is None:
                misses.append({"date":day.isoformat(),"reason":"entry or rotation quote unavailable"})
                continue
            if current:
                trades.append(Trade(current,close,decision_source))
            current,decision_source=opening,source
    if current:
        close = match_order(data,days[-1],16,current.symbol,-current.side)
        if close is None:
            raise ValueError(f"Mandatory close missing on {days[-1]}")
        trades.append(Trade(current,close,decision_source))
    return trades,plan,misses


def converted(yen_micro, fx_bid, fx_ask):
    return yen_micro*UNITS/np.where(yen_micro>=0,fx_ask,fx_bid)


def with_prefix(t, values, prior, field, begin):
    if prior is not None and len(prior) and 0 < begin - prior.t[-1] <= FRESH:
        return np.r_[prior.t[-1],t],np.r_[getattr(prior,field)[-1],values]
    return t,values


def paired_values(events, changes, timestamps, fx_bid, fx_ask):
    if not len(timestamps):
        return np.zeros(len(events),dtype=bool),np.empty(0)
    latest = np.searchsorted(timestamps,events,side="right")-1
    valid = (latest>=0) & (events-timestamps[np.maximum(latest,0)]<=FRESH)
    indices = latest[valid]
    return valid,converted(changes[valid],fx_bid[indices],fx_ask[indices])


def matched_marks(quotes, fx, prior_quotes, prior_fx, left, right, begin, end, dollar_side, adjusted_entry):
    qtime = quotes.t[left:right]
    field = "bid" if dollar_side>0 else "ask"
    liquidation = getattr(quotes,field)[left:right]
    qt, qv = with_prefix(qtime,liquidation,prior_quotes,field,begin)
    ft, fb = with_prefix(fx.t,fx.bid,prior_fx,"bid",begin)
    _, fa = with_prefix(fx.t,fx.ask,prior_fx,"ask",begin)
    f0 = int(np.searchsorted(fx.t,begin))
    f1 = int(np.searchsorted(fx.t,end,side="right"))
    ftime = fx.t[f0:f1]
    # Pair events use original recorded order at ties. USD/JPY marks at the
    # same millisecond use the latest observed held-pair quote in that segment.
    valid_pair,a = paired_values(qtime,(liquidation-adjusted_entry)*dollar_side,ft,fb,fa)
    valid_fx = np.zeros(len(ftime),dtype=bool)
    b = np.empty(0)
    if len(qt):
        pair_for_fx = np.searchsorted(qt,ftime,side="right")-1
        valid_fx = (pair_for_fx>=0) & (ftime-qt[np.maximum(pair_for_fx,0)]<=FRESH)
        b = converted((qv[pair_for_fx[valid_fx]]-adjusted_entry)*dollar_side,
                      fx.bid[f0:f1][valid_fx],fx.ask[f0:f1][valid_fx])
    combined = np.r_[qtime[valid_pair],ftime[valid_fx]]
    values = np.r_[a,b]
    ix = np.argsort(combined,kind="stable")
    return combined[ix],values[ix],len(qtime)+len(ftime)-len(values)


def posted_swap(rates,day,symbol,side):
    if day not in rates:
        raise ValueError(f"No verified OANDA close for held {symbol} on {day}")
    pub = rates[day]
    row = pub["pairs"][symbol]
    label = "long" if side>0 else "short"
    credit = float(Decimal(row[label+"Charge"])*Decimal(UNITS)/Decimal(row["units"]))
    return credit, {
        "date":day.isoformat(),"published_close":pub["returned_timestamp"],"published_days":row["days"],
        "annualized_rate":row[label+"Rate"],"usd_per_100000_base":row[label+"Charge"],
        "usd_for_position":credit,"source_hash":pub["sha256"]
    }


def valuation_marks(*args):
    stamps,cash,skipped = matched_marks(*args)
    gap = int(np.diff(stamps).max()) if len(stamps)>1 else 0
    return cash,gap,skipped


def trace(data,rates,trade,mode,days,mark_path=valuation_marks):
    a,b = trade.open,trade.close
    entry,exit = a.fills[mode],b.fills[mode]
    side = a.side
    _,slip,fee,apply = MODES[mode]
    entry_price = entry.micro_yen+side*slip*PIP_MICRO_YEN
    exit_price = exit.micro_yen-side*slip*PIP_MICRO_YEN
    spot = float(converted((exit_price-entry_price)*side,exit.usd_bid,exit.usd_ask))
    accrued, previous = 0.0, -fee
    blocks,rollovers,gaps = {},[],[]
    count, skipped = 0,0
    for index,day in enumerate(days):
        if day<a.day:continue
        if day>b.day:break
        q,fx = data[a.symbol][day],data[USDJPY][day]
        low = entry.quote_index if day==a.day else 0
        high = exit.quote_index+1 if day==b.day else len(q)
        begin,end = endpoints(day)
        prior_day = days[index-1] if day!=a.day else None
        prior_q = data[a.symbol].get(prior_day)
        prior_fx = data[USDJPY].get(prior_day)
        mark_start = entry.stamp if day==a.day else begin
        mark_end = exit.stamp if day==b.day else end-1
        cash,max_gap,excluded = mark_path(q,fx,prior_q,prior_fx,low,high,
                                         mark_start,mark_end,side,entry_price)
        count += len(cash)
        skipped += excluded
        if len(cash):
            curve = cash+accrued-fee
            if max_gap>3_600_000:gaps.append([day.isoformat(),max_gap])
            previous = float(curve[-1])
        else:
            curve = np.array([previous])
            gaps.append([day.isoformat(),"no matched valuation quotes"])
        if day==b.day:
            curve = np.r_[curve,spot+accrued-fee]
        else:
            credit, funding = posted_swap(rates,day,a.symbol,side)
            rollovers.append(funding)
            if apply:
                accrued += credit
                curve = np.r_[curve,previous+credit]
        previous = float(curve[-1])
        blocks[day] = {
            "closing": day==b.day,"low":float(curve.min()),"high":float(curve.max()),
            "last":previous,"local_drawdown":float((np.maximum.accumulate(curve)-curve).max()),
        }
    assert math.isclose(previous,spot+accrued-fee,abs_tol=1e-10)
    return blocks,{
        "entry_utc":utc(entry.stamp),"exit_utc":utc(exit.stamp),
        "entry_quote":entry.micro_yen/1e6,"exit_quote":exit.micro_yen/1e6,
        "exit_usdjpy_bid":exit.usd_bid/1e6,"exit_usdjpy_ask":exit.usd_ask/1e6,
        "spot_after_spread_and_slippage_usd":spot,"commission_usd":fee,"financing_usd":accrued,
        "net_usd":previous,"valuation_marks":count,"unmatched_valuation_events":skipped,
        "held_day_gaps":gaps,"swap_entries":rollovers,
    }


def summarize(data,rates,trades,days,mode,trace_trade=trace):
    segments = defaultdict(list)
    ledger = []
    for trade in trades:
        blocks, detail = trace_trade(data,rates,trade,mode,days)
        ledger.append(detail)
        for d,p in blocks.items():
            segments[d].append(p)
    settled=previous=path_peak=dd=worst=0.0
    daily={}
    for day in days:
        value=settled
        floor=previous
        for p in segments[day]:
            f = settled+p["low"]
            floor = min(floor,f)
            dd=max(dd,path_peak-f,p["local_drawdown"])
            path_peak=max(path_peak,settled+p["high"])
            value=settled+p["last"]
            if p["closing"]:
                settled=value
        worst=max(worst,previous-floor)
        daily[day.isoformat()]={"equity_usd":value,"change_usd":value-previous,
                               "path_peak_usd":path_peak,"low_usd":floor}
        previous=value
    return {
        "net_usd":settled,"max_drawdown_usd":dd,"worst_risk_day_loss_usd":worst,
        "financing_usd":sum(x["financing_usd"] for x in ledger),
        "spot_after_spread_and_slippage_usd":sum(x["spot_after_spread_and_slippage_usd"] for x in ledger),
        "commission_usd":sum(x["commission_usd"] for x in ledger),
        "daily":daily,
    },ledger


def combine(cohorts, modes=MODES):
    totals={}
    for mode in modes:
        a,b = [part["models"][mode] for part in cohorts.values()]
        all_daily=list(a["daily"].values())+list(b["daily"].values())
        peak=max(p["path_peak_usd"] for p in a["daily"].values())
        offset=a["net_usd"]
        cross=peak-offset-min(p["low_usd"] for p in b["daily"].values())
        totals[mode] = {
            k:a[k]+b[k] for k in ("net_usd","financing_usd","commission_usd","spot_after_spread_and_slippage_usd")
        } | {"max_drawdown_usd":max(a["max_drawdown_usd"],b["max_drawdown_usd"],cross),
             "worst_risk_day_loss_usd":max(a["worst_risk_day_loss_usd"],b["worst_risk_day_loss_usd"]),
             "bootstrap_daily_mean_ci95_usd":bootstrap([p["change_usd"] for p in all_daily])}
    return totals


def main():
    rates = published_rates()
    dates = list(weekdays(BEGIN,END))
    data, provenance = {},{}
    for s in (*PAIRS,USDJPY):
        data[s],provenance[s] = load_tick_days(s, dates,carry_cache.MONTHS,carry_cache.read)
    cohorts={}
    for key,(begin,end) in COHORTS.items():
        days=list(weekdays(begin,end))
        trades,steps,misses=orders(data,rates,days)
        ledger=[{"symbol":t.open.symbol,"side":t.open.side,
                 "entry_day":t.open.day.isoformat(),"exit_day":t.close.day.isoformat(),
                 "exit_hour_ny":t.close.hour,"entry_decision_rate":t.source,"models":{}}
                for t in trades]
        models={}
        for mode in MODES:
            models[mode],outputs = summarize(data,rates,trades,days,mode)
            for saved,new in zip(ledger,outputs):
                saved["models"][mode]=new
        targets = Counter(x["target"][0] if x["target"] else "cash" for x in steps)
        exposures=Counter()
        for trade in ledger:
            exposures[trade["symbol"]] += len(trade["models"]["stress"]["swap_entries"])
        cohorts[key]={"ledger":ledger,"trade_count":len(trades),"target_days":targets,
                      "exposure_rollovers":exposures,"decisions":steps,"missed_intents":misses,
                      "models":models}
        print(key, len(trades), dict(targets), [(k,round(m["net_usd"],4)) for k,m in models.items()],flush=True)
    full=combine(cohorts)
    gates={
        "base_and_stress_positive_each_block":all(
            c["models"][m]["net_usd"]>0 for c in cohorts.values() for m in ("base","stress")),
        "stressed_drawdown_at_most_30_usd":full["stress"]["max_drawdown_usd"]<=30,
        "positive_stress_lower_confidence_bound":full["stress"]["bootstrap_daily_mean_ci95_usd"][0]>0,
    }
    report={"spec_sha256":digest(OUTPUT/"daily-fx-carry-spec.txt"),
            "financing_archive_sha256":digest(RATES_FILE),"models":MODES,
            "quote_archive_provenance":provenance,"cohorts":cohorts,"full":full,
            "gates":gates,"passes":all(gates.values())}
    (OUTPUT/"daily-fx-carry-results.json").write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
    print(full,gates,flush=True)


if __name__=="__main__":
    main()

