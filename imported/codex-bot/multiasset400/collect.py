"""Offline research from the existing MetaQuotes-Demo quote cache."""
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
import gzip
from itertools import groupby
import json
import os
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT/"research20"))
import screen
from tkc import tape

NY = ZoneInfo("America/New_York")
UTC = timezone.utc
M = 60_000
END = date(2026,11,1)
SYMBOLS = ("USTEC","US500","XAUUSD")
START = {"USTEC":date(2023,1,1),"US500":date(2023,1,1),"XAUUSD":date(2025,5,1)}
PROFILES = {
    "G1":("XAUUSD",240,480),"G2":("XAUUSD",360,600),"G3":("XAUUSD",600,840),
    "G4":("XAUUSD",720,930),"G5":("XAUUSD",300,540),"G6":("XAUUSD",540,780),
    "N1":("USTEC",600,810),"N2":("USTEC",630,870),"N3":("USTEC",660,870),
    "N4":("USTEC",810,945),"N5":("USTEC",885,955),"N6":("USTEC",900,955),
    "S1":("US500",630,870),"S2":("US500",780,945),"S3":("US500",780,930),
    "S4":("US500",750,945),"S5":("US500",840,955),"S6":("US500",900,955),
}
CONTRACT={"XAUUSD":100,"USTEC":10,"US500":10}
STOP_FLOOR={"XAUUSD":3.,"USTEC":18.,"US500":5.}
SLIP_FLOOR={"XAUUSD":.025,"USTEC":.15,"US500":.035}


@dataclass
class Bars:
    table: dict

    def slice(self, start, end):
        keys=list(range(start,end,15))
        if keys and all(k in self.table for k in keys):
            return np.array([self.table[k] for k in keys])


def clock(day, minutes):
    hour, minute=divmod(minutes,60)
    local=datetime.combine(day,time(hour,minute),NY)
    epoch=int(local.timestamp()*1000)
    offset=(3 if local.dst().total_seconds() else 2)*3_600_000
    return epoch,epoch+offset


def side(x):
    return 1 if x > 1e-9 else -1 if x < -1e-9 else 0


def move(b):
    return b[-1,3]-b[0,0]


def efficiency(b):
    return abs(move(b))/max(.01,abs(b[0,3]-b[0,0])+np.abs(np.diff(b[:,3])).sum())


def channel(b):
    return b[:,1].max(),b[:,2].min()


