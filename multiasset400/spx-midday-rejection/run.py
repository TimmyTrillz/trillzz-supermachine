"""Test one frozen S&P reversal with independent signal and bracket logic."""
from collections import Counter, defaultdict
from datetime import date
from itertools import groupby
import json
import os
from pathlib import Path
import sys

import numpy as np

FOLDER = Path(__file__).resolve().parent
sys.path.insert(0, str(FOLDER.parent))
from sp500_retest import EXIT, NEWS_FILES, OPEN, OPENING, allowed_news, bars
from sp500_retest import clock, quote_coverage, read_month, scheduled_days, screen, sha, tape
from portfolio_score import replay
from score import lots_for


def five_minutes(day, session):
    t, bid, ask = session
    minutes = range(720, 906, 5)
    bounds = [clock(day, m)[1] for m in minutes]
    offsets = np.searchsorted(t, bounds)
    table = {}
    for minute, a, z, i, j in zip(minutes, bounds, bounds[1:], offsets, offsets[1:]):
        if (j - i < 6 or t[i] - a > 60_000 or z - t[j - 1] > 60_000
                or np.diff(t[i:j]).max() > 180_000):
            continue
        mid = (bid[i:j] + ask[i:j]) / 2
        table[minute+5] = dict(op=mid[0], close=mid[-1], high=max(mid), low=min(mid),
                              ask_high=max(ask[i:j]), bid_low=min(bid[i:j]))
    return table


def rejection(table):
    times = range(725, 811, 5)
    if any(m not in table for m in times):
        return "missing_range_bars", None
    baseline = [table[m] for m in times]
    high = max(b["high"] for b in baseline)
    low = min(b["low"] for b in baseline)
    scale = float(np.median([b["high"] - b["low"] for b in baseline]))
    outside, reentry, padding = max(.25, .20*scale), max(.25, .10*scale), max(.25, .15*scale)
    attempt = None
    previous = table[810]["close"]
    seen_break = False
    for minute in range(815, 901, 5):
        b = table.get(minute)
        if b is None:
            return "missing_watch_bar", None
        close = b["close"]
        if attempt:
            seed, side, adverse = attempt
            adverse = max(adverse, b["ask_high"]) if side == -1 else min(adverse, b["bid_low"])
            inside = (low < close <= high-reentry if side == -1 else low+reentry <= close < high)
            if inside and side * (close - b["op"]) > 0:
                return "rejection", dict(minute=minute, side=side, stop_level=adverse-side*padding,
                                         midpoint=(high+low)/2, breakout_minute=seed)
            opposite = close <= low if side == -1 else close >= high
            attempt = None if opposite or minute-seed >= 15 else (seed, side, adverse)
        if attempt is None and low <= previous <= high:
            if close >= high+outside:
                attempt = minute, -1, b["ask_high"]
            elif close <= low-outside:
                attempt = minute, 1, b["bid_low"]
            seen_break |= attempt is not None
        previous = close
    return ("break_no_rejection" if seen_break else "no_buffered_break"), None


def stressed_bracket(day, session, setup):
    times, bids, asks = session
    trigger, cutoff = (clock(day, m)[1] for m in (setup["minute"], EXIT))
    i, j = np.searchsorted(times, (trigger+1000, cutoff+1000))
    if j >= len(times) or i >= j or times[i]-trigger > 30_000 or times[j]-cutoff > 30_000:
        return "quote_timing", None
    side = setup["side"]
    spread = float(asks[i]-bids[i])
    residual = max(.07, .7*spread)
    entry = float(asks[i] if side == 1 else bids[i]) + side*residual
    stop = max(2., side*(entry-setup["stop_level"]))
    reward = side*(setup["midpoint"]-entry)
    if spread > .25*stop:
        return "spread_filter", None
    if reward < stop:
        return "midpoint_under_1r", None

    mark = side*((bids if side == 1 else asks)[i:j+1]-entry)
    out, pnl, reason = j-i, mark[-1]-residual, "time"
    for hit in np.flatnonzero((mark <= -stop) | (mark >= reward)):
        if times[i+hit] >= cutoff:
            break
        delayed = min(j, np.searchsorted(times, times[i+hit]+1000))-i
        if mark[hit] <= -stop:
            out, pnl, reason = delayed, mark[delayed]-residual, "stop"
            break
        if mark[delayed] >= reward:
            out, pnl, reason = delayed, reward, "target"
            break
    if np.diff(times[i:i+out+1]).max(initial=0) > 180_000:
        return "missing_execution_path", None

    exit_index = i+out
    midpoint_in = (bids[i]+asks[i])/2
    midpoint_out = (bids[exit_index]+asks[exit_index])/2
    drift_at = min(j, np.searchsorted(times, times[i]+30*60_000))
    drift_midpoint = (bids[drift_at]+asks[drift_at])/2
    return "executable", dict(date=str(day), leg="sp500", **setup, stop_distance=float(stop),
        reward_distance=float(reward), spread=spread, side_mid_30=float(side*(drift_midpoint-midpoint_in)),
        midpoint_pnl=float(10*side*(midpoint_out-midpoint_in)), pnl=float(10*pnl),
        low=float(10*min(mark[:out+1].min(), pnl, 0.)),
        margin_per_lot=float(entry*10/10), risk=float(10*(1.12*stop+2*residual)),
        entry_ms=int(times[i]), exit_ms=int(times[exit_index]), quick=bool(times[exit_index]-times[i]<=30_000),
        reason=reason)


