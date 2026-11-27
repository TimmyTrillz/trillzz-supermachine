"""Frozen Nasdaq opening-range variant with tick and account replays."""
import argparse
from collections import Counter, defaultdict
from datetime import date, timedelta
import gzip
import hashlib
from itertools import groupby
import json
import os
from pathlib import Path
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from collect import ROOT, bars, clock, execute, screen
from score import lots_for
from tkc import tape
sys.path.insert(0,str(HERE.parent/"fresh"))
from replay import marked_pnl

EXIT=870
MODES=("base","stress")
M=60_000
HOLIDAYS_2022={"2022-07-04","2022-09-05","2022-11-24","2022-12-26"}
# Nasdaq cash closure dates for the earlier, independent sample.
HOLIDAYS_2020_2021=set(("2020-01-01","2020-01-20","2020-02-17","2020-04-10","2020-05-25",
                       "2020-07-03","2020-09-07","2020-11-26","2020-12-25",
                       "2021-01-01","2021-01-18","2021-02-15","2021-04-02","2021-05-31",
                       "2021-07-05","2021-09-06","2021-11-25","2021-12-24"))


def first_signal(b):
    opening=b.slice(570,585)
    if opening is None:
        return
    op,high,low,_=opening[0]
    for minute in (600,615,630):
        window=b.slice(minute-120,minute)
        if window is None:
            continue
        o=float(np.median(window[:,1]-window[:,2]))
        if o<=0 or not .5*o<=high-low<=3*o:
            continue
        prior=window[-2,3]
        start,top,bottom,close=window[-1]
        width=top-bottom
        if width<=0:
            continue
        loc=(close-bottom)/width
        body=close-start
        if close>=high+.15*o and close>=op+.65*o and prior<=high+.15*o and loc>=.7 and body>=.45*width:
            return minute,1,o
        if close<=low-.15*o and close<=op-.65*o and prior>=low-.15*o and loc<=.3 and -body>=.45*width:
            return minute,-1,o


def sha(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle,"sha256").hexdigest()


def histdata(path, dates):
    """Convert fixed UTC−05 HistData clocks into the established test wall clock."""
    with ZipFile(path) as z:
        member,=(n for n in z.namelist() if n.lower().endswith(".csv"))
        with z.open(member) as f:
            d=pd.read_csv(f,header=None,names=["stamp","bid","ask"],usecols=(0,1,2),dtype={"stamp":str})
    times=pd.to_datetime(d.pop("stamp"),format="%Y%m%d %H%M%S%f",errors="raise")
    utc=times.to_numpy(dtype="datetime64[ms]").astype(np.int64)+5*60*M
    bid,ask=d["bid"].to_numpy(),d["ask"].to_numpy()
    valid=np.isfinite(bid)&np.isfinite(ask)&(bid>1000.)&(ask>=bid)
    order=np.argsort(utc,kind="stable")
    order=order[valid[order]]
    utc,bid,ask=utc[order],bid[order],ask[order]
    values={}
    for day in dates:
        a,server=clock(day,480)
        end,_=clock(day,EXIT+1)
        j,k=np.searchsorted(utc,[a,end])
        if k>j:
            values[day]=(utc[j:k]+server-a,bid[j:k],ask[j:k])
    return values,dict(file=path.name,member=member,sha256=sha(path),raw_records=len(d),sessions=len(values))


def calendar_for(earlier):
    locations=([HERE/"NEWS-2020-2021.csv"] if earlier else
               [HERE.parent/"fresh/news-2022-h2.csv",ROOT/"artifacts/stellar-news.csv",
                HERE.parent/"fresh/news-2026-11.csv"])
    return [screen.sealed_news(path) for path in locations if path.is_file()]


def allowed_news(day,minute,calendars,*,exit_minute=EXIT):
    a=clock(day,minute)[0]-15*M
    b=clock(day,exit_minute)[0]+15*M
    for events,(start,end) in calendars:
        if start<=a and b<end:
            i=int(np.searchsorted(events,a))
            return "blocked" if i<len(events) and events[i]<=b else "clear"
    return "calendar_unavailable"


def ingest(earlier):
    first,end=(date(2020,1,1),date(2022,1,1)) if earlier else (date(2022,7,1),date(2026,11,27))
    closures=HOLIDAYS_2020_2021 if earlier else HOLIDAYS_2022 | {"2026-11-26"} | {
        row.split(",",1)[0] for row in (ROOT/"cash-open-study/nyse-closures.csv").read_text(encoding="utf-8-sig").splitlines()[1:]}
    days=[d for d in screen.days(first,end) if str(d) not in closures and (not earlier or d.month<=9)]
    calendars=calendar_for(earlier)
    root=(Path(os.environ["APPDATA"])/"MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075"
          /"bases/MetaQuotes-Demo/ticks/USTEC")
    fills,checks,sources=[],[],[]
    quote_count=0
    for (year,month),batch in groupby(days,key=lambda d:(d.year,d.month)):
        dates=list(batch)
        path=(HERE/"histdata"/f"NSXUSD_{year}{month:02}.zip" if earlier else root/f"{year}{month:02}.tkc")
        if not path.is_file():
            sources.append(dict(file=path.name,missing=True))
            checks.extend(dict(date=str(d),status="archive_unavailable") for d in dates)
            continue
        tapes,meta=(histdata(path,dates) if earlier else tape(path,"USTEC",
                     {d:(clock(d,480)[1],clock(d,EXIT+1)[1]) for d in dates}))
        sources.append(meta)
        for day in dates:
            q=tapes.get(day)
            if q is None:
                checks.append(dict(date=str(day),status="no_quotes"))
                continue
            quote_count+=len(q[0])
            b=bars(q,480,day)
            if not any(b.slice(t-120,t) is not None and b.slice(570,585) is not None for t in (600,615,630)):
                checks.append(dict(date=str(day),status="incomplete_signal_bars"))
                continue
            signal=first_signal(b)
            if signal is None:
                checks.append(dict(date=str(day),status="no_setup"))
                continue
            minute,side,o=signal
            state=allowed_news(day,minute,calendars)
            entry=dict(date=str(day),status=state,time=minute,side=side)
            checks.append(entry)
            if state!="clear":
                continue
            entry["modes"]=[]
            for mode in MODES:
                fill=execute("USTEC",q,clock(day,minute)[1],clock(day,EXIT)[1],side,max(18.,1.35*o),mode)
                if fill:
                    fills.append(dict(date=str(day),mode=mode,time=minute,**fill))
                    entry["modes"].append(mode)
        print(year,month,meta["sessions"],"covered days",len(fills),"cumulative model fills",flush=True)
    return days,fills,checks,sources,quote_count


