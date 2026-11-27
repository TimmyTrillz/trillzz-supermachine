"""Collect the frozen event/control candidates and all quote-based horizon outcomes."""
import argparse
import csv
import sys
from datetime import date, datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path

import MetaTrader5 as mt5
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT/"v4"))
from replay_ticks import epoch_ms, london_stamp, read_events, server_clock

START,END=date(2023,1,2),date(2026,11,1)
HORIZONS=(15,30,60)
SCENARIOS={"baseline":12,"stress":8}
SLOTS={minute:session for session,start,end in (("morning",525,630),("overlap",840,960))
       for minute in range(start,end+1,15)}
UTC=timezone.utc
FIELDS=("day","quarter","london_minute","session","direction","kind","width_points",
        "break_points","body_points","signal_range_points","scenario","entry_server_ms",
        "entry_bid_points","entry_ask_points","entry_spread_pips","horizon",
        "exit_server_ms","exit_bid_points","exit_ask_points","mid_pips","executable_pips",
        "commission_pips","execution_stress_pips","net_pips","mfe_pips","mae_pips")


def validate_inputs():
    pins=dict(line.split()[::-1] for line in (HERE/"frozen-inputs.sha256").read_text().splitlines())
    for path in (HERE/"PROTOCOL.md",ROOT/"v4/replay_ticks.py",ROOT/"artifacts/stellar-news.csv"):
        if sha256(path.read_bytes()).hexdigest()!=pins[path.name].lower():
            raise RuntimeError(f"Frozen input changed: {path}")


def classify(records):
    previous,signal=records[:4],records[-1]
    top,bottom=max(item[1] for item in previous),min(item[2] for item in previous)
    width=top-bottom
    opened,high,low,settled=signal
    body=abs(settled-opened)
    candle_range=high-low
    if not 80<=width<=350 or not 50<=body<=180 or body*10<7*candle_range:
        return None
    if settled>opened and settled>=top+10:
        direction,overshoot=-1,settled-top
    elif settled<opened and settled<=bottom-10:
        direction,overshoot=1,bottom-settled
    else:
        return None
    return direction,"event" if body>=100 else "control",width,overshoot,body,candle_range


def quotes_for_horizons(times,bid,ask,entry,direction,scenario):
    target=times[entry]+np.array(HORIZONS)*60000
    exits=np.searchsorted(times,target)
    if any(exits>=len(times)) or any(times[exits]-target>5000):
        return None
    spread=(ask[entry]-bid[entry])/10
    slip=1+spread/2 if scenario=="stress" else 0
    buy=direction==1
    fill=ask[entry] if buy else bid[entry]
    liquidation=(bid if buy else ask)
    path=direction*(liquidation[entry:exits[-1]+1]-fill)/10
    result=[]
    for horizon,exit_index in zip(HORIZONS,exits):
        move=direction*(liquidation[exit_index]-fill)/10
        mid=direction*(bid[exit_index]+ask[exit_index]-bid[entry]-ask[entry])/20
        excursion=path[:exit_index-entry+1]
        result.append({"horizon":horizon,"exit_server_ms":int(times[exit_index]),
                       "exit_bid_points":int(bid[exit_index]),"exit_ask_points":int(ask[exit_index]),
                       "mid_pips":round(mid,4),"executable_pips":round(move,4),
                       "commission_pips":1.4,"execution_stress_pips":round(slip,4),
                       "net_pips":round(move-1.4-slip,4),"mfe_pips":max(0.0,float(max(excursion))),
                       "mae_pips":max(0.0,-float(min(excursion)))})
    return result


