"""Recent paired test of the frozen Nasdaq fade and opening-range sweeps."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from itertools import groupby
import json
import os
from pathlib import Path
import time

import numpy as np

from confirmed import read_month, score
from fade import failure
import run as prior

HERE = prior.HERE
LABELS = ("2025", "2026", "november")
VARIANTS = ("original", "combined", "sweep")


def sweep(session, bars, day):
    """Find the first directional reversal candle after an opening-edge sweep."""
    opening = bars.slice(570, 585)
    if opening is None:
        return None
    _, high, low, _ = opening[0]
    times, bid, ask = session
    minutes = range(595, 691, 5)
    boundaries = [prior.clock(day, m)[1] for m in range(590, 691, 5)]
    offsets = np.searchsorted(times, boundaries)
    previous = None
    for minute, at, end, i, j in zip(minutes, boundaries, boundaries[1:], offsets, offsets[1:]):
        if (j - i < 6 or times[i] - at > 60_000 or end - times[j - 1] > 60_000
                or np.diff(times[i:j]).max() > 180_000):
            previous = None
            continue
        mids = (bid[i:j] + ask[i:j]) / 2
        before, previous = previous, mids[-1]
        if minute < 600 or before is None or not low < before < high:
            continue
        last = minute - minute % 15
        window = bars.slice(last - 120, last)
        if window is None:
            continue
        scale = float(np.median(window[:, 1] - window[:, 2]))
        if scale <= 0 or not .5 * scale <= high - low <= 3 * scale:
            continue
        op, top, bottom, close = mids[0], float(mids.max()), float(mids.min()), mids[-1]
        width = top - bottom
        if width <= 0 or not low < close < high:
            continue
        if (top >= high + .30 * scale and bottom > low and close <= high - .10 * scale
                and op - close >= .45 * width and (close - bottom) <= .30 * width):
            return minute, -1, float(max(8., scale, top - close + .15 * scale))
        if (bottom <= low - .30 * scale and top < high and close >= low + .10 * scale
                and close - op >= .45 * width and (top - close) <= .30 * width):
            return minute, 1, float(max(8., scale, close - bottom + .15 * scale))
    return None


def choose(original, extra):
    if original is not None and (extra is None or original[0] <= extra[0]):
        return original, "original"
    return extra, "sweep" if extra else None


def dates_for(label):
    periods = {
        "2025": (date(2025, 1, 1), date(2025, 11, 1)),
        "2026": (date(2026, 1, 1), date(2026, 11, 1)),
        "november": (date(2026, 11, 2), date(2026, 11, 26)),
    }
    closures = {row.split(",", 1)[0] for row in
                (prior.ROOT / "cash-open-study/nyse-closures.csv").read_text(encoding="utf-8-sig").splitlines()[1:]}
    closures.add("2025-07-03")
    first, end = periods[label]
    return [d for d in prior.screen.days(first, end) if str(d) not in closures]


def ingest(feed, label, wait_archives):
    days = dates_for(label)
    calendars = prior.calendar_for(False)
    terminal = (Path(os.environ["APPDATA"]) / "MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075"
                / "bases/MetaQuotes-Demo/ticks/USTEC")
    trades, logs, sources = defaultdict(list), [], []
    quote_count = 0
    for (year, month), items in groupby(days, key=lambda d: (d.year, d.month)):
        batch = list(items)
        if feed == "histdata":
            path = HERE / "histdata" / f"NSXUSD_{year}{month:02}.zip"
            deadline = time.monotonic() + wait_archives
            while not path.is_file() and time.monotonic() < deadline:
                time.sleep(3)
        else:
            path = terminal / f"{year}{month:02}.tkc"
        if not path.is_file():
            sources.append(dict(file=path.name, missing=True))
            logs.extend(dict(date=str(d), status="archive_unavailable") for d in batch)
            continue
        if feed == "histdata":
            sessions, meta = read_month(path, batch)
        else:
            sessions, meta = prior.tape(path, "USTEC", {
                d: (prior.clock(d, 480)[1], prior.clock(d, prior.EXIT + 1)[1]) for d in batch})
        sources.append(meta)
        for day in batch:
            entry = {"date": str(day)}
            logs.append(entry)
            session = sessions.get(day)
            exit_at = prior.clock(day, prior.EXIT)[1]
            if session is None:
                entry["status"] = "no_quotes"
                continue
            quote_count += len(session[0])
            bars = prior.bars(session, 480, day)
            if bars.slice(570, 585) is None or not any(
                    bars.slice(t - 120, t) is not None for t in (600, 615, 630)):
                entry["status"] = "incomplete_signal_bars"
                continue
            seed = prior.first_signal(bars)
            state, first = failure(session, bars, day, seed) if seed else ("no_original_break", None)
            second = sweep(session, bars, day)
            both, source = choose(first, second)
            entry.update(status="covered", original_state=state, original=first, sweep=second,
                         combined_source=source, executions={})
            computed = {}
            for variant, event in zip(VARIANTS, (first, both, second)):
                if event is None:
                    continue
                if event not in computed:
                    minute, side, stop = event
                    news = prior.allowed_news(day, minute, calendars)
                    fills = []
                    if news == "clear":
                        for mode in prior.MODES:
                            fill = prior.execute("USTEC", session, prior.clock(day, minute)[1],
                                                 exit_at, side, stop, mode)
                            if fill:
                                fills.append(dict(date=str(day), mode=mode, time=minute, stop=stop, **fill))
                    computed[event] = news, fills
                news, fills = computed[event]
                trades[variant].extend(fills)
                entry["executions"][variant] = dict(news=news, modes=[r["mode"] for r in fills])
        print(feed, label, f"{year}-{month:02}", len(sessions), {k: len(v) for k, v in trades.items()}, flush=True)
    covered = next((date.fromisoformat(x["date"]) for x in logs if x["status"] == "covered"), None)
    trial_days = [d for d in days if covered is not None and d >= covered]
    inputs = [HERE / n for n in ("RECENT-FADE-PROTOCOL.md", "recent_fade.py", "fade.py", "confirmed.py", "run.py")]
    inputs += [HERE.parent / "collect.py", HERE.parent / "fresh/replay.py",
               HERE.parent / "fresh/news-2026-11.csv", prior.ROOT / "artifacts/stellar-news.csv"]
    return dict(feed=feed, label=label, rows=len(trial_days), quotes=quote_count,
                sources=sources, provenance={p.name: prior.sha(p) for p in inputs},
                status_counts=dict(Counter(x["status"] for x in logs)), day_log=logs,
                fill_ledger=trades, results={v: score(trades[v], trial_days) for v in VARIANTS} if trial_days else {})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("feed", choices=("metaquotes", "histdata"))
    parser.add_argument("label", choices=LABELS)
    parser.add_argument("--wait-archives", type=int, default=0)
    args = parser.parse_args()
    if args.feed == "histdata" and args.label == "november":
        parser.error("November uses the local tick archive")
    result = ingest(args.feed, args.label, args.wait_archives)
    result_path = HERE / f"RECENT-FADE-{args.feed.upper()}-{args.label.upper()}.json"
    result_path.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
