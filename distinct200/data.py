"""Extract causal features and replay executable prices once per market window."""
from collections import Counter
from datetime import date, datetime, time, timedelta
import gzip
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "research20"))
import screen

MARKETS = ("AUDUSD", "EURUSD", "GBPUSD", "NZDUSD")
CROSS = ("EURUSD", "GBPUSD", "NZDUSD")
# London hour, maximum holding minutes, stop pips, target pips.
PROFILES = ((9, 240, 28, 56), (12, 180, 22, 44), (9, 180, 24, 48),
            (12, 120, 20, 40), (15, 150, 28, 56), (9, 240, 28, 56),
            (15, 90, 18, 36), (12, 240, 30, 60), (15, 150, 28, 56), (12, 180, 26, 52))
MINUTE, PIP = screen.MINUTE, screen.PIP


def unit_risk(stop):
    return (stop + 1.4 + 1.6 + 2) * .1


def execute(quotes, at, until, stop, target, side, mode):
    lag, slip = screen.MODELS[mode]
    t, bid, ask = quotes.t, quotes.bid, quotes.ask
    a, b = map(int, np.searchsorted(t, (at + lag, until + lag)))
    if b >= len(t) or b <= a or t[a] - at > 30_000 or t[b] - until > 30_000:
        return
    if ask[a] - bid[a] > 2 * PIP or np.diff(t[a:b + 1]).max() > 5 * MINUTE:
        return
    price = (ask[a] if side > 0 else bid[a]) + side * slip * PIP
    execution_side = bid if side > 0 else ask
    path = side * (execution_side[a:b + 1] - price) / PIP
    fill, outcome, reason = b - a, path[-1] - slip, "time"
    for i in np.flatnonzero((path <= -stop) | (path >= target)):
        if t[a + i] >= until:
            break
        after = min(b, int(np.searchsorted(t, t[a + i] + lag))) - a
        if path[i] <= -stop:
            fill, outcome, reason = after, path[after] - slip, "stop"
            break
        if path[after] >= target:
            fill, outcome, reason = after, target, "target"
            break
    lots = math.floor(12.50 / unit_risk(stop)) / 100
    cash = path[:fill + 1] * 10 * lots - 14 * lots
    pnl = float((outcome * 10 - 14) * lots)
    high = max(float(cash.max()), pnl, 0.0)
    low = min(float(cash.min()), pnl, 0.0)
    dd = max(float((np.maximum.accumulate(cash) - cash).max()), high - pnl, -low)
    return dict(pnl=pnl, low=low, high=high, drawdown=dd, volume=lots,
                entry=int(t[a]), exit=int(t[a + fill]), quick=bool(t[a + fill] - t[a] <= 30_000),
                reason=reason)


def bars_for_day(quotes, edges, index):
    first = int(index[0])
    mid = (quotes.bid[first:index[-1]] + quotes.ask[first:index[-1]]) * .5 / PIP
    out = np.full((len(edges) - 1, 4), np.nan)
    for i, (a, b) in enumerate(zip(index[:-1], index[1:])):
        if b - a < 5:
            continue
        t = quotes.t[a:b]
        if t[0] - edges[i] > 120_000 or edges[i + 1] - t[-1] > 120_000 or np.diff(t).max() > 300_000:
            continue
        part = mid[a - first:b - first]
        out[i] = part[0], part.max(), part.min(), part[-1]
    return out


def prior_summary(bars):
    # London 08:00–16:00, used only on later dates.
    b = bars[16:48]
    if not np.isfinite(b[[0, -1]]).all() or np.isfinite(b[:, 0]).sum() < 26:
        return
    return dict(ph=float(np.nanmax(b[:, 1])), pl=float(np.nanmin(b[:, 2])),
                po=float(b[0, 0]), pc=float(b[-1, 3]), pr=float(b[-1, 3] - b[0, 0]),
                paw=float(b[15, 3] - b[0, 0]), ppm=float(b[-1, 3] - b[16, 0]))


