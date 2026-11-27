"""Replay one gold rejection beside the saved frozen Nasdaq stream."""
import argparse
from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from itertools import groupby
import json
import lzma
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "nasdaq-regime"))
from replay_regime import OPENING, allowed_news, bars, clock, execute, read_month, replay, screen, sha

ONE_DAY = timedelta(days=1)
GOLD = "gold_rejection"
EXIT = 870
FEES = {"stellar_lite_per_side": None, "opening_formula": .000016}
DUKASCOPY = OPENING / "histdata" / "dukascopy-xauusd"
TICK = np.dtype([("ms", ">u4"), ("ask", ">u4"), ("bid", ">u4"),
                 ("ask_volume", ">f4"), ("bid_volume", ">f4")])


def source_day(day):
    # HistData partitions archives at fixed EST midnight, including during US DST.
    start = int(datetime.combine(day, time(5), timezone.utc).timestamp() * 1000)
    return start, start + 86_400_000


def active_quotes(tapes, day, start_minute, end_minute, *, overnight=False):
    start_day = day - ONE_DAY if overnight else day
    start, end = clock(start_day, start_minute)[1], clock(day, end_minute)[1]
    chunks = [[], [], []]
    for source_date in (start_day - ONE_DAY, start_day, day) if overnight else (day - ONE_DAY, day):
        q = tapes.get(source_date)
        if q is None:
            continue
        a, b = np.searchsorted(q[0], (start, end))
        if a != b:
            for pieces, array in zip(chunks, q):
                pieces.append(array[a:b])
    if chunks[0]:
        return tuple(np.concatenate(pieces) for pieces in chunks)


def prior_levels(tapes, day):
    q = active_quotes(tapes, day, 1080, 1020, overnight=True)
    if q is None:
        return None
    times, bid, ask = q
    start = clock(day - ONE_DAY, 1080)[1]
    end = clock(day, 1020)[1]
    if (times[0] - start > 900_000 or end - times[-1] > 900_000
            or np.diff(times).max(initial=0) > 1_200_000):
        return None
    mid = (bid + ask) / 2
    return float(mid.max()), float(mid.min())


def signal(q, day, levels):
    if levels is None:
        return "missing_prior_levels", None
    if q is None:
        return "missing_current_quotes", None
    table = bars(q, 390, day)
    early = table.slice(390, 510)
    if early is None:
        return "incomplete_signal_bars", None
    scale = float(np.median(early[:, 1] - early[:, 2]))
    top, bottom = levels
    buffer = .10 * scale
    previous = early[-1, 3]
    for minute in range(510, 720, 15):
        candle = table.table.get(minute)
        if candle is None:
            return "incomplete_signal_bars", None
        opening, high, low, close = candle
        swept_high = high >= top + buffer
        swept_low = low <= bottom - buffer
        if bottom <= previous <= top and bottom + buffer <= close <= top - buffer:
            if swept_high and not swept_low and opening - close >= .25 * scale:
                return "signal", (minute + 15, -1, max(1., scale, high - close + .15 * scale))
            if swept_low and not swept_high and close - opening >= .25 * scale:
                return "signal", (minute + 15, 1, max(1., scale, close - low + .15 * scale))
        previous = close
    return "no_signal", None


def baseline(year):
    if year == 2016:
        path = HERE.parent / "nasdaq-regime/Q4-2016.json"
        ledger_key = "routed"
        news = path.parent / "NEWS-2016Q4.csv"
    else:
        path = HERE.parent / "quiet-gap/Q4-2017.json"
        ledger_key = "frozen"
        news = path.parent / "NEWS-2017Q4.csv"
    saved = json.loads(path.read_text(encoding="utf-8"))
    return path, news, saved["dates"], saved["ledger"][ledger_key]


def account_results(rows, reference, dates, minimum):
    nasdaq = replay(reference, dates, minimum, challenge=False)
    gold = replay(rows, dates, minimum, challenge=False)
    combined = replay(reference + rows, dates, minimum, challenge=False)
    gap = nasdaq["maximum_gap"]
    fills = [row for row in combined["trades"]
             if row["leg"] == GOLD and gap["start"] < row["date"] < gap["end"]]
    fees = {(row["date"], row["entry_ms"]): row["fee"] for row in rows}
    return dict(nasdaq=nasdaq, gold=gold, combined=combined, fills_inside_nasdaq_gap=fills,
                gold_commissions=round(sum(
                    row["lot"] * fees[row["date"], row["entry_ms"]] for row in gold["trades"]), 4))


