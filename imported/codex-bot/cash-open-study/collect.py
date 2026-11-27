"""Run the frozen cash-open preflight or read the frozen forward quote windows."""
import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timezone
from hashlib import sha256
from pathlib import Path

import MetaTrader5 as mt5
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
ART=HERE/"artifacts"
sys.path.insert(0,str(ROOT/"v4"))
from replay_ticks import NEW_YORK, read_events

END="2026-11-01"
START="2023-01-02"
LIMITS={"baseline":12,"stress":8}
UTC=timezone.utc
PRE_FIELDS=("date","quarter","weekday","slot","scenario","status","move_points2","direction",
            "entry_ms","entry_bid","entry_ask")
PAIR_FIELDS=("scenario","event_date","control_date","quarter","move_gap_pips")
OUT_FIELDS=(*PRE_FIELDS,"exit_ms","exit_bid","exit_ask","signed_mid_pips","gross_pips","net_pips",
            "fee_pips","stress_pips","mfe_pips","mae_pips")


def checksum(path):
    return sha256(path.read_bytes()).hexdigest()


def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as stream:
        return list(csv.DictReader(stream))


def save_csv(path,fields,rows):
    with path.open("w",encoding="utf-8",newline="") as stream:
        w=csv.DictWriter(stream,fieldnames=fields)
        w.writeheader()
        w.writerows(rows)


def verify_frozen():
    paths=(HERE/"PROTOCOL.md",HERE/"nyse-closures.csv",ART/"calendar-opportunities.csv",
           ROOT/"v4/replay_ticks.py",ROOT/"artifacts/stellar-news.csv")
    pins=dict(line.split()[::-1] for line in (HERE/"frozen-inputs.sha256").read_text().splitlines())
    for path in paths:
        if checksum(path)!=pins[path.name].lower():
            raise RuntimeError(f"Frozen input changed: {path}")


def tape(start,end):
    ticks=mt5.copy_ticks_range("EURUSD",datetime.fromtimestamp(start/1000,UTC),
                              datetime.fromtimestamp(end/1000,UTC),mt5.COPY_TICKS_ALL)
    if ticks is None:
        raise RuntimeError(f"MT5 tick retrieval failed: {mt5.last_error()}")
    valid=((ticks["bid"]>0)&(ticks["ask"]>=ticks["bid"])
           &(ticks["time_msc"]>=start)&(ticks["time_msc"]<=end))
    times=ticks["time_msc"][valid]
    bid,ask=(np.rint(ticks[key][valid]*100000).astype(np.int32) for key in ("bid","ask"))
    if np.any(times[1:]<times[:-1]):
        raise ValueError("Unsorted broker ticks")
    return times,bid,ask


def preflight_slot(day,slot,coverage):
    initial=datetime(day.year,day.month,day.day,9 if slot=="open" else 10,30,tzinfo=NEW_YORK)
    utc=int(initial.timestamp())*1000
    broker=utc+(3 if initial.dst() else 2)*3600000
    decision=broker+900000
    date_info={"date":str(day),"quarter":f"{day.year}-Q{(day.month-1)//3+1}","weekday":day.weekday(),"slot":slot}
    first,last,events=coverage
    left,right=utc-900000,utc+3635000
    status="eligible"
    if left<first or right>last:
        status="calendar_uncovered"
    elif np.searchsorted(events,left)<np.searchsorted(events,right,side="right"):
        status="high_impact_news"
    if status=="eligible":
        times,bid,ask=tape(broker-10000,decision+30000)
        ix=np.searchsorted(times,[broker,decision])-1
        if any(ix<0) or times[ix[0]]<broker-10000 or times[ix[1]]<decision-10000:
            status="formation_quote_missing"
        else:
            move=int(bid[ix[1]]+ask[ix[1]]-bid[ix[0]]-ask[ix[0]])
            date_info.update(move_points2=move,direction=(1 if move>0 else -1 if move<0 else 0))
            if abs(move)<80:
                status="below_four_pips"
    for scenario,cap in LIMITS.items():
        row={**date_info,"scenario":scenario,"status":status}
        if status=="eligible":
            i,j=np.searchsorted(times,[decision,decision+30000])
            passing=np.flatnonzero(ask[i:j]-bid[i:j]<=cap)
            if len(passing):
                n=i+int(passing[0])
                row.update(entry_ms=int(times[n]),entry_bid=int(bid[n]),entry_ask=int(ask[n]))
            else:
                row["status"]="entry_quote_missing"
        yield row