def direction(name, at, b, peer, previous, o):
    recent=b.slice(at-120,at)
    if recent is None:
        return 0
    z=recent[-1]
    op,hi,lo,close=z
    body=close-op
    bar_strength=abs(body)/max(.01,hi-lo)
    if name.startswith("G"):
        early=b.slice(60,180)
        if early is None:
            return 0
        top, bottom=channel(early)
        if name=="G1":
            return 1 if lo<bottom-.15*o and bottom<close<top else -1 if hi>top+.15*o and bottom<close<top else 0
        if name=="G2":
            drive=b.slice(180,315)
            if drive is not None:
                a=move(drive)
                pull=close-drive[-1,3]
                return side(a) if abs(a)>1.5*o and a*pull<0 and abs(pull)<.65*abs(a) and a*body>0 else 0
        if name=="G3":
            morn=b.slice(240,540)
            if previous is not None and morn is not None:
                a=move(morn)
                return side(body) if (op-previous)*(close-previous)<0 and a*body<0 and abs(body)>.3*o else 0
        if name=="G4":
            dif=np.diff(recent[:,3])
            d=move(recent)
            return -side(d) if np.count_nonzero(dif[:-1]*dif[1:]<0)>=3 and abs(d)>o and efficiency(recent)<.55 else 0
        if name=="G5":
            impulse=b.slice(180,285)
            if impulse is not None:
                a=move(impulse)
                return -side(a) if abs(a)>1.6*o and body*a<0 and abs(body)>.35*o else 0
        if name=="G6":
            us=b.slice(420,540)
            if us is not None:
                a,d=move(early),move(us)
                return side(d) if a*d<0 and abs(d)>abs(a) and abs(d)>o else 0
        return 0
    cash=b.slice(570,at)
    if cash is None:
        return 0
    full=move(cash)
    cash_open=cash[0,0]
    opening=b.slice(570,600)
    top,bottom=channel(cash)
    if name in ("N1","N2"):
        if previous is None:
            return 0
        gap=cash_open-previous
        if name=="N1":
            return -side(gap) if abs(gap)>.6*o and full*gap<0 and .2*abs(gap)<=abs(full)<abs(gap) else 0
        return side(full) if abs(full)>1.75*o and gap*full>0 and efficiency(cash)>.6 else 0
    if name in ("N3","S4"):
        other=peer.slice(570,at) if peer else None
        if other is None:
            return 0
        peer_bp=10000*move(other)/other[0,0]
        if name=="N3":
            upper,lower=channel(cash[:-1])
            if (close>upper or close<lower) and body*peer_bp>0 and abs(peer_bp)>5:
                return side(body)
        else:
            own_bp=10000*full/cash_open
            if abs(peer_bp)>10 and abs(own_bp)<.65*abs(peer_bp) and body*peer_bp>0:
                return side(peer_bp)
        return 0
    if name=="N4":
        noon=b.slice(720,795)
        if noon is not None:
            upper,lower=channel(noon)
            return side(body) if upper-lower<3.5*o and (close>upper or close<lower) and bar_strength>.6 else 0
    if name in ("N5","S1"):
        upper,lower=channel(opening)
        edge=0 if name=="S1" else .08*o
        return 1 if lo<lower-edge and lower<close<upper and body>0 else -1 if hi>upper+edge and lower<close<upper and body<0 else 0
    if name=="N6":
        am, pm=b.slice(570,690),b.slice(795,900)
        if am is not None and pm is not None:
            a,d=move(am),move(pm)
            return side(d) if a*d>0 and abs(d)>1.2*o and body*d>0 and efficiency(pm)>.55 else 0
    if name=="S2":
        loc=(close-bottom)/max(.01,top-bottom)
        return side(full) if abs(full)>1.8*o and efficiency(cash)>.45 and (full>0 and loc>.78 or full<0 and loc<.22) else 0
    if name=="S3":
        diff=np.diff(recent[:,3])
        d=move(recent)
        return -side(d) if abs(d)>.8*o and np.count_nonzero(diff[:-1]*diff[1:]<0)>=4 else 0
    if name=="S5":
        morning=b.slice(570,720)
        if morning is not None and (op-cash_open)*(close-cash_open)<0:
            return side(body) if move(morning)*body<0 and abs(body)>.35*o else 0
    if name=="S6" and previous is not None:
        gap=cash_open-previous
        return -side(full) if abs(full)>1.5*o and gap*full<0 and body*full<0 else 0
    return 0


def execute(symbol, ticks, at, until, side_, stop, mode, *, opening_commission_rate=None):
    t,bid,ask=ticks
    delay,spread_cost=(250,.2) if mode=="base" else (1000,.7)
    i,j=map(int,np.searchsorted(t,(at+delay,until+delay)))
    if i>=len(t) or t[i]>=until or t[i]-at>30_000:
        return
    last=min(j,len(t)-1)
    spread=float(ask[i]-bid[i])
    if spread>.25*stop:
        return
    slip=max(SLIP_FLOOR[symbol]*(1 if mode=="base" else 2),spread*spread_cost)
    fill=(ask[i] if side_>0 else bid[i])+side_*slip
    liquidate=bid if side_>0 else ask
    path=side_*(liquidate[i:last+1]-fill)
    target=2.2*stop
    out=last-i
    value,reason=path[-1]-slip,"time"
    for n in np.flatnonzero((path<=-stop)|(path>=target)):
        if t[i+n]>=until:
            break
        delayed=int(np.searchsorted(t,t[i+n]+delay))
        if delayed>last or t[delayed]-until>30_000:
            return
        after=delayed-i
        if path[n]<=-stop:
            out,value,reason=after,path[after]-slip,"stop"
            break
        if path[after]>=target:
            out,value,reason=after,target,"target"
            break
    if reason=="time" and (j>=len(t) or j<=i or t[j]-until>30_000):
        return
    if np.diff(t[i:i+out+1]).max(initial=0)>180_000:
        return
    contract=CONTRACT[symbol]
    fee = risk_fee = 0.
    if opening_commission_rate is not None:
        fee = risk_fee = fill * contract * opening_commission_rate
    elif symbol == "XAUUSD":
        fee = (fill + liquidate[i+out]) * contract * .000018
        risk_fee = 2 * fill * contract * .000018
    pnl=float(value*contract-fee)
    marked=path[:out+1]*contract-fee
    risk=(stop+2*max(2*SLIP_FLOOR[symbol],.7*spread)+.12*stop)*contract+risk_fee
    return dict(pnl=pnl,low=min(float(marked.min()),pnl,0.),risk=float(risk),
                margin_per_lot=float(fill*contract/10),fee=float(fee),spread=spread,side=side_,
                entry_ms=int(t[i]),exit_ms=int(t[i+out]),quick=bool(t[i+out]-t[i]<=30_000),reason=reason)


