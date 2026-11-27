"""Compare relative-move continuation and reversal against the $400 target."""
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta
from hashlib import file_digest
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "research20"))
import screen

PAIRS = ("EURUSD", "GBPUSD", "NZDUSD")
MONTHS = [(2025, m) for m in (11, 12)] + [(2026, m) for m in range(2, 11)]
START, END, SPLIT = date(2025, 11, 1), date(2026, 11, 1), "2026-06-01"
MINUTE, PIP = screen.MINUTE, screen.PIP
STEP_RISK = (24 + 1.4 + 1.6 + 2) * 0.1
LOT = math.floor(12.5 / STEP_RISK) / 100
ARMS = {"continuation": 1, "reversal": -1}


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def anchor(feed, target):
    i = int(np.searchsorted(feed.t, target)) - 1
    if i >= 0 and target - feed.t[i] <= 30_000:
        return (int(feed.bid[i]) + int(feed.ask[i])) / 2


def execution(feed, decision, until, side, mode):
    delay, slip = screen.MODELS[mode]
    t, bid, ask = feed.t, feed.bid, feed.ask
    a, b = map(int, np.searchsorted(t, [decision + delay, until + delay]))
    if b >= len(t) or b <= a or t[a] - decision > 30_000 or t[b] - until > 30_000:
        return
    if ask[a] - bid[a] > 2 * PIP or np.diff(t[a:b + 1]).max() > 5 * MINUTE:
        return
    entry = (ask[a] if side > 0 else bid[a]) + side * slip * PIP
    prices = bid if side > 0 else ask
    moves = side * (prices[a:b + 1] - entry) / PIP
    exit_index, net_pips, reason = b - a, moves[-1] - slip, "time"
    for i in np.flatnonzero((moves <= -24) | (moves >= 48)):
        if t[a + i] >= until:
            break
        fill = min(b, int(np.searchsorted(t, t[a + i] + delay))) - a
        if moves[i] <= -24:
            exit_index, net_pips, reason = fill, moves[fill] - slip, "stop"
            break
        if moves[fill] >= 48:
            exit_index, net_pips, reason = fill, 48, "target"
            break
    pnl = (10 * net_pips - 14) * LOT
    mark = (10 * moves[:exit_index + 1] - 14) * LOT
    low, high = min(float(mark.min()), pnl, 0), max(float(mark.max()), pnl, 0)
    dd = max(float((np.maximum.accumulate(mark) - mark).max()), high - pnl, -low)
    return dict(pnl=float(pnl), low=float(low), high=float(high), drawdown=float(dd),
                side=side, reason=reason, fill_ms=int(t[a]), exit_ms=int(t[a + exit_index]),
                quick=bool(t[a + exit_index] - t[a] <= 30_000))


def scan(feeds, days, calendar, bounds, rows, counts):
    for day in days:
        for hour in (10, 15):
            at = int(datetime.combine(day, time(hour), screen.LONDON).timestamp()) * 1000
            end = at + 180 * MINUTE
            counts["windows"] += 1
            before, after = at - 15 * MINUTE, end + 15 * MINUTE
            first = int(np.searchsorted(calendar, before))
            if before < bounds[0] or after >= bounds[1] or (first < len(calendar) and calendar[first] <= after):
                counts["news_or_uncovered"] += 1
                continue
            anchors = [(anchor(feeds[p], at - 60 * MINUTE), anchor(feeds[p], at)) for p in PAIRS]
            if any(a is None or b is None for a, b in anchors):
                counts["stale_anchor"] += 1
                continue
            returns = np.array([10_000 * math.log(b / a) for a, b in anchors])
            residuals = returns - np.median(returns)
            selected = int(np.argmax(np.abs(residuals)))
            residual = float(residuals[selected])
            if abs(residual) < 4:
                counts["below_threshold"] += 1
                continue
            pair = PAIRS[selected]
            direction = 1 if residual > 0 else -1
            for mode in screen.MODELS:
                fills = {arm: execution(feeds[pair], at, end, direction * sign, mode)
                         for arm, sign in ARMS.items()}
                if any(fill is None for fill in fills.values()):
                    counts[f"{mode}_unfillable"] += 1
                    continue
                for arm, fill in fills.items():
                    other = "reversal" if arm == "continuation" else "continuation"
                    rows.append(dict(date=day.isoformat(), hour=hour, pair=pair, arm=arm,
                                     mode=mode, residual_bps=residual, control=fills[other]["pnl"], **fill))