def pair_preflight(eligible,scenario):
    source=[row for row in eligible if row["scenario"]==scenario]
    control=defaultdict(list)
    for row in source:
        if row["slot"]=="control":
            control[(row["quarter"],row["direction"])].append(row)
    used=set()
    pairs=[]
    for e in source:
        if e["slot"]!="open":
            continue
        rank=lambda c:(abs(abs(c["move_points2"])-abs(e["move_points2"])),c["weekday"]!=e["weekday"],
                       abs((date.fromisoformat(e["date"])-date.fromisoformat(c["date"])).days),c["date"])
        pool=[c for c in control[(e["quarter"],e["direction"])] if c["date"] not in used and rank(c)[0]<=60]
        if pool:
            c=min(pool,key=rank)
            used.add(c["date"])
            pairs.append({"scenario":scenario,"event_date":e["date"],"control_date":c["date"],
                          "quarter":e["quarter"],"move_gap_pips":rank(c)[0]/20})
    return pairs


def preflight():
    dates=[date.fromisoformat(row["date"]) for row in read_csv(ART/"calendar-opportunities.csv")]
    coverage=read_events(ROOT/"artifacts/stellar-news.csv")
    collected=[]
    for day in dates:
        for slot in ("open","control"):
            collected.extend(preflight_slot(day,slot,coverage))
    eligible=[row for row in collected if row["status"]=="eligible"]
    pairs=[pair for scenario in LIMITS for pair in pair_preflight(eligible,scenario)]
    pre,mat=ART/"preflight.csv",ART/"frozen-matches.csv"
    save_csv(pre,PRE_FIELDS,collected)
    save_csv(mat,PAIR_FIELDS,pairs)
    manifest={"hashes":{p.name:checksum(p) for p in (pre,mat)},"calendar_dates":len(dates),"scenarios":{}}
    years=(date.fromisoformat(END)-date.fromisoformat(START)).days/365.2425
    for scenario in LIMITS:
        counts=Counter(row["slot"] for row in eligible if row["scenario"]==scenario)
        n=sum(p["scenario"]==scenario for p in pairs)
        manifest["scenarios"][scenario]={"event_entries":counts["open"],"control_entries":counts["control"],
                                       "pairs":n,"match_rate":n/counts["open"] if counts["open"] else 0,
                                       "annualized_event_entries":counts["open"]/years}
    (ART/"preflight-manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps(manifest,indent=2))


def outcomes():
    manifest=json.loads((ART/"preflight-manifest.json").read_text())
    for name in ("preflight.csv","frozen-matches.csv"):
        if checksum(ART/name)!=manifest["hashes"][name]:
            raise RuntimeError(f"Preflight evidence changed: {name}")
    rows=read_csv(ART/"preflight.csv")
    for row in rows:
        if not START<=row["date"]<END:
            raise RuntimeError("Preflight contains a date outside development")
        if row["status"]!="eligible":
            continue
        side,start=int(row["direction"]),int(row["entry_ms"])
        ib,ia=int(row["entry_bid"]),int(row["entry_ask"])
        horizon=start+1800000
        times,bid,ask=tape(start,horizon+5000)
        exit_ix=int(np.searchsorted(times,horizon))
        if exit_ix>=len(times):
            row["status"]="exit_quote_missing"
            continue
        entry=ia if side==1 else ib
        close_side=bid if side==1 else ask
        path=side*(close_side[:exit_ix+1]-entry)/10
        stress=1+(ia-ib)/20 if row["scenario"]=="stress" else 0.0
        gross=float(path[-1])
        row.update(exit_ms=int(times[exit_ix]),exit_bid=int(bid[exit_ix]),exit_ask=int(ask[exit_ix]),
                   signed_mid_pips=float(side*(bid[exit_ix]+ask[exit_ix]-ib-ia)/20),
                   gross_pips=gross,net_pips=round(gross-1.4-stress,4),fee_pips=1.4,stress_pips=stress,
                   mfe_pips=max(0.0,float(max(path))),mae_pips=max(0.0,-float(min(path))))
    save_csv(ART/"outcomes.csv",OUT_FIELDS,rows)
    print(Counter((row["scenario"],row["slot"],row["status"]) for row in rows))


def main():
    p=argparse.ArgumentParser()
    p.add_argument("stage",choices=("preflight","outcomes"))
    p.add_argument("--terminal",default="C:/Program Files/MetaTrader 5/terminal64.exe")
    args=p.parse_args()
    verify_frozen()
    if not mt5.initialize(args.terminal,timeout=30000):
        raise RuntimeError(mt5.last_error())
    try:
        symbol=mt5.symbol_info("EURUSD")
        if symbol is None or symbol.digits!=5 or symbol.trade_contract_size!=100000:
            raise RuntimeError("Unexpected EUR/USD contract")
        (preflight if args.stage=="preflight" else outcomes)()
    finally:
        mt5.shutdown()


if __name__=="__main__":
    main()
