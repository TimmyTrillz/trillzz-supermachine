"""Extend frozen Nasdaq N2 to the newly opened November 2026 cache."""
from collections import Counter
from datetime import date
import csv
import hashlib
from itertools import groupby
import json
import os
from pathlib import Path
import sys

import numpy as np

OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent))
from collect import PROFILES, bars, clock, direction, execute, screen
from score import lots_for
from tkc import tape

START=date(2026,11,2)
END=date(2026,11,27)
WARMUP=date(2026,10,30)
_,AT,EXIT=PROFILES["N2"]
MINUTE=60_000


def marked_pnl(rows, dates, minimum, *, risk_budget=50.):
    indexed={date.fromisoformat(r["date"]):r for r in rows}
    equity=lowest=5000.
    worst=0.
    total_winners=quick_winners=0.
    last=dates[0]
    trades=[]
    outcome="sample_ended"
    for day in dates:
        if (day-last).days>=30:
            outcome="inactivity"
            break
        row=indexed.get(day)
        if not row:
            continue
        lot=lots_for(row,min(risk_budget,equity-4700.-.01),minimum)
        if not lot:
            continue
        low=row["low"]*lot
        lowest=min(lowest,equity+low)
        worst=min(worst,low)
        if low<=-200 or equity+low<=4600:
            outcome="hard_breach"
            break
        if low<=-75 or equity+low<=4700:
            outcome="internal_stop"
            break
        pnl=row["pnl"]*lot
        if pnl>0:
            total_winners+=pnl
            if row["quick"]:
                quick_winners+=pnl
        equity+=pnl
        last=day
        trades.append(dict(date=str(day),lot=lot,pnl=round(pnl,4),balance=round(equity,4),low=round(low,4)))
        if equity>=5400 and sum(abs(t["pnl"])>1e-8 for t in trades)>=2 and quick_winners<.30*total_winners:
            outcome="pass"
            break
    return dict(status=outcome,end_balance=round(equity,2),net=round(equity-5000,2),
                lowest_equity=round(lowest,2),worst_intraday_pnl=round(worst,2),trades=trades)


def series(rows, dates, variant):
    out=[]
    for mode in ("base","stress"):
        selected=[r for r in rows if r["mode"]==mode]
        for minimum in (.01,.10):
            profits=[r["pnl"]*lots_for(r,50.,minimum) for r in selected]
            upper=sum(max(0.,x) for x in profits)
            primary=marked_pnl(selected,dates,minimum)
            possible=[(day,marked_pnl(selected,dates[i:],minimum)) for i,day in enumerate(dates)]
            hits=[dict(start=str(day),finish=x["trades"][-1]["date"],net=x["net"],
                        lowest_equity=x["lowest_equity"],worst_intraday_pnl=x["worst_intraday_pnl"])
                  for day,x in possible if x["status"]=="pass"]
            disjoint=[]
            for hit in sorted(hits,key=lambda h:(h["finish"],h["start"])):
                if not disjoint or hit["start"]>disjoint[-1]["finish"]:
                    disjoint.append(hit)
            out.append(dict(variant=variant,mode=mode,minimum_lot=minimum,full_risk_gain_ceiling=round(upper,2),
                            eligible_at_50=sum(bool(lots_for(r,50.,minimum)) for r in selected),
                            starts=len(possible),passes=len(hits),date_separated_hits=disjoint,
                            primary=primary))
    return out