def histdata_tapes(year):
    start, end = date(year, 9, 1), date(year + 1, 1, 1)
    days = [start + timedelta(days=i) for i in range((end-start).days)]
    tapes, sources = {}, []
    for (y, m), month in groupby(days, key=lambda d: (d.year, d.month)):
        path = OPENING / "histdata" / f"XAUUSD_{y}{m:02}.zip"
        q, source = read_month(path, list(month), source_day)
        tapes.update(q)
        sources.append(source)
    return tapes, sources


def dukascopy_tapes(dates, warmup):
    sessions = [date.fromisoformat(d) for d in dates] + [warmup]
    days = sorted({d for session in sessions for d in (session, session - ONE_DAY)})
    tapes, sources = {}, []
    for day in days:
        path = DUKASCOPY / f"{day}.bi5"
        if not path.is_file():
            sources.append(dict(file=path.name, raw_records=0, absent=path.with_suffix(".absent").exists()))
            continue
        raw = lzma.decompress(path.read_bytes())
        records = np.frombuffer(raw, dtype=TICK)
        utc, broker = clock(day, 480)
        midnight = source_day(day)[0] - 18_000_000
        stamps = midnight + (broker - utc) + records["ms"].astype("int64")
        bid, ask = records["bid"] / 1_000., records["ask"] / 1_000.
        accepted = (bid > 1000.) & (ask >= bid)
        if np.any(np.diff(stamps) < 0) or np.any(records["ms"] >= 86_400_000):
            raise ValueError(f"Invalid tick clock for {day}")
        tapes[day] = stamps[accepted], bid[accepted], ask[accepted]
        sources.append(dict(file=path.name, raw_records=len(records), sha256=sha(path)))
    return tapes, sources


def screen_year(year, venue):
    saved_path, news, dates, reference = baseline(year)
    prior_day = date(year, 9, 30) if year == 2016 else date(year, 9, 29)
    tapes, sources = (histdata_tapes(year) if venue == "histdata"
                      else dukascopy_tapes(dates, prior_day))
    calendars = [screen.sealed_news(news)]
    levels = prior_levels(tapes, prior_day)
    fills = {profile: [] for profile in FEES}
    logs = []
    for label in dates:
        day = date.fromisoformat(label)
        q = active_quotes(tapes, day, 390, EXIT + 1)
        state, event = signal(q, day, levels)
        log = dict(date=label, prior_date=str(prior_day), levels=levels, state=state)
        logs.append(log)
        prior_day, levels = day, prior_levels(tapes, day)
        if event is None:
            continue
        minute, side, stop = event
        log.update(minute=minute, side=side, stop=stop)
        log["execution"] = allowed_news(day, minute, calendars, exit_minute=EXIT)
        if log["execution"] != "clear":
            continue
        for profile, fee in FEES.items():
            trade = execute("XAUUSD", q, clock(day, minute)[1], clock(day, EXIT)[1],
                            side, stop, "stress", opening_commission_rate=fee)
            if trade is None:
                log["execution"] = "unfilled"
            else:
                fills[profile].append(dict(date=label, time=minute, leg=GOLD, stop=stop, **trade))
    footprints = [[(row["date"], row["entry_ms"], row["exit_ms"], row["reason"])
                   for row in rows] for rows in fills.values()]
    if footprints[0] != footprints[1]:
        raise ValueError("Commission change affected quote execution")
    accounts = {profile: {f"{lot:.2f}": account_results(rows, reference, dates, lot)
                          for lot in (.01, .10)}
                for profile, rows in fills.items()}
    primary = accounts["stellar_lite_per_side"]["0.01"]
    coverage = dict(Counter(row["state"] for row in logs))
    executions = dict(Counter(row["execution"] for row in logs if "execution" in row))
    qualifies = (
        primary["gold"]["net"] > 0 and primary["combined"]["net"] > 0
        and primary["gold"]["status"] == primary["combined"]["status"] == "sample_ended"
        and primary["combined"]["maximum_gap"]["days"] < 30
        and bool(primary["fills_inside_nasdaq_gap"])
        and not any(key.startswith(("missing", "incomplete")) for key in coverage)
        and not any(key in executions for key in ("calendar_unavailable", "unfilled"))
    )
    return dict(year=year, venue=venue, dates=dates, coverage=coverage, executions=executions,
                logs=logs, quote_sources=sources, gold_fills=fills, accounts=accounts, qualifies=qualifies,
                provenance={p.name: sha(p) for p in (saved_path, news, Path(__file__),
                    HERE / "PROTOCOL.md", HERE.parent / "collect.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year", type=int, choices=(2016, 2017))
    parser.add_argument("--venue", choices=("histdata", "dukascopy"), default="histdata")
    args = parser.parse_args()
    output = screen_year(args.year, args.venue)
    suffix = "-DUKASCOPY" if args.venue == "dukascopy" else ""
    (HERE / f"Q4-{args.year}{suffix}.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(args.year, output["coverage"], output["executions"], "qualifies", output["qualifies"])
