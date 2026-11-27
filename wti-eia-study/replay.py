"""One EIA response hypothesis using timed WTI bid/ask and matched controls."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, time as wall_time, timedelta, timezone
from itertools import groupby
import json
import math
from pathlib import Path
import re
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np

HERE = Path(__file__).resolve().parent
COMMON = HERE.parent / "multiasset400"
sys.path.insert(0, str(COMMON))
from portfolio_tape import clock, read_month, screen, sha
from portfolio_score import replay

ARCHIVE = HERE / "eia-archive.html"
TICKS = COMMON / "opening-range/histdata"
NY = ZoneInfo("America/New_York")
YEARS = (2022, 2023)
SPECIAL = {"2022-06-29": "publication of delayed weekly data",
           "2023-11-15": "publication of delayed weekly data"}
START, RELEASE, RESPONSE, ENTRY, EXIT = 510, 630, 645, 650, 695


def releases(year):
    content = ARCHIVE.read_text(encoding="utf-8")
    links = re.findall(r'href="(/petroleum/supply/weekly/archive/\d{4}/(\d{4}_\d{2}_\d{2})/wpsr_[^"]+\.php)"',
                       content, re.IGNORECASE)
    dates = {date.fromisoformat(stamp.replace("_", "-")): "https://www.eia.gov"+link for link, stamp in links}
    results = {}
    for day, url in sorted(dates.items()):
        if day.year != year:
            continue
        reason = SPECIAL.get(str(day))
        if day.weekday() != 2:
            reason = "off-Wednesday publication"
        when = datetime.combine(day, wall_time(10, 30), NY).astimezone(timezone.utc)
        results[day] = dict(date=str(day), archive_issue=url, excluded=reason,
                            scheduled_et=None if reason else f"{day} 10:30 America/New_York",
                            scheduled_utc=None if reason else when.isoformat())
    if len(results) < 45:
        raise ValueError(f"Incomplete EIA publication directory for {year}")
    return results


def preflight(day, q):
    if q is None:
        return "no_bid_ask_quotes", None
    times, bids, asks = q
    minutes = sorted(set(range(START, 691, 15)) | {ENTRY, EXIT})
    wall = {m: clock(day, m)[1] for m in minutes}
    indices = {m: int(np.searchsorted(times, t)) for m,t in wall.items()}
    if any(i >= len(times) or times[i]-wall[m] > 15000 for m,i in indices.items()):
        return "anchor_outside_15_seconds", None
    hi = int(np.searchsorted(times, wall[EXIT]+1000))
    lo = int(np.searchsorted(times, wall[ENTRY]+1000))
    if hi >= len(times) or times[hi]-wall[EXIT] > 15000 or times[lo]-wall[ENTRY] > 15000:
        return "delayed_quote_unavailable", None
    if np.diff(times[indices[START]:hi+1]).max(initial=0) > 180000:
        return "tick_gap_over_three_minutes", None
    mid = (bids + asks) / 2
    ranges = [np.ptp(mid[indices[m]:indices[m+15]]) for m in range(START, RELEASE, 15)]
    scale = float(np.median(ranges))
    impulse = float(mid[indices[RESPONSE]]-mid[indices[RELEASE]])
    return "covered", dict(scale=scale, impulse=impulse, entry=lo, exit=hi,
                           price_start=indices[ENTRY], price_end=indices[EXIT],
                           ratio=abs(impulse)/scale if scale>0 else 0.,
                           side=1 if impulse>0 else -1)


def collect(year, wait_archives):
    announced = releases(year)
    first, end = date(year,1,1), date(year+1,1,1)
    regular = {d for d,r in announced.items() if r["excluded"] is None}
    days = [d for d in screen.days(first,end) if d in regular or
            (d not in announced and d.weekday() in (1,3))]
    states, sessions, sources = {}, {}, []
    for (y,m), chunk in groupby(days, key=lambda d: (d.year,d.month)):
        batch = list(chunk)
        path = TICKS / f"WTIUSD_{y}{m:02}.zip"
        deadline = time.monotonic()+wait_archives
        while not path.is_file() and time.monotonic()<deadline:
            time.sleep(2)
        if not path.is_file():
            sources.append(dict(file=path.name,missing=True))
            states.update({d:"missing_archive" for d in batch})
            continue
        tick_data, source = read_month(path, batch, lambda d: (
            clock(d,START)[0],clock(d,EXIT+1)[0]), minimum_bid=0.)
        sources.append(source)
        for d in batch:
            q = tick_data.get(d)
            state, context = preflight(d,q)
            states[d] = state
            if context is not None and context["ratio"] >= 1:
                sessions[d] = (q,context)
        print(year,path.name,len(states),flush=True)
    release_coverage = sum(states[d]=="covered" for d in regular)
    provenance = {f.name:sha(f) for f in (
        Path(__file__),HERE/"PROTOCOL.md",HERE/"DATA-FALLBACK.md",ARCHIVE,
        COMMON/"opening-range/confirmed.py",COMMON/"portfolio_score.py",COMMON/"score.py")}
    coverage = dict(year=year, source_files=sources, provenance=provenance,
        regular_events=len(regular), covered_regular=release_coverage,
        covered_controls=sum(v=="covered" for d,v in states.items() if d not in regular),
        scheduled_controls=sum(d not in regular for d in states),
        release_coverage_gate=release_coverage/len(regular)>=.90,
        publications=list(announced.values()), day_log=[
            dict(date=str(d), role="release" if d in regular else "control", status=s,
                 quote_signal=d in sessions) for d,s in states.items()])
    return coverage, regular, sessions


def signed_response(q, sig):
    _, bid, ask = q
    start,end = sig["price_start"],sig["price_end"]
    change = (bid[end]+ask[end]-bid[start]-ask[start])/2
    return float(sig["side"]*change/sig["scale"])


def match(regular, sessions):
    available = set(sessions)-regular
    pairs, unmatched = [], []
    for day in sorted(regular & sessions.keys()):
        quotes, signal = sessions[day]
        eligible = []
        for control in available:
            delta = abs((day-control).days)
            if delta>7:
                continue
            context = sessions[control][1]
            magnitude = context["ratio"]/signal["ratio"]
            volatility = context["scale"]/signal["scale"]
            if signal["side"]==context["side"] and .5<=magnitude<=2. and .5<=volatility<=2.:
                eligible.append((abs(math.log(magnitude))+abs(math.log(volatility)),delta,control))
        if not eligible:
            unmatched.append(str(day))
            continue
        score, _, control = min(eligible)
        available.remove(control)
        control_quotes,control_context = sessions[control]
        event_response = signed_response(quotes,signal)
        control_response = signed_response(control_quotes,control_context)
        pairs.append(dict(release=str(day),control=str(control),match_distance=score,
                          event_o=signal["scale"],control_o=control_context["scale"],
                          event_ratio=signal["ratio"],control_ratio=control_context["ratio"],
                          side=signal["side"],event_response=event_response,control_response=control_response,
                          paired_o=event_response-control_response))
    return pairs, unmatched


def stressed_fill(day,q,sig):
    t,bid,ask = q
    i,j,side = sig["entry"],sig["exit"],sig["side"]
    stop = max(.15,1.25*sig["scale"])
    spread = float(ask[i]-bid[i])
    if spread>.25*stop:
        return None
    residual = max(.02,.7*spread)
    price = float(ask[i] if side==1 else bid[i])+side*residual
    marks = side*((bid if side==1 else ask)[i:j+1]-price)
    target = 2*stop
    index,value,reason = j-i, marks[-1]-residual,"time"
    cutoff = clock(day,EXIT)[1]
    for crossing in np.flatnonzero((marks<=-stop)|(marks>=target)):
        if t[i+crossing]>=cutoff:
            break
        delayed = int(min(j,np.searchsorted(t,t[i+crossing]+1000)))-i
        if marks[crossing]<=-stop:
            index,value,reason = delayed,marks[delayed]-residual,"stop"
            break
        if marks[delayed]>=target:
            index,value,reason = delayed,target,"target"
            break
    return dict(date=str(day),leg="wti",side=side,spread=spread,stop=stop,residual=residual,
                price=price,pnl_before_commission=100*float(value),
                low_before_commission=100*float(min(marks[:index+1].min(),value,0.)),
                risk_before_commission=100*(1.12*stop+2*residual),margin_per_lot=price*10,
                entry_ms=int(t[i]),exit_ms=int(t[i+index]),reason=reason,
                quick=bool(t[i+index]-t[i]<=30000))


def score(coverage, regular, sessions):
    pairs, unmatched = match(regular,sessions)
    year = coverage["year"]
    fills, blocked = [], []
    for day in sorted(regular & sessions.keys()):
        row = stressed_fill(day,*sessions[day])
        if row:
            fills.append(row)
        else:
            blocked.append(str(day))
    days = list(map(str,screen.days(date(year,1,1),date(year+1,1,1))))
    costs = {}
    for fee in (14,7):
        adjusted = [r | dict(pnl=r["pnl_before_commission"]-fee,low=r["low_before_commission"]-fee,
                             risk=r["risk_before_commission"]+fee) for r in fills]
        for volume in (.01,.10):
            account = replay(adjusted,days,volume,challenge=False)
            costs[f"{fee}_{volume:.2f}"] = account
    return dict(pairs=pairs, unmatched=unmatched, candidate_release_sessions=len(regular & sessions.keys()),
                matched_mean=round(float(np.mean([p["paired_o"] for p in pairs])),6) if pairs else None,
                ledger=fills, spread_blocked=blocked, costs=costs)


def bootstrap_interval(matches):
    clusters = defaultdict(list)
    for row in matches:
        clusters[row["release"][:7]].append(row["paired_o"])
    blocks = [(sum(diff),len(diff)) for diff in clusters.values()]
    if not blocks:
        return None
    counts = len(blocks)
    sampler = np.random.default_rng(124).integers(0,counts,size=(10000,counts))
    total,length = np.array(blocks).T
    means = total[sampler].sum(axis=1)/length[sampler].sum(axis=1)
    return [round(float(x),6) for x in np.quantile(means,(.05,.95))]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year",type=int,choices=YEARS)
    parser.add_argument("--wait-archives",type=int,default=0)
    args = parser.parse_args()
    coverage, regular, sessions = collect(args.year,args.wait_archives)
    (HERE / f"{args.year}-COVERAGE.json").write_text(json.dumps(coverage,indent=2)+"\n",encoding="utf-8")
    result = score(coverage,regular,sessions) if coverage["release_coverage_gate"] else {}
    (HERE / f"{args.year}-SCREEN.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