def screen_window(year, recovery):
    days = scheduled_days(year)
    alternate = set(recovery["alternate"])
    news = [screen.sealed_news(NEWS_FILES[year])]
    terminal = (Path(os.environ["APPDATA"]) / "MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075"
                / "bases/MetaQuotes-Demo/ticks/US500")
    events, ledger, sources = [], [], []
    for (y, m), bucket in groupby(days, key=lambda d: (d.year, d.month)):
        batch = list(bucket)
        hist, source = read_month(OPENING / "histdata" / f"SPXUSD_{y}{m:02}.zip", batch,
                                  lambda d: (clock(d, OPEN)[0], clock(d, EXIT+1)[0]))
        sources.append(source)
        backup_days = [d for d in batch if str(d) in alternate]
        if backup_days:
            actual, source = tape(terminal / f"{y}{m:02}.tkc", "US500", {
                d: (clock(d, OPEN)[1], clock(d, EXIT+1)[1]) for d in backup_days})
            hist.update(actual)
            sources.append(source)
        for d in batch:
            q = hist.get(d)
            if q is None or quote_coverage(q, bars(q, OPEN, d), d):
                raise ValueError(f"Recovered session no longer verifies on {d}")
            state, setup = rejection(five_minutes(d, q))
            if setup is not None:
                state = allowed_news(d, setup["minute"], news, exit_minute=EXIT)
                if state == "clear":
                    state, fill = stressed_bracket(d, q, setup)
                    if fill is not None:
                        ledger.append(fill)
            events.append(dict(date=str(d), status=state, setup=setup))
        print(year, m, len(events), len(ledger), flush=True)

    accounts = {}
    dates = list(map(str, days))
    for minimum in (.01,.10):
        priced = [(r, lots_for(r | {"margin_per_lot":r["margin_per_lot"]*10/25}, 50., minimum))
                  for r in ledger]
        priced = [(r, lot) for r, lot in priced if lot]
        pnl = [r["pnl"]*lot for r, lot in priced]
        accounts[f"{minimum:.2f}"] = dict(strict=replay(ledger, dates, minimum),
            diagnostic=replay(ledger, dates, minimum, challenge=False), fills_at_fixed_risk=len(priced),
            wins=sum(v>0 for v in pnl), fixed_risk_net=round(sum(pnl),2),
            fixed_risk_matched_mid=round(sum(r["midpoint_pnl"]*lot for r, lot in priced),2),
            fixed_risk_winners_only=round(sum(v for v in pnl if v>0),2),
            signed_mid_30_average=round(float(np.mean([r["side_mid_30"] for r, _ in priced])),4) if priced else None)
    return dict(year=year, scheduled=len(days), sources=sources,
        provenance={f.name:sha(f) for f in (FOLDER/"PROTOCOL.md",Path(__file__),NEWS_FILES[year])},
        statuses=dict(Counter(r["status"] for r in events)), events=events, ledger=ledger, accounts=accounts)


if __name__ == "__main__":
    recovery = json.loads((FOLDER.parent / "SP500-RETEST-RECOVERED.json").read_text(encoding="utf-8"))
    for year in ("2025", "2026"):
        result = screen_window(year, recovery["cohorts"][year])
        (FOLDER / f"{year}-SCREEN.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
