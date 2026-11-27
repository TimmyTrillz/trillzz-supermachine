import argparse
import csv
import sys
from collections import Counter
from datetime import date,datetime,timedelta,timezone
from hashlib import sha256
from pathlib import Path

import MetaTrader5 as mt5
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/"v4"))
from replay_ticks import NEW_YORK,read_events

START,END=date(2023,1,2),date(2026,11,1)
UTC=timezone.utc
PRICE_FIELDS=("side","early_pips","entry_ms","entry_bid","entry_ask","entry_spread_pips",
              "exit_ms","exit_bid","exit_ask","signed_mid_pips","executable_pips","fee_pips",
              "stress_pips","net_pips","mfe_pips","mae_pips")
SCENARIOS={"baseline":12,"stress":8}


def validate():
    pins=dict(r.split()[::-1] for r in (HERE/"frozen-inputs.sha256").read_text().splitlines())
    for path in (HERE/"PROTOCOL.md",HERE/"bls-releases.csv",ROOT/"v4/replay_ticks.py",
                 ROOT/"artifacts/stellar-news.csv"):
        if sha256(path.read_bytes()).hexdigest()!=pins[path.name].lower():
            raise ValueError(f"Frozen input changed: {path}")


def verified_releases():
    with (HERE/"bls-releases.csv").open(newline="",encoding="ascii") as stream:
        rows=list(csv.DictReader(stream))
    release_days={date.fromisoformat(row["publication_date_et"]) for row in rows}
    if len(release_days)!=len(rows) or not all(START<=d<END and d.weekday()<5 for d in release_days):
        raise ValueError("Duplicate or out-of-window release")
    if any(row["publication_time_et"]!="08:30" for row in rows):
        raise ValueError("Unexpected publication time")
    return release_days


def utc_anchor(day):
    moment=datetime(day.year,day.month,day.day,8,30,tzinfo=NEW_YORK)
    return int(moment.timestamp())*1000,(3 if moment.dst() else 2)*3600000


def news_eligibility(utc,is_release,coverage):
    first,last,event_times=coverage
    left,right=utc-900000,utc+3636000
    if left<first or right>last:
        return "calendar_uncovered"
    indices=np.searchsorted(event_times,[left,right+1])
    events=event_times[indices[0]:indices[1]]
    if is_release:
        events=events[abs(events-utc)>60000]
    return "other_news" if len(events) else "eligible"


def direction(times,bid,ask,anchor):
    indices=np.searchsorted(times,[anchor-1000,anchor+300000],side="right")-1
    if any(indices<0) or times[indices[0]]<anchor-11000 or times[indices[1]]<anchor+290000:
        return None,None
    early=float((bid[indices[1]]+ask[indices[1]]-bid[indices[0]]-ask[indices[0]])/20)
    return (1 if early>=5 else -1 if early<=-5 else 0),early


def outcome(times,bid,ask,anchor,side,scenario):
    left,right=np.searchsorted(times,[anchor+901000,anchor+931000])
    passing=np.flatnonzero(ask[left:right]-bid[left:right]<=SCENARIOS[scenario])
    if not len(passing):
        return {"status":"entry_not_available"}
    entry=left+int(passing[0])
    deadline=times[entry]+1800000
    stop=int(np.searchsorted(times,deadline))
    if stop==len(times) or times[stop]>deadline+5000:
        return {"status":"exit_not_available"}
    spread=float((ask[entry]-bid[entry])/10)
    stress=1+spread/2 if scenario=="stress" else 0.0
    fill=ask[entry] if side==1 else bid[entry]
    liquidate=bid if side==1 else ask
    path=side*(liquidate[entry:stop+1]-fill)/10
    gross=float(path[-1])
    mid=float(side*(bid[stop]+ask[stop]-bid[entry]-ask[entry])/20)
    return {"status":"eligible","entry_ms":int(times[entry]),"entry_bid":int(bid[entry]),"entry_ask":int(ask[entry]),
            "entry_spread_pips":spread,"exit_ms":int(times[stop]),"exit_bid":int(bid[stop]),"exit_ask":int(ask[stop]),
            "signed_mid_pips":mid,"executable_pips":gross,"fee_pips":1.4,"stress_pips":round(stress,4),
            "net_pips":round(gross-1.4-stress,4),"mfe_pips":max(0.0,float(path.max())),
            "mae_pips":max(0.0,-float(path.min()))}


def records(day,is_release,coverage):
    utc,offset=utc_anchor(day)
    anchor=utc+offset
    result={"status":news_eligibility(utc,is_release,coverage)}
    side,early=None,None
    if result["status"]=="eligible":
        first,last=(datetime.fromtimestamp((anchor+d)/1000,UTC) for d in (-20000,2760000))
        ticks=mt5.copy_ticks_range("EURUSD",first,last,mt5.COPY_TICKS_ALL)
        if ticks is None:
            raise RuntimeError(f"Native tick read failed on {day}: {mt5.last_error()}")
        valid=(ticks["bid"]>0)&(ticks["ask"]>=ticks["bid"])
        times=ticks["time_msc"][valid]
        if np.any(times[1:]<times[:-1]):
            raise RuntimeError(f"Unsorted quote times on {day}")
        bid,ask=(np.rint(ticks[key][valid]*100000).astype(np.int32) for key in ("bid","ask"))
        side,early=direction(times,bid,ask,anchor)
    base={"date":day.isoformat(),"kind":"release" if is_release else "control",
          "quarter":f"{day.year}-Q{(day.month-1)//3+1}","weekday":day.weekday(),
          "anchor_utc":datetime.fromtimestamp(utc/1000,UTC).isoformat(),
          "side":side,"early_pips":early}
    for scenario in SCENARIOS:
        if result["status"]!="eligible":
            row=result
        elif side is None:
            row={"status":"direction_quote_missing"}
        elif side==0:
            row={"status":"direction_below_five_pips"}
        else:
            row=outcome(times,bid,ask,anchor,side,scenario)
        yield {**base,"scenario":scenario,**row}


def main():
    parser=argparse.ArgumentParser(description="Read the frozen Employment Situation study through native MT5 history.")
    parser.add_argument("--terminal",default="C:/Program Files/MetaTrader 5/terminal64.exe")
    args=parser.parse_args()
    validate()
    dates=verified_releases()
    cover=read_events(ROOT/"artifacts/stellar-news.csv")
    print(f"{len(dates)} verified releases; {len(dates)*365.2425/(END-START).days:.2f} yearly before screening",flush=True)
    if not mt5.initialize(args.terminal,timeout=30000):
        raise RuntimeError(mt5.last_error())
    try:
        symbol=mt5.symbol_info("EURUSD")
        if symbol is None or symbol.digits!=5 or symbol.trade_contract_size!=100000:
            raise RuntimeError("Feed doesn't match the EUR/USD contract")
        counts=Counter()
        with (HERE/"artifacts/observations.csv").open("w",encoding="utf-8",newline="") as f:
            w=csv.DictWriter(f,fieldnames=("date","kind","quarter","weekday","anchor_utc","scenario","status",*PRICE_FIELDS))
            w.writeheader()
            for n in range((END-START).days):
                day=START+timedelta(days=n)
                if day.weekday()>=5:
                    continue
                for row in records(day,day in dates,cover):
                    w.writerow(row)
                    counts[(row["kind"],row["scenario"],row["status"])]+=1
        for key,value in sorted(counts.items()):
            print(*key,value)
    finally:
        mt5.shutdown()


if __name__=="__main__":
    main()