def phase_paths(rows, inactivity):
    calendar = list(screen.days(START, END))
    by_day = defaultdict(list)
    for row in rows:
        by_day[date.fromisoformat(row["date"])].append(row)
    outcomes, endings = Counter(), []
    for start in range(len(calendar) - 179):
        balance, qualifying, last = 5000.0, 0, calendar[start]
        total_win = quick_win = 0.0
        status = "unfinished"
        for day in calendar[start:start + 180]:
            if (day - last).days >= inactivity:
                status = "inactivity"
                break
            daily, traded = 0.0, False
            for trade in by_day[day]:
                budget = min(12.50, balance - 4750 - .01, 37.50 + min(0, daily) - .01)
                lots = math.floor(budget / STEP_RISK) / 100
                if lots < .01:
                    continue
                ratio = lots / LOT
                low = trade["low"] * ratio
                if daily + low <= -200 or balance + low <= 4600:
                    status = "hard_breach"
                elif balance + low <= 4750:
                    status = "internal_floor"
                elif daily + low <= -37.50:
                    break
                if status != "unfinished":
                    break
                pnl = trade["pnl"] * ratio
                daily += pnl
                balance += pnl
                last = day
                traded |= abs(pnl) > 1e-8
                if pnl > 0:
                    total_win += pnl
                    if trade["quick"]:
                        quick_win += pnl
                if balance >= 5400 and qualifying + traded >= 2 and quick_win < 0.30 * total_win:
                    status = "pass"
                    break
            qualifying += traded
            if status != "unfinished":
                break
        outcomes[status] += 1
        endings.append(balance - 5000)
    return dict(starts=len(endings), outcomes=dict(outcomes),
                max_booked_pnl=round(float(max(endings)), 2), median_booked_pnl=round(float(np.median(endings)), 2))


def main():
    roots = Path.home() / "Documents/Codex/2026-11-26/go-x20/work/quotes"
    news = HERE.parent / "artifacts/stellar-news.csv"
    calendar, bounds = screen.sealed_news(news)
    months, sources, rows, counts = [], [], [], defaultdict(Counter)
    for year, month in MONTHS:
        paths = {p: roots / f"{p}_{year}{month:02}.zip" for p in PAIRS}
        if not all(path.is_file() for path in paths.values()):
            months.append(dict(month=f"{year}-{month:02}", missing=[p for p in PAIRS if not paths[p].is_file()]))
            continue
        feeds = {}
        for pair in PAIRS:
            feeds[pair], source = screen.load_month(paths[pair], year, month)
            sources.append(source)
        first = date(year, month, 1)
        end = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
        key = f"{year}-{month:02}"
        scan(feeds, screen.days(first, end), calendar, bounds, rows, counts[key])
        months.append(dict(month=key, missing=[]))
        print(key, len(rows), "completed scenario trades", flush=True)
    reports = {}
    for arm in ARMS:
        groups = {mode: [r for r in rows if r["arm"] == arm and r["mode"] == mode] for mode in screen.MODELS}
        metrics = {}
        for mode, trades in groups.items():
            first = [r for r in trades if r["date"] < SPLIT]
            second = [r for r in trades if r["date"] >= SPLIT]
            metrics[mode] = dict(first=screen.metrics(first), second=screen.metrics(second),
                                 all=screen.metrics(trades))
        gates = dict(sample=all(m["all"]["trades"] >= 100 and min(m[k]["trades"] for k in ("first", "second")) >= 35
                                for m in metrics.values()),
                     positive=all(m[k]["net"] > 0 for m in metrics.values() for k in ("first", "second")),
                     profit_factor=(metrics["base"]["all"]["pf"] or 0) >= 1.2,
                     stress_excluding_top5=metrics["stress"]["all"]["without_top5"] > 0)
        reports[arm] = dict(metrics=metrics, gates=gates, advances=all(gates.values()),
                            challenge={mode: {limit: phase_paths(trades, limit) for limit in (30, 60)}
                                       for mode, trades in groups.items()})
    dataset = dict(holdout_opened=False, lot=LOT, sources=sources, months=months, coverage=counts, arms=reports,
                   hashes={p.name: digest(p) for p in (Path(__file__), Path(screen.__file__), news, HERE/"PROTOCOL.md")})
    (HERE / "RESULTS.json").write_text(json.dumps(dataset, indent=2) + "\n", encoding="utf-8")
    (HERE / "TRADE-LEDGER.json").write_text(json.dumps(rows) + "\n", encoding="utf-8")
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