def candidates(day,times,bid,ask,coverage,output,counters):
    boundaries=server_clock(day,450)+np.arange(35)*900000
    edges=np.searchsorted(times,boundaries)
    bars={450+15*i:(int(bid[l]),int(bid[l:r].max()),int(bid[l:r].min()),int(bid[r-1]))
          for i,(l,r) in enumerate(zip(edges,edges[1:])) if r>l}
    cov_start,cov_end,events=coverage
    offset=server_clock(day,450)-epoch_ms(london_stamp(day,450))
    spread=ask-bid
    for minute,session in SLOTS.items():
        recent=[bars.get(key) for key in range(minute-75,minute,15)]
        if any(bar is None for bar in recent):
            continue
        signal=classify(recent)
        if signal is None:
            continue
        direction,kind,width,overshoot,body,candle_range=signal
        counters[f"technical_{kind}"]=counters.get(f"technical_{kind}",0)+1
        boundary=server_clock(day,minute)
        start=boundary-offset-900000
        end=boundary-offset+4535000
        if start<cov_start or end>cov_end or np.searchsorted(events,start)<np.searchsorted(events,end,side="right"):
            continue
        left,right=np.searchsorted(times,[boundary,boundary+30000])
        for scenario,limit in SCENARIOS.items():
            possible=np.flatnonzero(spread[left:right]<=limit)
            if not len(possible):
                continue
            entry=left+int(possible[0])
            results=quotes_for_horizons(times,bid,ask,entry,direction,scenario)
            if results is None:
                key=f"missing_horizon_{scenario}_{kind}"
                counters[key]=counters.get(key,0)+1
                continue
            record={"day":str(day),"quarter":f"{day.year}-Q{(day.month-1)//3+1}","london_minute":minute,
                    "session":session,"direction":direction,"kind":kind,"width_points":width,
                    "break_points":overshoot,"body_points":body,"signal_range_points":candle_range,
                    "scenario":scenario,"entry_server_ms":int(times[entry]),"entry_bid_points":int(bid[entry]),
                    "entry_ask_points":int(ask[entry]),"entry_spread_pips":(ask[entry]-bid[entry])/10}
            output.writerows({**record,**row} for row in results)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--terminal",default="C:/Program Files/MetaTrader 5/terminal64.exe")
    parser.add_argument("--output",type=Path,default=HERE/"artifacts/candidates.csv")
    args=parser.parse_args()
    validate_inputs()
    coverage=read_events(ROOT/"artifacts/stellar-news.csv")
    if not mt5.initialize(args.terminal,timeout=30000):
        raise RuntimeError(mt5.last_error())
    seen=total=0
    empty=[]
    counters={}
    try:
        symbol=mt5.symbol_info("EURUSD")
        if symbol is None or symbol.digits!=5 or symbol.trade_contract_size!=100000:
            raise RuntimeError("Unexpected EUR/USD contract")
        with args.output.open("w",encoding="utf-8",newline="") as stream:
            output=csv.DictWriter(stream,fieldnames=FIELDS)
            output.writeheader()
            for days in range((END-START).days):
                day=START+timedelta(days=days)
                if day.weekday()>=5:
                    continue
                start,end=(datetime.fromtimestamp(server_clock(day,x)//1000,UTC) for x in (450,1022))
                ticks=mt5.copy_ticks_range("EURUSD",start,end,mt5.COPY_TICKS_ALL)
                if ticks is None:
                    raise RuntimeError(f"Tick read failed on {day}: {mt5.last_error()}")
                keep=(ticks["bid"]>0)&(ticks["ask"]>=ticks["bid"])
                times=ticks["time_msc"][keep]
                if not len(times):
                    empty.append(str(day))
                    continue
                if np.any(times[1:]<times[:-1]):
                    raise RuntimeError(f"Unsorted quote times on {day}")
                bid,ask=(np.rint(ticks[key][keep]*100000).astype(np.int32) for key in ("bid","ask"))
                candidates(day,times,bid,ask,coverage,output,counters)
                seen+=1
                total+=len(times)
                if seen%200==0:
                    print(f"{seen} sessions, {total:,} ticks",flush=True)
    finally:
        mt5.shutdown()
    print(f"{seen} sessions, {total:,} ticks, {len(empty)} empty weekdays. {', '.join(empty)}")
    print(counters)


if __name__=="__main__":
    main()
