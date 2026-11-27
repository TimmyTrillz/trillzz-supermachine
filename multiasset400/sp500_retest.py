"""Check cash-session coverage before replaying the frozen S&P continuation."""
import argparse
from collections import Counter
from datetime import date, timedelta
from itertools import groupby
import json
import os
from pathlib import Path
import time

import numpy as np

from portfolio_tape import HERE, OPENING, ROOT, US_CLOSURES, bars, clock, execute, read_month
from portfolio_tape import allowed_news, screen, sha, signal_for, tape
from confirmed import CASH_CLOSURES
from portfolio_score import replay
from score import lots_for

YEAR_STARTS = {"2020": date(2020, 1, 2), "2021": date(2021, 1, 4), "2022": date(2022, 1, 3),
               "2025": date(2025, 1, 2), "2026": date(2026, 1, 2)}
NEWS_FILES = {
    "2020": OPENING / "NEWS-2020-2021.csv",
    "2021": OPENING / "NEWS-2020-2021.csv",
    "2022": OPENING / "NEWS-2022-SP500.csv",
    "2025": ROOT / "artifacts/stellar-news.csv",
    "2026": ROOT / "artifacts/stellar-news.csv",
    "november": HERE / "fresh/news-2026-11.csv",
}
OPEN, EXIT = 570, 945
STRESS_LATENCY_MS = 1000


def scheduled_days(label):
    if label == "november":
        return list(screen.days(date(2026, 11, 2), date(2026, 11, 26)))
    first = YEAR_STARTS[label]
    closures = US_CLOSURES | CASH_CLOSURES | {"2022-07-04", "2022-09-05", "2025-07-03"}
    days = [d for d in screen.days(first, date(first.year, 10, 1)) if str(d) not in closures]
    if len(days) < 180 or days[0] != first:
        raise ValueError(f"Missing fixed schedule for {label}")
    return days[:180]


def quote_coverage(session, completed, day):
    if session is None or len(session[0]) == 0:
        return ("no_quotes",)
    tick_times = session[0]
    defects = []
    at = clock(day, EXIT)[1]
    end = int(np.searchsorted(tick_times, at + STRESS_LATENCY_MS))
    if end == len(tick_times) or tick_times[end] - at > 30_000:
        defects.append("no_timely_exit_quote")
    if completed.slice(OPEN, EXIT) is None:
        defects.append("missing_m15_bars")
    if np.diff(tick_times[:min(end + 1, len(tick_times))]).max(initial=0) > 180_000:
        defects.append("intraday_tick_gap")
    return tuple(defects)


def prepare(label, wait_archives, feed):
    days = scheduled_days(label)
    path_news = NEWS_FILES[label]
    news = [screen.sealed_news(path_news)]
    terminal = (Path(os.environ["APPDATA"]) / "MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075"
                / "bases/MetaQuotes-Demo/ticks/US500")
    logs, sources, candidates = [], [], []
    ticks = 0
    for (year, month), chunk in groupby(days, key=lambda d: (d.year, d.month)):
        batch = list(chunk)
        path = (terminal / f"{year}{month:02}.tkc" if feed == "metaquotes" else
                OPENING / "histdata" / f"SPXUSD_{year}{month:02}.zip")
        deadline = time.monotonic() + wait_archives
        while not path.is_file() and time.monotonic() < deadline:
            time.sleep(2)
        if not path.is_file():
            sources.append(dict(file=path.name, missing=True))
            logs.extend(dict(date=str(d), defects=["missing_archive"], state="unobserved") for d in batch)
            continue
        if feed == "metaquotes":
            quotes, meta = tape(path, "US500", {d: (clock(d, OPEN)[1], clock(d, EXIT + 1)[1])
                                               for d in batch})
        else:
            quotes, meta = read_month(path, batch, lambda d: (
                clock(d, OPEN)[0], clock(d, EXIT + 1)[0]))
        sources.append(meta)
        for day in batch:
            session = quotes.get(day)
            completed = bars(session, OPEN, day) if session is not None else None
            defects = quote_coverage(session, completed, day)
            row = dict(date=str(day), defects=defects, state="unobserved")
            if "missing_m15_bars" in defects:
                row["missing_bar_starts"] = [m for m in range(OPEN, EXIT, 15)
                                              if m not in completed.table]
            logs.append(row)
            if session is not None:
                ticks += len(session[0])
            if session is None:
                continue
            state, signal = signal_for("sp500", session, completed, day)
            row["state"] = "no_setup" if state == "observed" else state
            if signal is not None:
                minute, side, stop = signal
                news_state = allowed_news(day, minute, news, exit_minute=EXIT)
                row.update(signal=signal, state=news_state)
                if news_state == "clear":
                    candidates.append((row, session, day, minute, side, stop))
        print(label, path.name, len(batch), sum(not r["defects"] for r in logs), "complete so far", flush=True)
    coverage = dict(label=label, feed=feed, first=str(days[0]), end=str(days[-1]), scheduled=len(days),
                    complete=sum(not row["defects"] for row in logs), ticks=ticks, sources=sources,
                    defects=dict(Counter(d for row in logs for d in row["defects"])),
                    sessions=logs, inputs={p.name: sha(p) for p in (
                        HERE / "SP500-RETEST-PROTOCOL.md", HERE / "PORTFOLIO-PROTOCOL.md",
                        HERE / "portfolio_tape.py", HERE / "portfolio_score.py", HERE / "collect.py",
                        OPENING / "confirmed.py", OPENING / "run.py", path_news)})
    return days, coverage, candidates


def score(days, candidates):
    fills = []
    for row, session, day, minute, side, stop in candidates:
        tick_fill = execute("US500", session, clock(day, minute)[1], clock(day, EXIT)[1],
                            side, stop, "stress")
        if tick_fill:
            fills.append(dict(date=str(day), leg="sp500", minute=minute, stop=stop, **tick_fill))
            row["state"] = "executable"
        else:
            row["state"] = "no_fill"
    results = {}
    strings = list(map(str, days))
    for minimum in (.01, .10):
        strict = replay(fills, strings, minimum)
        diagnostic = replay(fills, strings, minimum, challenge=False)
        assumed_lots = [(f, lots_for(f | {"margin_per_lot": f["margin_per_lot"] * 10 / 25}, 50., minimum))
                        for f in fills]
        results[f"{minimum:.2f}"] = dict(
            fixed=strict, full_diagnostic=diagnostic,
            all_positive_observed_pnl=round(sum(lot * f["pnl"] for f, lot in assumed_lots if f["pnl"] > 0), 2),
            eligible_at_full_risk=[f["date"] for f, lot in assumed_lots if lot])
    return dict(results=results, fills=fills)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("label", choices=NEWS_FILES)
    parser.add_argument("--feed", choices=("histdata", "metaquotes"))
    parser.add_argument("--wait-archives", type=int, default=0)
    args = parser.parse_args()
    feed = args.feed or ("metaquotes" if args.label == "november" else "histdata")
    if args.label == "november" and feed != "metaquotes":
        parser.error("The November cutoff uses the local broker proxy")
    days, coverage, candidates = prepare(args.label, args.wait_archives, feed)
    suffix = "-METAQUOTES" if args.label != "november" and feed == "metaquotes" else ""
    prefix = HERE / f"SP500-RETEST-{args.label.upper()}{suffix}"
    Path(f"{prefix}-COVERAGE.json").write_text(json.dumps(coverage, indent=2) + "\n", encoding="utf-8")
    result = score(days, candidates)
    Path(f"{prefix}-RESULTS.json").write_text(json.dumps(
        result | {"coverage": coverage}, indent=2) + "\n", encoding="utf-8")
