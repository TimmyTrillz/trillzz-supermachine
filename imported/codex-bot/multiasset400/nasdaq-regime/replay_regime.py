"""Apply the frozen prior-volatility route to existing Nasdaq entry rules."""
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
sys.path.insert(0, str(HERE.parent / "exit-path-audit"))
from compare import OPENING, EARLY_AND_CLOSED, HOLIDAYS, allowed_news, bars, clock
from compare import execute, failure, first_signal, read_month, replay, screen, sha

EXCLUSIONS = EARLY_AND_CLOSED | HOLIDAYS | {
    "2016-11-24", "2016-11-25", "2016-12-26", "2018-11-22", "2018-11-23",
    "2018-12-05", "2018-12-24", "2018-12-25",
}
LEGS = ("drive", "fade", "routed")
THRESHOLD = .01


def prior_volatility(closes):
    window = closes[-21:]
    if len(window) != 21 or any(value is None for value in window):
        return None
    return float(np.diff(np.log(window)).std(ddof=1))


def cash_close(session, day):
    if session is None:
        return None
    times, bid, ask = session
    at = clock(day, 960)[1]
    i = int(np.searchsorted(times, at))-1
    return float((bid[i]+ask[i])/2) if i>=0 and at-times[i]<=60000 else None


def signals(q, day):
    if q is None:
        return "no_quotes", {}
    b = bars(q, 480, day)
    if b.slice(570,585) is None or not any(b.slice(t-120,t) is not None for t in (600,615,630)):
        return "incomplete_signal_bars", {}
    signal = first_signal(b)
    if signal is None:
        return "observed", {}
    minute, side, scale = signal
    _, fade = failure(q, b, day, signal)
    output = {"drive": (minute, side, max(18., 1.35*scale))}
    if fade is not None:
        output["fade"] = fade
    return "observed", output


def run(year, wait_archives):
    start = date(year,10,1)
    end = date(year+1,1,1)
    days = [d for d in screen.days(date(year,8,15),end) if str(d) not in EXCLUSIONS]
    calendar = (HERE / f"NEWS-{year}Q4.csv" if year in (2016,2018) else
                HERE.parent / "exit-path-audit/NEWS-2019Q4.csv" if year==2019 else
                OPENING / "NEWS-2020-2021.csv")
    calendars = [screen.sealed_news(calendar)]
    closes, logs, sources = [], [], []
    ledger = {leg: [] for leg in LEGS}
    for (y,m), group in groupby(days, key=lambda d: (d.year,d.month)):
        path = OPENING / "histdata" / f"NSXUSD_{y}{m:02}.zip"
        expires = time.monotonic()+wait_archives
        while not path.is_file() and time.monotonic()<expires:
            time.sleep(2)
        if not path.is_file():
            raise FileNotFoundError(path)
        batch = list(group)
        sessions,meta = read_month(path,batch,lambda d:(clock(d,480)[0],clock(d,961)[0]))
        sources.append(meta)
        for d in batch:
            q = sessions.get(d)
            vol = prior_volatility(closes)
            closes.append(cash_close(q,d))
            if d<start:
                continue
            route = ("drive" if vol>=THRESHOLD else "fade") if vol is not None else None
            state, events = signals(q,d)
            log = dict(date=str(d), state=state, route=route, prior_vol=vol, outcomes={})
            logs.append(log)
            for leg,(minute,side,stop) in events.items():
                news_state = allowed_news(d,minute,calendars)
                log["outcomes"][leg] = news_state
                if news_state!="clear":
                    continue
                trade = execute("USTEC",q,clock(d,minute)[1],clock(d,870)[1],side,stop,"stress")
                if trade:
                    row = dict(date=str(d),leg=leg,time=minute,prior_vol=vol,**trade)
                    ledger[leg].append(row)
                    if leg==route:
                        ledger["routed"].append(row)
                else:
                    log["outcomes"][leg]="no_fill"
        print(year,m,len(logs),len(ledger["routed"]),flush=True)
    calendar_days = [row["date"] for row in logs]
    accounts = {leg:{f"{lot:.2f}":replay(ledger[leg],calendar_days,lot,challenge=False)
                     for lot in (.01,.10)} for leg in LEGS}
    baseline = (HERE.parent / f"exit-path-audit/{year}Q4-RESULTS.json")
    if year in (2019,2020):
        earlier=json.loads(baseline.read_text())
        keys=("date","time","side","entry_ms","exit_ms","pnl","risk","low","reason")
        footprint=lambda rows: [tuple(row[k] for k in keys) for row in rows]
        if any(footprint(ledger[leg])!=footprint(earlier["repaired"][leg]) for leg in ("drive","fade")):
            raise ValueError(f"Frozen trade stream changed for {year}")
    result=accounts["routed"]["0.01"]
    return dict(year=year,dates=calendar_days,logs=logs,source_files=sources,ledger=ledger,
        accounts=accounts,routes=dict(Counter(r["route"] for r in logs)),
        qualifies=(result["net"]>0 and result["status"]=="sample_ended"
                   and result["maximum_gap"]["days"]<30),
        provenance={p.name:sha(p) for p in (
            HERE/"PROTOCOL.md",Path(__file__),calendar,HERE.parent/"collect.py")})


if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("year",type=int,choices=(2016,2018,2019,2020))
    ap.add_argument("--wait-archives",type=int,default=0)
    args=ap.parse_args()
    output=run(args.year,args.wait_archives)
    (HERE/f"Q4-{args.year}.json").write_text(json.dumps(output,indent=2)+"\n",encoding="utf-8")
