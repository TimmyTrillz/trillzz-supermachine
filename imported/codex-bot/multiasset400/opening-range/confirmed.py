"""Paired replay of the original and confirmed opening-range breaks."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from itertools import groupby
import json
import time
from zipfile import ZipFile

import numpy as np
import pandas as pd

import run as prior

START_END = {
    "development": ("2021-01-01", "2021-10-01", "2020-2021"),
    "2019": ("2019-01-01", "2019-10-01", "2019"),
    "2021Q4-2022H1": ("2021-10-01", "2022-07-01", "2021Q4-2022H1"),
}
CASH_CLOSURES = prior.HOLIDAYS_2020_2021 | {
    "2019-01-01", "2019-01-21", "2019-02-18", "2019-04-19", "2019-05-27",
    "2019-07-03", "2019-07-04", "2019-09-02", "2021-11-26",
    "2022-01-17", "2022-02-21", "2022-04-15", "2022-05-30", "2022-06-20",
}
HERE = prior.HERE


def read_month(path, days, utc_interval=None, *, minimum_bid=1000.):
    """Slice the fixed-width source clock before converting intraday milliseconds."""
    with ZipFile(path) as archive:
        member, = (n for n in archive.namelist() if n.lower().endswith(".csv"))
        with archive.open(member) as source:
            frame = pd.read_csv(source, header=None, usecols=(0, 1, 2))
    stamps = frame.pop(0).to_numpy(dtype="S18")
    bids, asks = (frame[col].to_numpy(dtype=float) for col in (1, 2))
    if np.any(stamps[1:] < stamps[:-1]):
        order = np.argsort(stamps, kind="stable")
        stamps, bids, asks = stamps[order], bids[order], asks[order]
    sessions = {}
    for day in days:
        boundaries = (utc_interval(day) if utc_interval else
                      [prior.clock(day, m)[0] for m in (480, prior.EXIT + 1)])
        source_times = [datetime.fromtimestamp(s / 1000, timezone.utc) - timedelta(hours=5)
                        for s in boundaries]
        a, b = np.searchsorted(stamps, np.array(
            [dt.strftime("%Y%m%d %H%M%S") + "000" for dt in source_times], dtype="S18"))
        bid, ask = bids[a:b], asks[a:b]
        valid = np.isfinite(bid) & np.isfinite(ask) & (bid > minimum_bid) & (ask >= bid)
        digits = stamps[a:b][valid].view(np.uint8).reshape(-1, 18)[:, 9:].astype(np.int32) - 48
        if not len(digits):
            continue
        if np.any((digits < 0) | (digits > 9)):
            raise ValueError(f"Invalid HistData clock in {path.name} on {day}")
        scale = np.array([36000000, 3600000, 600000, 60000, 10000, 1000, 100, 10, 1], dtype=np.int32)
        utc, broker = prior.clock(day, 480)
        midnight = boundaries[0] + broker - utc - (
            source_times[0].hour * 60 + source_times[0].minute) * 60_000
        ticks = midnight + (digits @ scale).astype(np.int64)
        sessions[day] = ticks, bid[valid], ask[valid]
    return sessions, dict(file=path.name, member=member, raw_records=len(stamps), sha256=prior.sha(path))


def confirmation(session, bars, day, minute, side, scale):
    opening = bars.slice(570, 585)[0]
    edge = opening[1] if side == 1 else opening[2]
    t, bid, ask = session
    for start in range(minute, minute + 15, 5):
        at, until = (prior.clock(day, m)[1] for m in (start, start + 5))
        i, j = np.searchsorted(t, (at, until))
        if (j - i < 6 or t[i] - at > 60_000 or until - t[j - 1] > 60_000
                or np.diff(t[i:j]).max() > 180_000):
            return None, "incomplete_confirmation"
        op = (bid[i] + ask[i]) / 2
        close = (bid[j - 1] + ask[j - 1]) / 2
        extension = side * (close - edge)
        if extension <= 0:
            return None, "closed_back_in_range"
        if extension >= .15 * scale and side * (close - op) > 0:
            return start + 5, "confirmed"
    return None, "no_directional_confirmation"


def enrich(fill, session, scale, mode):
    t, bid, ask = session
    i, j = np.searchsorted(t, (fill["entry_ms"], fill["exit_ms"]))
    side = fill["side"]
    slip = max(.15 if mode == "base" else .30, fill["spread"] * (.2 if mode == "base" else .7))
    price = (ask[i] if side == 1 else bid[i]) + side * slip
    liquidation = bid if side == 1 else ask
    excursion = max(0., float(np.max(side * (liquidation[i:j + 1] - price))))
    return dict(hold_min=(fill["exit_ms"] - fill["entry_ms"]) / 60000,
                favorable_r=excursion / max(18., 1.35 * scale))


def score(rows, days):
    output = {}
    for mode in prior.MODES:
        selected = [row for row in rows if row["mode"] == mode]
        for leverage in (10, 25):
            adjusted = [row | {"margin_per_lot": row["margin_per_lot"] * 10 / leverage}
                        for row in selected]
            for minimum in (.01, .10):
                output[f"{mode}_{minimum:.2f}_{leverage}"] = dict(
                    performance=prior.performance(adjusted, set(days), minimum),
                    accounts=prior.account_runs(adjusted, days, minimum))
    return output


def replay(cohort, wait_archives):
    first, end, calendar = START_END[cohort]
    days = [d for d in prior.screen.days(date.fromisoformat(first), date.fromisoformat(end))
            if str(d) not in CASH_CLOSURES]
    calendars = [prior.screen.sealed_news(HERE / f"NEWS-{calendar}.csv")]
    logs, sources, trades = [], [], defaultdict(list)
    quotes = 0
    for (year, month), selected in groupby(days, key=lambda d: (d.year, d.month)):
        path = HERE / "histdata" / f"NSXUSD_{year}{month:02}.zip"
        deadline = time.monotonic() + wait_archives
        while not path.is_file() and time.monotonic() < deadline:
            time.sleep(3)
        if not path.is_file():
            raise FileNotFoundError(f"Missing predeclared source {path.name}")
        batch = list(selected)
        sessions, meta = read_month(path, batch)
        sources.append(meta)
        for day in batch:
            info = {"date": str(day)}
            logs.append(info)
            session = sessions.get(day)
            if session is None:
                info["status"] = "no_quotes"
                continue
            quotes += len(session[0])
            bars = prior.bars(session, 480, day)
            if not any(bars.slice(t - 120, t) is not None for t in (600, 615, 630)):
                info["status"] = "incomplete_signal_bars"
                continue
            signal = prior.first_signal(bars)
            if signal is None:
                info["status"] = "no_setup"
                continue
            minute, side, scale = signal
            confirmed, state = confirmation(session, bars, day, minute, side, scale)
            info.update(status=state, side=side, initial_time=minute, confirmed_time=confirmed)
            for variant, time_at in (("original", minute), ("confirmed", confirmed)):
                if time_at is None:
                    continue
                news_state = prior.allowed_news(day, time_at, calendars)
                info[f"{variant}_news"] = news_state
                if news_state != "clear":
                    continue
                for mode in prior.MODES:
                    fill = prior.execute("USTEC", session, prior.clock(day, time_at)[1],
                                         prior.clock(day, prior.EXIT)[1], side,
                                         max(18., 1.35 * scale), mode)
                    if fill:
                        trades[variant].append(dict(date=str(day), mode=mode, time=time_at, **fill,
                                                    **enrich(fill, session, scale, mode)))
        print(cohort, year, month, len(sessions), {k: len(v) for k, v in trades.items()}, flush=True)
    return dict(cohort=cohort, quotes=quotes, sources=sources, days=len(days), day_log=logs,
                protocol_sha256=prior.sha(HERE / "CONFIRMED-PROTOCOL.md"),
                source_sha256=prior.sha(HERE / "confirmed.py"),
                status_counts=dict(Counter(log["status"] for log in logs)),
                results={v: score(trades[v], days) for v in ("original", "confirmed")},
                fill_ledger=trades)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cohort", choices=START_END)
    parser.add_argument("--wait-archives", type=int, default=0)
    args = parser.parse_args()
    result = replay(args.cohort, args.wait_archives)
    out = HERE / f"CONFIRMED-{args.cohort}-RESULTS.json"
    out.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