def features(bars, index, q, endpoints, prior):
    w = bars[index - 8:index]
    if len(w) != 8 or not np.isfinite(w).all():
        return
    op, high, low, close = w.T
    r = np.diff(close)
    bodies, ranges = close - op, high - low
    median = max(1., np.median(ranges))
    span = max(1., high.max() - low.min())
    midline = (high.max() + low.min()) / 2
    top, bot = high[-5:-1].max(), low[-5:-1].min()
    upper = high - np.maximum(op, close)
    lower = np.minimum(op, close) - low
    d = dict(
        a=close[-1] - close[-2], b=close[-1] - close[-3], c=close[-1] - op[-4],
        d=close[-1] - op[0], e=close[3] - op[0], f=close[5] - op[4],
        g=close[-1] - op[6], prevbar=close[-2] - close[-3],
        last=close[-1], op=op[-1], hi=high[-1], lo=low[-1],
        body=bodies[-1], size=ranges[-1], prior_size=ranges[-2], med=median, width=span,
        atr=float(np.mean(ranges)), maxr=float(ranges.max()), 
        ch=top, cl=bot, over=close[-1] - top, under=close[-1] - bot,
        breach_hi=high[-1] - top, breach_lo=bot - low[-1],
        loc=(close[-1] - low.min()) / span, pos=(2*close[-1] - high[-1] - low[-1]) / max(ranges[-1], 1),
        midgap=close[-1] - midline, mean_gap=close[-1] - close.mean(),
        medgap=close[-1] - np.median(close[:-1]), slope=float(np.dot(np.arange(8) - 3.5, close-close.mean())/42),
        slope2=(close[-1] - close[-4]) / 3 - (close[3] - close[0]) / 3,
        eff=abs(close[-1]-op[0]) / max(.01, abs(close[0]-op[0])+np.abs(r).sum()),
        rngchg=np.median(ranges[4:]) / max(1., np.median(ranges[:4])),
        narrow=np.median(ranges[-4:-1]) / max(1., np.median(ranges[:4])),
        inside=float(high[-1] <= high[-2] and low[-1] >= low[-2]),
        outside=float(high[-1] >= high[-2] and low[-1] <= low[-2]),
        wick=lower[-1] - upper[-1], wick4=(lower-upper)[-4:].sum(), wick8=(lower-upper).sum(),
        u=upper[-1], l=lower[-1], up=int(np.sum(bodies > 0)), dn=int(np.sum(bodies < 0)),
        flip=int(np.sum(r[1:]*r[:-1]<0)), vol=np.sum(np.abs(r)), net=r.sum(), median_r=np.median(r),
        dispersion=float(np.std(r)), skew=float(np.sum((r-r.mean())**3) / max(.1, np.std(r))**3),
        sem=np.square(r[r>0]).sum() - np.square(r[r<0]).sum(),
        jump=r[np.argmax(np.abs(r))], jumpshare=np.abs(r).max()/max(.01,np.abs(r).sum()),
        tail=r[-3:].sum()-r[:3].sum(), flow=np.sum(bodies / np.maximum(1., ranges)),
        hshift=high[4:].max()-high[:4].max(), lshift=low[4:].min()-low[:4].min(),
        hh=high[-4:].max() - high[-7:-3].max(), ll=low[-4:].min() - low[-7:-3].min(),
    )
    for name, start, end in (("early", 0, 16), ("open", 16, 20), ("morn", 16, 28),
                             ("late", 28, 40), ("recent", index-16, index)):
        if start < 0 or end > index:
            continue
        section = bars[start:end]
        if np.isfinite(section[[0,-1]]).all() and np.isfinite(section[:,0]).sum() >= .80*len(section):
            d[name] = section[-1,3]-section[0,0]
            d[name+"h"] = np.nanmax(section[:,1])
            d[name+"l"] = np.nanmin(section[:,2])
            d[name+"r"] = d[name+"h"]-d[name+"l"]
    if prior:
        d.update(prior)
        if "open" in d:
            d["gap"]=float(bars[16,0] - d["pc"])
        if index >= 20 and np.isfinite(bars[16,0]):
            d["gap"]=float(bars[16,0] - d["pc"])
        d["priorpos"]=(d["last"]-d["pl"])/max(1,d["ph"]-d["pl"])
    a, b, c = endpoints
    if b - a >= 20 and c - b >= 20:
        bid, ask = q.bid[a:c], q.ask[a:c]
        sp = (ask - bid) / PIP
        mids = (ask + bid) * .5
        change = np.diff(mids)
        nonzero = change[change != 0]
        if len(nonzero) >= 10:
            d.update(
                qimb=float(np.sign(nonzero).mean()),
                qmag=float(nonzero.sum() / max(1, np.abs(nonzero).sum())),
                qlarge=float(np.sign(nonzero[np.abs(nonzero)>=40]).sum()/len(nonzero)),
                qfreq=(c-b)/(b-a), qsp=float(np.mean(sp[b-a:])),
                qspold=float(np.mean(sp[:b-a])),
                qtail=float(np.quantile(sp,.9)), 
                qstreak=float(np.mean(nonzero[1:]*nonzero[:-1]>0)),
                qjump=float(nonzero[np.argmax(np.abs(nonzero))]/PIP),
                qpos=float(((mids[-1]-mids.min())/max(1,mids.max()-mids.min()))),
                qvol=float(np.std(change)/PIP),
                qup=float(np.sum(np.diff(bid)>0)/max(1,np.count_nonzero(np.diff(bid)))),
                qask=float(np.sum(np.diff(ask)>0)/max(1,np.count_nonzero(np.diff(ask)))),
                qlast=(mids[-1]-mids[b-a])/PIP, qfirst=(mids[b-a-1]-mids[0])/PIP,
            )
    return {k:float(v) for k,v in d.items() if np.isfinite(v)}