def bars(ticks, start, d):
    t,bid,ask=ticks
    steps=np.arange(start,976,15)
    edges=np.array([clock(d,int(m))[1] for m in steps])
    offsets=np.searchsorted(t,edges)
    table={}
    for m,clock_ms,next_ms,i,j in zip(steps,edges,edges[1:],offsets,offsets[1:]):
        if j-i<6 or t[i]-clock_ms>60_000 or next_ms-t[j-1]>60_000 or np.diff(t[i:j]).max()>180_000:
            continue
        p=(bid[i:j]+ask[i:j])/2
        table[int(m)]=float(p[0]),float(p.max()),float(p.min()),float(p[-1])
    return Bars(table)


def main():
    root=Path(os.environ["APPDATA"])/"MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks"
    news,bounds=screen.sealed_news(ROOT/"artifacts/stellar-news.csv")
    holidays=set(line.split(",",1)[0] for line in (ROOT/"cash-open-study/nyse-closures.csv").read_text(encoding="utf-8-sig").splitlines()[1:])
    recent={}
    counts={s:dict(ticks=0,days=0,empty=0,opens=0) for s in SYMBOLS}
    files=[]
    with gzip.open(HERE/"TRADE-LEDGER.jsonl.gz","wt",encoding="utf-8") as output:
        for (year,month),bucket in groupby(screen.days(min(START.values()),END),key=lambda d:(d.year,d.month)):
            days=list(bucket)
            month_tapes={}
            for s in SYMBOLS:
                selected=[d for d in days if d>=START[s] and (s=="XAUUSD" or d.isoformat() not in holidays)]
                if not selected:
                    continue
                begin=60 if s=="XAUUSD" else 480
                intervals={d:(clock(d,begin)[1],clock(d,965)[1]) for d in selected}
                path=root/s/f"{year}{month:02}.tkc"
                if not path.is_file():
                    files.append(dict(symbol=s,file=path.name,missing=True))
                    continue
                month_tapes[s],meta=tape(path,s,intervals)
                files.append(meta)
            for day in days:
                data={}
                for s in SYMBOLS:
                    if day<START[s] or s!="XAUUSD" and day.isoformat() in holidays:
                        continue
                    begin=60 if s=="XAUUSD" else 480
                    q=month_tapes.get(s,{}).get(day)
                    if q is None:
                        counts[s]["empty"]+=1
                        continue
                    counts[s]["ticks"]+=len(q[0])
                    counts[s]["days"]+=1
                    bar=bars(q,begin,day)
                    counts[s]["opens"]+=570 in bar.table
                    data[s]=(q,bar)
                for name,(s,at,until) in PROFILES.items():
                    if s not in data:
                        continue
                    q,b=data[s]
                    w=b.slice(at-120,at)
                    if w is None:
                        continue
                    o=float(np.median(w[:,1]-w[:,2]))
                    previous=recent[s][1] if s in recent and (day-recent[s][0]).days<=5 else None
                    d=direction(name,at,b,data.get("US500" if s=="USTEC" else "USTEC",(None,None))[1],previous,o)
                    if not d:
                        continue
                    au,a=clock(day,at)
                    zu,z=clock(day,until)
                    nm=int(np.searchsorted(news,au-15*M))
                    if au-15*M<bounds[0] or zu+15*M>bounds[1] or nm<len(news) and news[nm]<=zu+15*M:
                        continue
                    stop=max(STOP_FLOOR[s],1.35*o)
                    for mode in ("base","stress"):
                        trade=execute(s,q,a,z,d,stop,mode)
                        if trade:
                            output.write(json.dumps(dict(id=name,date=day.isoformat(),mode=mode,stop=stop,**trade))+"\n")
                for s,(q,b) in data.items():
                    qtime,bid,ask=q
                    end=clock(day,960)[1]
                    i=int(np.searchsorted(qtime,end))-1
                    if i>=0 and end-qtime[i]<60_000:
                        recent[s]=day,float((bid[i]+ask[i])/2)
            print(year,month,{s:(counts[s]["days"],counts[s]["ticks"]) for s in SYMBOLS},flush=True)
    (HERE/"SOURCES.json").write_text(json.dumps(dict(server="MetaQuotes-Demo",files=files,counts=counts,
        start={s:str(v) for s,v in START.items()},end=str(END),holdout_opened=False),indent=2)+"\n",encoding="utf-8")
    print(counts,flush=True)


if __name__=="__main__":
    main()
