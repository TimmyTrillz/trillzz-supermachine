"""Build stressed bid/ask ledgers for the frozen cross-market trial."""
import argparse
from collections import Counter
from datetime import date, datetime, time as wall_time, timedelta
from itertools import groupby
import json
import os
from pathlib import Path
import sys
import time
from zoneinfo import ZoneInfo

import numpy as np

from collect import HERE, ROOT, NY, bars, clock, efficiency, execute, move, screen, tape

OPENING = HERE / "opening-range"
sys.path.insert(0, str(OPENING))
from confirmed import read_month
from fade import failure
from run import allowed_news, first_signal, sha

LONDON = ZoneInfo("Europe/London")
LEGS = {"gold": ("XAUUSD", "XAUUSD"), "sp500": ("US500", "SPXUSD"),
        "nasdaq": ("USTEC", "NSXUSD")}
COHORTS = {"development": 2026, "2014": 2014, "2015": 2015}
US_CLOSURES = {
    "2014-01-01", "2014-01-20", "2014-02-17", "2014-04-18", "2014-05-26",
    "2014-07-03", "2014-07-04", "2014-09-01",
    "2015-01-01", "2015-01-19", "2015-02-16", "2015-04-03", "2015-05-25",
    "2015-07-03", "2015-09-07",
} | {row.split(",", 1)[0] for row in (ROOT / "cash-open-study/nyse-closures.csv")
     .read_text(encoding="utf-8-sig").splitlines()[1:]}
UK_CLOSURES = {
    "2014-01-01", "2014-04-18", "2014-04-21", "2014-05-05", "2014-05-26", "2014-08-25",
    "2015-01-01", "2015-04-03", "2015-04-06", "2015-05-04", "2015-05-25", "2015-08-31",
    "2026-01-01", "2026-04-03", "2026-04-06", "2026-05-04", "2026-05-25", "2026-08-31",
}


def london_shift(day):
    translated = datetime.combine(day, wall_time(8), LONDON).astimezone(NY)
    return 480 - (translated.hour * 60 + translated.minute)


def gold_pullback(b, shift):
    anchor = 510 - shift
    series = b.slice(anchor - 120, anchor)
    if series is None:
        return None
    scale = float(np.median(series[:, 1] - series[:, 2]))
    impulse = move(series[-6:])
    if scale <= 0 or abs(impulse) < 1.30 * scale or efficiency(series[-6:]) < .50:
        return None
    side = 1 if impulse > 0 else -1
    end = side * series[-1, 3]
    distance = abs(impulse)
    adverse = end
    for minute in range(anchor + 15, 616 - shift, 15):
        candle = b.table.get(minute - 15)
        if candle is None:
            break
        op, high, low, close = candle
        adverse = min(adverse, low if side == 1 else -high)
        depth = end - adverse
        if depth > .65 * distance:
            break
        if (depth >= .25 * distance and side * close >= end - .25 * distance
                and side * (close - op) >= .25 * scale
                and (high - close if side == 1 else close - low) <= .35 * (high - low)):
            return minute, side, float(max(1., 1.25 * scale, side * close - adverse + .15 * scale))
    return None


def sp500_continuation(b, *, require_shallow=True):
    morning = b.slice(570, 690)
    midday = b.slice(690, 795)
    if morning is None or midday is None:
        return None
    scale = float(np.median(morning[:, 1] - morning[:, 2]))
    impulse = move(morning)
    if scale <= 0 or abs(impulse) < 1.30 * scale or efficiency(morning) < .50:
        return None
    side = 1 if impulse > 0 else -1
    high, low = midday[:, 1].max(), midday[:, 2].min()
    edge, adverse = (high, low) if side == 1 else (-low, -high)
    if high - low > abs(impulse) or (require_shallow
            and adverse < side * morning[0, 0] + .50 * abs(impulse)):
        return None
    threshold = edge + .10 * scale
    for minute in range(810, 886, 15):
        pair = b.slice(minute - 30, minute)
        if pair is None:
            break
        op, top, bottom, close = pair[1]
        if (side * close >= threshold and side * pair[0, 3] <= threshold
                and side * (close - op) >= .35 * scale):
            distance = side * close - (bottom if side == 1 else -top)
            return minute, side, float(max(2., 1.30 * scale, distance + .15 * scale))
    return None


def interval(day, leg):
    if leg == "gold":
        shift = london_shift(day)
        return 390 - shift, 690 - shift
    return (480, 870) if leg == "nasdaq" else (570, 945)