def main(earlier=False):
    folder=Path(os.environ["APPDATA"])/"MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks/USTEC"
    start,end,warmup,closures=(date(2022,7,1),date(2023,1,1),None,
                {date(2022,7,4),date(2022,9,5),date(2022,11,24),date(2022,12,26)}) if earlier else (
                START,END,WARMUP,{date(2026,11,26)})
    dates=[d for d in screen.days(start,end) if d not in closures]
    intervals=lambda days:{d:(clock(d,480)[1],clock(d,965)[1]) for d in days}
    sources,cache,old=[],{},{}
    if warmup:
        old,source=tape(folder/f"{warmup:%Y%m}.tkc","USTEC",intervals([warmup]))
        sources.append(source)
    for (year,month),group in groupby(dates,key=lambda d:(d.year,d.month)):
        records,source=tape(folder/f"{year}{month:02}.tkc","USTEC",intervals(group))
        cache.update(records)
        sources.append(source)
    news_file=OUT/("news-2022-h2.csv" if earlier else "news-2026-11.csv")
    if news_file.is_file():
        news,bounds=screen.sealed_news(news_file)
    else:
        news,bounds=None,None
    rows,filtered,checks=[],[],[]
    previous=None
    for day in ([warmup] if warmup else [])+dates:
        symbol=old.get(day) if day==warmup else cache.get(day)
        if symbol is None:
            checks.append(dict(date=str(day),status="no_quotes"))
            continue
        t,bid,ask=symbol
        end=clock(day,960)[1]
        j=int(np.searchsorted(t,end))-1
        prior=previous
        if j>=0 and end-t[j]<60_000:
            previous=day,float((bid[j]+ask[j])/2)
        if day==warmup:
            checks.append(dict(date=str(day),status="warmup_only",prior_close_saved=previous is not None))
            continue
        b=bars(symbol,480,day)
        w=b.slice(AT-120,AT)
        if w is None or b.slice(570,AT) is None or prior is None or (day-prior[0]).days>5:
            checks.append(dict(date=str(day),status="incomplete_inputs"))
            continue
        o=float(np.median(w[:,1]-w[:,2]))
        sig=direction("N2",AT,b,None,prior[1],o)
        if not sig:
            checks.append(dict(date=str(day),status="no_signal"))
            continue
        au,at=clock(day,AT)
        zu,until=clock(day,EXIT)
        before,after=au-15*MINUTE,zu+15*MINUTE
        blocked=None
        if news is not None:
            k=int(np.searchsorted(news,before))
            blocked=bool(before<bounds[0] or after>=bounds[1] or k<len(news) and news[k]<=after)
        day_rows=[]
        for mode in ("base","stress"):
            fill=execute("USTEC",symbol,at,until,sig,max(18.,1.35*o),mode)
            if fill:
                day_rows.append(dict(date=str(day),mode=mode,**fill))
        rows.extend(day_rows)
        if blocked is False:
            filtered.extend(day_rows)
        checks.append(dict(date=str(day),status="signal",side=sig,median_range=o,previous_close=prior[1],
                           previous_session=str(prior[0]),news_blocked=blocked,filled_modes=[r["mode"] for r in day_rows]))
    # Calendar exclusions can delete winning fills but cannot create additional entries.
    usable_dates=[d for d in dates if d>=min(cache)]
    output=dict(cutoff=str(end),prospective=not earlier,primary_start=str(usable_dates[0]),
                calendar_available=news is not None,counts=dict(Counter(x["status"] for x in checks)),
                checks=checks,quotes=sum(len(v[0]) for v in cache.values()),sources=sources,
                rules={name:hashlib.sha256((OUT.parent/name).read_bytes()).hexdigest() for name in ("collect.py","score.py","tkc.py")},
                sensitivity=series(rows,usable_dates,"without_calendar_filter"),
                exact=series(filtered,usable_dates,"original_calendar_filter") if news is not None else None,
                trades_before_calendar=rows)
    if news is not None:
        output["calendar_sha256"]=hashlib.sha256(news_file.read_bytes()).hexdigest()
    prefix="EARLIER-" if earlier else ""
    (OUT/f"{prefix}RESULTS.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
    with (OUT/f"{prefix}DAY-LOG.csv").open("w",encoding="utf-8",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=sorted({k for row in checks for k in row}))
        writer.writeheader()
        writer.writerows(checks)
    print(json.dumps({k:output[k] for k in ("quotes","counts","sensitivity","exact")},indent=2))


if __name__=="__main__":
    main(earlier="--earlier" in sys.argv[1:])