def month_records(q, dates, prior, news, bounds):
    for day in dates:
        start = int(datetime.combine(day, time(4), screen.LONDON).timestamp()) * 1000
        edges = start + np.arange(57) * 15 * MINUTE
        idx = np.searchsorted(q.t, edges)
        bars = bars_for_day(q, edges, idx)
        anchor = prior[1] if prior and (day-prior[0]).days <= 4 else None
        frames, trades = {}, {}
        for profile in sorted(set(PROFILES)):
            hour, minutes, stop, target = profile
            index = (hour-4)*4
            if hour not in frames:
                values = features(bars, index, q, idx[index-4:index+1:2], anchor)
                if values:
                    frames[hour] = values
            if hour not in frames:
                continue
            at, until = int(edges[index]), int(edges[index]+minutes*MINUTE)
            before, after = at-15*MINUTE, until+15*MINUTE
            j = int(np.searchsorted(news,before))
            if before < bounds[0] or after >= bounds[1] or (j<len(news) and news[j] <= after):
                continue
            key = "/".join(map(str,profile))
            matched = {}
            for mode in screen.MODELS:
                side_fills = {str(s):execute(q,at,until,stop,target,s,mode) for s in (-1,1)}
                if all(v is not None for v in side_fills.values()):
                    matched[mode] = side_fills
            if matched:
                trades[key] = matched
        yield dict(date=day.isoformat(), frames=frames, trades=trades)
        recent = prior_summary(bars)
        if recent:
            prior[:] = [day, recent]


def build():
    home = Path.home() / "Documents/Codex/2026-11-26"
    shared = home / "go-x20/work/quotes"
    specs = [
        ("AUDUSD", home/"go-x20-2/work/m21-ticks", [(y,m) for y in (2023,2024) for m in range(1,13)]),
        ("EURUSD", shared, [(2025,m) for m in range(7,13)]+[(2026,m) for m in range(2,11)]),
        *((p,shared,[(2025,m) for m in (11,12)]+[(2026,m) for m in range(1,11)]) for p in CROSS[1:]),
    ]
    news, bounds = screen.sealed_news(HERE.parent/"artifacts/stellar-news.csv")
    manifest=[]
    for pair, folder, months in specs:
        prior=[]
        with gzip.open(HERE/f"{pair}-WINDOWS.jsonl.gz","wt",encoding="utf-8") as output:
            for y,m in months:
                q, source = screen.load_month(folder/f"{pair}_{y}{m:02}.zip", y,m)
                first=date(y,m,1)
                end=(first.replace(day=28)+timedelta(days=4)).replace(day=1)
                coverage=Counter()
                for row in month_records(q,screen.days(first,end),prior,news,bounds):
                    output.write(json.dumps(row,separators=(",",":"))+"\n")
                    coverage["days"]+=1
                    coverage["any_profile"]+=bool(row["trades"])
                manifest.append(dict(pair=pair, coverage=coverage, **source))
                print(pair, first, len(q.t), dict(coverage),flush=True)
    (HERE/"SOURCES.json").write_text(json.dumps(manifest,indent=2)+"\n",encoding="utf-8")


if __name__=="__main__":
    build()