def performance(rows,dates,minimum):
    rows=[r for r in rows if date.fromisoformat(r["date"]) in dates]
    cash,gaps=[],[]
    last=None
    by_year=defaultdict(list)
    for r in rows:
        volume=lots_for(r,50.,minimum)
        if volume:
            today=date.fromisoformat(r["date"])
            if last:
                gaps.append((today-last).days)
            last=today
            amount=r["pnl"]*volume
            cash.append(amount)
            by_year[str(today.year)].append(amount)
    return dict(eligible_fills=len(cash),net=round(sum(cash),2),after_top5=round(sum(cash)-sum(sorted([x for x in cash if x>0])[-5:]),2),
                median_gap=float(np.median(gaps)) if gaps else None,max_gap=max(gaps,default=None),
                gaps_at_least_30=sum(d>=30 for d in gaps),
                years={y:dict(trades=len(v),net=round(sum(v),2)) for y,v in by_year.items()})


def account_runs(rows,days,minimum,*,risk_budget=50.):
    relevant={str(d) for d in days}
    rows=[r for r in rows if r["date"] in relevant]
    fixed=[]
    for i in range(0,len(days)-179,180):
        part=days[i:i+180]
        out=marked_pnl(rows,part,minimum,risk_budget=risk_budget)
        fixed.append(dict(start=str(part[0]),end=str(part[-1]),result=out))
    hits,uncapped=[],[]
    highest=0.
    for i,day in enumerate(days):
        for tracker,end in ((hits,i+180),(uncapped,len(days))):
            if tracker is hits and end>len(days):
                continue
            out=marked_pnl(rows,days[i:end],minimum,risk_budget=risk_budget)
            highest=max(highest,max((t["balance"]-5000 for t in out["trades"]),default=0))
            if out["status"]=="pass":
                tracker.append(dict(start=str(day),finish=out["trades"][-1]["date"],net=out["net"],
                    equity_low=out["lowest_equity"],worst_intraday=out["worst_intraday_pnl"]))
    disjoint=[]
    for row in sorted(uncapped,key=lambda r:(r["finish"],r["start"])):
        if not disjoint or row["start"]>disjoint[-1]["finish"]:
            disjoint.append(row)
    return dict(primary=marked_pnl(rows,days,minimum,risk_budget=risk_budget),fixed=fixed,passes_fixed=sum(w["result"]["status"]=="pass" for w in fixed),
                starts_180=max(0,len(days)-179),rolling_180_passes=len(hits),uncapped_passes=len(uncapped),
                disjoint_uncapped=disjoint,peak=round(highest,2))


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--earlier",action="store_true")
    args=ap.parse_args()
    days,rows,checks,sources,count=ingest(args.earlier)
    segments=(
        {"2020":[d for d in days if d.year==2020],"2021":[d for d in days if d.year==2021]} if args.earlier
        else {"development":[d for d in days if d<date(2026,11,1)],
              "previously_viewed_november":[d for d in days if d>=date(2026,11,1)]})
    metrics={}
    for label,part in segments.items():
        present={date.fromisoformat(r["date"]) for r in checks if r["status"] not in ("archive_unavailable","no_quotes")}
        part=[d for d in part if d>=min((d for d in part if d in present),default=date.max)]
        if not part:
            metrics[label]={"status":"source_unavailable"}
            continue
        if not any(c["status"] in ("clear","blocked") and date.fromisoformat(c["date"]) in part for c in checks):
            metrics[label]={"status":"no_news_filtered_setup"}
            continue
        metrics[label]={}
        for mode in MODES:
            selected=[r for r in rows if r["mode"]==mode]
            for minimum in (.01,.10):
                metrics[label][f"{mode}_{minimum:.2f}"]=dict(performance=performance(selected,set(part),minimum),
                    accounts=account_runs(selected,part,minimum))
    stem="EARLIER" if args.earlier else "LOCAL"
    result=dict(quotes=count,coverage=dict(Counter(r["status"] for r in checks)),sources=sources,
        hashes={p.name:sha(p) for p in (Path(__file__),HERE/"PROTOCOL.md",HERE.parent/"collect.py",HERE.parent/"fresh/replay.py")},
        results=metrics,day_log=checks)
    (HERE/f"{stem}-RESULTS.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    with gzip.open(HERE/f"{stem}-TRADES.jsonl.gz","wt",encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row)+"\n")
    print(result["coverage"],count,flush=True)


if __name__=="__main__":
    main()
