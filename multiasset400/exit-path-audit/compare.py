"""Measure the legacy data gate on frozen Nasdaq signals and new quote windows."""
import argparse
from collections import Counter
from datetime import date
from itertools import groupby
import json
from pathlib import Path
import sys
import time

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from portfolio_tape import OPENING, ROOT, bars, clock, read_month, screen, sha
from portfolio_tape import allowed_news, execute, first_signal
from fade import HOLIDAYS, failure
from portfolio_score import replay

EXIT = 870
HISTORICAL = ("2016", "2017", "2018", "2020", "2021")
FRESH = ("2019Q4", "2020Q4", "2025ND")
EARLY_AND_CLOSED = {"2019-11-28", "2019-11-29", "2019-12-24", "2019-12-25",
                    "2020-11-26", "2020-11-27", "2020-12-24", "2020-12-25",
                    "2025-11-27", "2025-11-28", "2025-12-24", "2025-12-25"}


def configuration(label):
    if label in HISTORICAL:
        year = int(label)
        legs = {"2016": ("fade",), "2017": ("fade",), "2018": ("fade",),
                "2020": ("drive",), "2021": ("drive", "fade")}[label]
        calendar = "2020-2021" if year>=2020 else label
        return date(year,1,1),date(year,10,1),OPENING/f"NEWS-{calendar}.csv",legs
    if label=="2019Q4":
        return date(2019,10,1),date(2020,1,1),HERE/"NEWS-2019Q4.csv",("drive","fade")
    if label=="2020Q4":
        return date(2020,10,1),date(2021,1,1),OPENING/"NEWS-2020-2021.csv",("drive","fade")
    return date(2025,11,1),date(2026,1,1),ROOT/"artifacts/stellar-news.csv",("drive","fade")


def legacy_rejection(t, at, cutoff):
    i,j = np.searchsorted(t,(at+1000,cutoff+1000))
    if j>=len(t) or j<=i or t[j]-cutoff>30000:
        return "missing_or_late_cutoff_quote"
    if np.diff(t[i:j+1]).max(initial=0)>180000:
        return "late_path_gap"
    return None


def original_fills(label,leg):
    if leg=="fade":
        path = OPENING/f"FADE-{label}-RESULTS.json"
        return [x for x in json.loads(path.read_text())["fill_ledger"] if x["mode"]=="stress"]
    from gzip import open as gzip_open
    with gzip_open(OPENING/"EARLIER-TRADES.jsonl.gz","rt",encoding="utf-8") as rows:
        return [r for r in map(json.loads,rows) if r["date"].startswith(label) and r["mode"]=="stress"]


def account(rows, days, minimum, *, challenge, leverage):
    # The common account replay converts recorded margin from 1:10 to 1:25.
    adapted = [r | {"margin_per_lot":r["margin_per_lot"]*25/leverage} for r in rows]
    return replay(adapted,days,minimum,challenge=challenge)


def account_results(label, days, legacy, repaired):
    accounts={}
    for leg in repaired:
        stats={}
        if label in HISTORICAL:
            archived=original_fills(label,leg)
            keys=("date","time","pnl","low","risk","margin_per_lot","entry_ms","exit_ms","quick","reason")
            project=lambda trades:[tuple(r[k] for k in keys) for r in trades]
            if project(archived)!=project(legacy[leg]):
                raise ValueError(f"Legacy fills do not equal archived {label} {leg} ledger")
            leverage=25 if leg=="fade" else 10
            if leg=="fade":
                oldest=json.loads((OPENING/f"FADE-{label}-RESULTS.json").read_text())
                saved=oldest["results"]["stress_0.01_25"]["accounts"]["fixed"][0]
            else:
                oldest=json.loads((OPENING/"EARLIER-RESULTS.json").read_text())
                saved=oldest["results"][label]["stress_0.01"]["accounts"]["fixed"][0]
            trial=[d for d in days if d>=saved["start"]][:180]
            before=account(legacy[leg],trial,.01,challenge=True,leverage=leverage)
            if (before["status"],before["net"])!=(saved["result"]["status"],saved["result"]["net"]):
                raise ValueError(f"Before-fix account does not match archived {label} {leg} result")
            stats.update(archived_match=True,leverage=leverage,before=before,
                        after=account(repaired[leg],trial,.01,challenge=True,leverage=leverage))
            for key,rows in (("before_full",legacy[leg]),("after_full",repaired[leg])):
                stats[key]=account(rows,[d for d in days if d>=saved["start"]],.01,
                                   challenge=False,leverage=leverage)
        else:
            for volume in (.01,.10):
                old=account(legacy[leg],days,volume,challenge=False,leverage=25)
                new=account(repaired[leg],days,volume,challenge=False,leverage=25)
                stats[f"{volume:.2f}"]=dict(before=old,after=new,
                    qualifies=new["status"]=="sample_ended" and new["net"]>0
                    and new["maximum_gap"]["days"]<30)
        accounts[leg]=stats
    return accounts