def dates_for(cohort):
    year = COHORTS[cohort]
    days = list(screen.days(date(year, 1, 2), date(year, 10, 1)))
    if cohort != "development":
        end = [d for d in days if str(d) not in US_CLOSURES][179]
        days = [d for d in days if d <= end]
    return days


def signal_for(leg, q, b, day):
    if leg == "gold":
        shift = london_shift(day)
        if b.slice(390 - shift, 510 - shift) is None:
            return "missing_signal_bars", None
        return "observed", gold_pullback(b, shift)
    if leg == "sp500":
        if b.slice(570, 795) is None:
            return "missing_signal_bars", None
        return "observed", sp500_continuation(b)
    if b.slice(570, 585) is None or not any(
            b.slice(t - 120, t) is not None for t in (600, 615, 630)):
        return "missing_signal_bars", None
    signal = first_signal(b)
    state, trade = failure(q, b, day, signal) if signal else ("no_original_break", None)
    return ("missing_signal_bars" if state == "incomplete_reversal_bars" else state), trade


def collect(cohort, leg, wait_archives):
    days = dates_for(cohort)
    local = cohort == "development"
    broker, hist = LEGS[leg]
    calendar = ROOT / "artifacts/stellar-news.csv" if local else OPENING / f"NEWS-{cohort}.csv"
    news = [screen.sealed_news(calendar)]
    term = (Path(os.environ["APPDATA"]) / "MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075"
            / "bases/MetaQuotes-Demo/ticks" / broker)
    fills, logs, sources = [], [], []
    ticks = 0
    holidays = UK_CLOSURES if leg == "gold" else US_CLOSURES
    for (year, month), month_days in groupby(days, key=lambda d: (d.year, d.month)):
        scheduled = []
        for d in month_days:
            if str(d) in holidays:
                logs.append(dict(date=str(d), status="market_closed"))
            else:
                scheduled.append(d)
        path = (term / f"{year}{month:02}.tkc" if local
                else OPENING / "histdata" / f"{hist}_{year}{month:02}.zip")
        deadline = time.monotonic() + wait_archives
        while not path.is_file() and time.monotonic() < deadline:
            time.sleep(2)
        if not path.is_file():
            sources.append(dict(file=path.name, missing=True))
            logs.extend(dict(date=str(d), status="missing_archive") for d in scheduled)
            continue
        bounds = {d: interval(d, leg) for d in scheduled}
        if local:
            quotes, meta = tape(path, broker, {d: (clock(d, a)[1], clock(d, z + 1)[1])
                                                for d, (a, z) in bounds.items()})
        else:
            quotes, meta = read_month(path, scheduled, lambda d: (
                clock(d, bounds[d][0])[0], clock(d, bounds[d][1] + 1)[0]))
        sources.append(meta)
        for d in scheduled:
            q = quotes.get(d)
            a, z = bounds[d]
            if q is None:
                logs.append(dict(date=str(d), status="no_quotes"))
                continue
            ticks += len(q[0])
            state, trade = signal_for(leg, q, bars(q, a, d), d)
            if trade is None:
                logs.append(dict(date=str(d), status=state if state != "observed" else "no_setup"))
                continue
            minute, side, stop = trade
            news_state = allowed_news(d, minute, news, exit_minute=z)
            fill = (execute(broker, q, clock(d, minute)[1], clock(d, z)[1], side, stop, "stress")
                    if news_state == "clear" else None)
            logs.append(dict(date=str(d), status=("executable" if fill else
                             "no_fill" if news_state == "clear" else news_state), minute=minute))
            if fill:
                fills.append(dict(date=str(d), leg=leg, minute=minute, stop=stop, **fill))
        print(cohort, leg, f"{year}-{month:02}", len(quotes), len(fills), flush=True)
    return dict(cohort=cohort, leg=leg, ticks=ticks, sources=sources, calendar=sha(calendar),
                protocol=sha(HERE / "PORTFOLIO-PROTOCOL.md"),
                days=list(map(str, days)), status=dict(Counter(x["status"] for x in logs)),
                day_log=sorted(logs, key=lambda x: x["date"]), stressed_fills=fills)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("cohort", choices=COHORTS)
    p.add_argument("leg", choices=LEGS)
    p.add_argument("--wait-archives", type=int, default=0)
    args = p.parse_args()
    result = collect(args.cohort, args.leg, args.wait_archives)
    out = HERE / f"PORTFOLIO-{args.cohort.upper()}-{args.leg.upper()}.json"
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
