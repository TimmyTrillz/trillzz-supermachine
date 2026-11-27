"""Replay Phase 1 from rolling and fixed non-overlapping historical starts."""
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from datetime import date
import gzip
import hashlib
import json
import math

import numpy as np

from collect import HERE, ROOT, START, END, PROFILES, screen

MODES=("base","stress")
RISKS=(12.5,25.)
SPLITS={"XAUUSD":"2026-02-01","USTEC":"2025-01-01","US500":"2025-01-01"}
HORIZON=180


def lots_for(row, budget, minimum):
    limit=min(budget/row["risk"],1250/row["margin_per_lot"])
    lots=max(0.,math.floor(limit*100+1e-9)/100)
    return lots if lots+1e-9>=minimum else 0.


def statistics(rows, risk, minimum):
    equity,peak,dd=0.,0.,0.
    pnl=[]
    fees=0.
    for r in rows:
        lot=lots_for(r,risk,minimum)
        if not lot:
            continue
        dd=max(dd,peak-equity-r["low"]*lot)
        net=r["pnl"]*lot
        pnl.append(net)
        fees+=r["fee"]*lot
        equity+=net
        peak=max(peak,equity)
    gains=sorted(p for p in pnl if p>0)
    losses=-sum(p for p in pnl if p<0)
    return dict(trades=len(pnl),net=round(equity,2),expectancy=round(equity/len(pnl),4) if pnl else None,
                pf=round(sum(gains)/losses,4) if losses else None,after_top5=round(equity-sum(gains[-5:]),2),
                drawdown=round(dd,2),fees=round(fees,2))


def replay(rows, calendar, risk, minimum, idle):
    ix={d.isoformat():i for i,d in enumerate(calendar)}
    events=[(ix[r["date"]],r) for r in rows if r["date"] in ix]
    positions=[i for i,_ in events]
    ordinals=[d.toordinal() for d in calendar]
    statuses=Counter()
    peak=0.
    hits,fixed=[],[]
    breaches=0
    for start in range(len(calendar)-HORIZON+1):
        last,stop,bal,ndays=start,start+HORIZON,5000.,0
        gross,quick=0.,0.
        reason="unfinished"
        for offset in range(bisect_left(positions,start),len(positions)):
            i,row=events[offset]
            if i>=stop:
                break
            if ordinals[i]-ordinals[last]>=idle:
                reason="inactivity"
                break
            lot=lots_for(row,min(risk,bal-4700-.01),minimum)
            if not lot:
                continue
            low=row["low"]*lot
            if bal+low<=4600 or low<=-200:
                breaches+=1
                reason="hard_breach"
                break
            if bal+low<=4700 or low<=-75:
                reason="internal_stop"
                break
            result=row["pnl"]*lot
            bal+=result
            peak=max(peak,bal-5000)
            last=i
            ndays+=int(abs(result)>1e-9)
            if result>0:
                gross+=result
                if row["quick"]:
                    quick+=result
            if bal>=5400 and ndays>=2 and quick<.30*gross:
                reason="pass"
                hits.append(dict(start=str(calendar[start]),finish=str(calendar[i]),profit=round(bal-5000,2),
                                 elapsed=i-start+1))
                break
        if reason=="unfinished" and ordinals[stop-1]-ordinals[last]>=idle:
            reason="inactivity"
        statuses[reason]+=1
        if start%HORIZON==0:
            fixed.append(dict(start=str(calendar[start]),end=str(calendar[stop-1]),status=reason,
                              **({k:v for k,v in hits[-1].items() if k!="start"} if reason=="pass" else {})))
    picked=[]
    for h in sorted(hits,key=lambda r:(r["finish"],r["start"])):
        if not picked or picked[-1]["finish"]<h["start"]:
            picked.append(h)
    return dict(starts=statuses.total(),passes=len(hits),statuses=dict(statuses),peak=round(peak,2),
                hard_breaches=breaches,fixed_windows=fixed,fixed_passes=sum(r["status"]=="pass" for r in fixed),
                retrospectively_selected_disjoint_hits=picked)


def raw_ledger():
    groups=defaultdict(list)
    days=set()
    with gzip.open(HERE/"TRADE-LEDGER.jsonl.gz","rt",encoding="utf-8") as f:
        for r in map(json.loads,f):
            key=(r["id"],r["mode"],r["date"])
            assert key not in days and r["date"]<str(END)
            days.add(key)
            groups[r["id"],r["mode"]].append(r)
    return groups


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    groups=raw_ledger()
    results=[]
    for name,(symbol,_,__) in PROFILES.items():
        minutes=list(screen.days(START[symbol],END))
        min_lots=(.01,) if symbol=="XAUUSD" else (.01,.10)
        for risk in RISKS:
            for minimum in min_lots:
                stats,sims={},{}
                for mode in MODES:
                    rows=groups[name,mode]
                    first=[r for r in rows if r["date"]<SPLITS[symbol]]
                    second=[r for r in rows if r["date"]>=SPLITS[symbol]]
                    stats[mode]=dict(all=statistics(rows,risk,minimum),
                        first=statistics(first,risk,minimum),second=statistics(second,risk,minimum))
                    sims[mode]=replay(rows,minutes,risk,minimum,60)
                qualifies=(sims["stress"]["fixed_passes"]>=2 and
                    stats["stress"]["all"]["after_top5"]>0 and
                    all(row["all"]["trades"]>=100 and min(row[k]["trades"] for k in ("first","second"))>=35
                        and all(row[k]["net"]>0 for k in ("first","second")) for row in stats.values()))
                alternate={mode:replay(groups[name,mode],minutes,risk,minimum,30) for mode in MODES}
                results.append(dict(setup=name,symbol=symbol,risk=risk,minimum_lot=minimum,stats=stats,
                                    paths=sims,alternate_30_day=alternate,qualifies=qualifies))
    files=[HERE/x for x in ("PROTOCOL.md","collect.py","score.py","tkc.py","SOURCES.json","TRADE-LEDGER.jsonl.gz")]
    files+= [ROOT/"cash-open-study/nyse-closures.csv",ROOT/"artifacts/stellar-news.csv"]
    output=dict(evidence_hashes={f.name:sha(f) for f in files},results=results)
    (HERE/"RESULTS.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
    with (HERE/"SCORECARD.csv").open("w",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(["setup","symbol","risk USD","minimum lot","base trades","stress trades","base net USD",
                    "stress net USD","stress first net USD","stress second net USD","base peak USD","stress peak USD",
                    "base rolling passes","stress rolling passes","base fixed passes","stress fixed passes",
                    "fixed windows","stress hard breaches","repeatability qualification"])
        for r in results:
            base,stress=r["paths"]["base"],r["paths"]["stress"]
            a,b=r["stats"]["base"],r["stats"]["stress"]
            w.writerow([r["setup"],r["symbol"],r["risk"],r["minimum_lot"],a["all"]["trades"],
                        b["all"]["trades"],a["all"]["net"],b["all"]["net"],b["first"]["net"],b["second"]["net"],
                        base["peak"],stress["peak"],base["passes"],stress["passes"],base["fixed_passes"],
                        stress["fixed_passes"],len(stress["fixed_windows"]),stress["hard_breaches"],r["qualifies"]])
    print(len(results),"setup / risk / minimum-lot rows",sum(r["qualifies"] for r in results),"qualifiers")


if __name__=="__main__":
    main()