def compare(label, wait_archives):
    first,end,calendar,legs=configuration(label)
    holidays=HOLIDAYS | EARLY_AND_CLOSED
    dates=[d for d in screen.days(first,end) if str(d) not in holidays]
    calendars=[screen.sealed_news(calendar)]
    logs,sources=[],[]
    legacy,repaired,restored=({k:[] for k in legs} for _ in range(3))
    for (y,m),chunk in groupby(dates,key=lambda d:(d.year,d.month)):
        path=OPENING/"histdata"/f"NSXUSD_{y}{m:02}.zip"
        deadline=time.monotonic()+wait_archives
        while not path.is_file() and time.monotonic()<deadline:
            time.sleep(2)
        if not path.is_file():
            raise FileNotFoundError(path)
        batch=list(chunk)
        quotes,source=read_month(path,batch)
        sources.append(source)
        for d in batch:
            q=quotes.get(d)
            log=dict(date=str(d),state="no_quotes",legs={})
            logs.append(log)
            if q is None:
                continue
            b=bars(q,480,d)
            if b.slice(570,585) is None or not any(b.slice(m-120,m) is not None for m in (600,615,630)):
                log["state"]="incomplete_signal_bars"
                continue
            log["state"]="observed"
            seed=first_signal(b)
            if seed is None:
                continue
            cutoff=clock(d,EXIT)[1]
            for leg in legs:
                minute,side,o=seed
                if leg=="fade":
                    state,result=failure(q,b,d,seed)
                    log["legs"][leg]=state
                    if result is None:
                        continue
                    minute,side,stop=result
                else:
                    stop=max(18.,1.35*o)
                news=allowed_news(d,minute,calendars)
                log["legs"][leg]=news
                if news!="clear":
                    continue
                at=clock(d,minute)[1]
                fill=execute("USTEC",q,at,cutoff,side,stop,"stress")
                if not fill:
                    log["legs"][leg]="no_reconstructible_fill"
                    continue
                trade=dict(date=str(d),mode="stress",leg=leg,time=minute,stop=stop,**fill)
                repaired[leg].append(trade)
                old_error=legacy_rejection(q[0],at,cutoff)
                if old_error:
                    restored[leg].append(dict(date=str(d),reason=old_error,exit=fill["reason"],
                                             entry_ms=fill["entry_ms"],exit_ms=fill["exit_ms"]))
                else:
                    legacy[leg].append(trade)
        print(label,path.name,len(batch),{n:len(v) for n,v in repaired.items()},flush=True)
    days=[str(d) for d in dates]
    accounts=account_results(label,days,legacy,repaired)
    return dict(cohort=label,days=days,coverage=dict(Counter(x["state"] for x in logs)),
                sources=sources,calendar_sha=sha(calendar),protocol_sha=sha(HERE/"PROTOCOL.md"),
                replay_sha=sha(ROOT/"multiasset400/collect.py"),logs=logs,
                restored=restored,legacy=legacy,repaired=repaired,accounts=accounts)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("label",choices=HISTORICAL+FRESH)
    p.add_argument("--wait-archives",type=int,default=0)
    p.add_argument("--rescore",action="store_true")
    args=p.parse_args()
    path=HERE/f"{args.label}-RESULTS.json"
    if args.rescore:
        result=json.loads(path.read_text())
        result["accounts"]=account_results(args.label,result["days"],result["legacy"],result["repaired"])
    else:
        result=compare(args.label,args.wait_archives)
    path.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
