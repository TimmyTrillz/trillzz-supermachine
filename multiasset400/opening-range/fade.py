"""Replay a failed opening-range break in the reverse direction."""
import argparse
from collections import Counter
from datetime import date
from itertools import groupby
import json
import time

import numpy as np

from confirmed import HERE, CASH_CLOSURES, read_month, score
import run as prior

CALENDARS = {"2016": "2016", "2017": "2017", "2018": "2018", "2021": "2020-2021"}
HOLIDAYS = CASH_CLOSURES | {
    "2016-01-01", "2016-01-18", "2016-02-15", "2016-03-25", "2016-05-30",
    "2016-07-04", "2016-09-05",
    "2017-01-02", "2017-01-16", "2017-02-20", "2017-04-14", "2017-05-29",
    "2017-07-03", "2017-07-04", "2017-09-04",
    "2018-01-01", "2018-01-15", "2018-02-19", "2018-03-30", "2018-05-28",
    "2018-07-03", "2018-07-04", "2018-09-03",
}


def failure(session, bars, day, signal):
    minute, direction, volatility = signal
    _, high, low, _ = bars.table[570]
    _, break_high, break_low, _ = bars.table[minute - 15]
    edge, opposite = (high, low) if direction == 1 else (low, high)
    excursion = break_high if direction == 1 else -break_low
    times, bid, ask = session

    for start in range(minute, minute + 60, 5):
        at, until = (prior.clock(day, m)[1] for m in (start, start + 5))
        i, j = np.searchsorted(times, (at, until))
        if (j - i < 6 or times[i] - at > 60_000 or until - times[j - 1] > 60_000
                or np.diff(times[i:j]).max() > 180_000):
            return "incomplete_reversal_bars", None
        mids = (bid[i:j] + ask[i:j]) / 2
        excursion = max(excursion, float(np.max(direction * mids)))
        op, close = mids[0], mids[-1]
        if direction * (close - opposite) <= 0:
            return "closed_through_opposite_edge", None
        if direction * (edge - close) >= .10 * volatility and direction * (op - close) > 0:
            distance = max(8., volatility, excursion - direction * close + .15 * volatility)
            return "reversed", (start + 5, -direction, distance)
    return "held_break_or_no_reversal_candle", None


def replay(year, wait_archives):
    calendar = CALENDARS[year]
    days = [day for day in prior.screen.days(date(int(year), 1, 1), date(int(year), 10, 1))
            if str(day) not in HOLIDAYS]
    news_path = HERE / f"NEWS-{calendar}.csv"
    calendars = [prior.screen.sealed_news(news_path)]
    logs, sources, trades = [], [], []
    quote_count = 0

    for (y, month), chunk in groupby(days, key=lambda d: (d.year, d.month)):
        path = HERE / "histdata" / f"NSXUSD_{y}{month:02}.zip"
        deadline = time.monotonic() + wait_archives
        while not path.is_file() and time.monotonic() < deadline:
            time.sleep(3)
        if not path.is_file():
            raise FileNotFoundError(path)
        month_days = list(chunk)
        sessions, metadata = read_month(path, month_days)
        sources.append(metadata)

        for day in month_days:
            info = {"date": str(day)}
            logs.append(info)
            session = sessions.get(day)
            exit_at = prior.clock(day, prior.EXIT)[1]
            if session is None:
                info["status"] = "no_quotes"
                continue
            quote_count += len(session[0])
            bars = prior.bars(session, 480, day)
            if not any(bars.slice(t - 120, t) is not None for t in (600, 615, 630)):
                info["status"] = "incomplete_signal_bars"
                continue
            signal = prior.first_signal(bars)
            if signal is None:
                info["status"] = "no_original_break"
                continue
            status, setup = failure(session, bars, day, signal)
            info.update(status=status, original_time=signal[0], original_direction=signal[1])
            if setup is None:
                continue
            minute, side, stop = setup
            news = prior.allowed_news(day, minute, calendars)
            info.update(entry_time=minute, side=side, stop=stop, news=news, fills=[])
            if news != "clear":
                continue
            for mode in prior.MODES:
                fill = prior.execute("USTEC", session, prior.clock(day, minute)[1],
                                     exit_at, side, stop, mode)
                if fill:
                    trades.append(dict(date=str(day), mode=mode, time=minute, stop=stop, **fill))
                    info["fills"].append(mode)
        print(year, month, len(sessions), len(trades), flush=True)

    first_complete = next(date.fromisoformat(row["date"]) for row in logs if row["status"]
                          not in ("no_quotes", "incomplete_signal_bars"))
    trial_days = [d for d in days if d >= first_complete]
    inputs = [HERE / "FADE-PROTOCOL.md", HERE / "fade.py", HERE / "confirmed.py",
              HERE / "run.py", HERE.parent / "collect.py",
              HERE.parent / "fresh/replay.py", news_path]
    if year == "2016":
        inputs.append(HERE / "FADE-EXTENSION.md")
    return dict(year=year, rows=len(trial_days), quotes=quote_count, sources=sources,
                provenance={p.name: prior.sha(p) for p in inputs},
                status_counts=dict(Counter(row["status"] for row in logs)),
                day_log=logs, fill_ledger=trades, results=score(trades, trial_days))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year", choices=CALENDARS)
    parser.add_argument("--wait-archives", type=int, default=0)
    args = parser.parse_args()
    result = replay(args.year, args.wait_archives)
    output = HERE / f"FADE-{args.year}-RESULTS.json"
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
