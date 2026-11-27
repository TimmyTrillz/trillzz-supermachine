"""Replay frozen intraday rules against archived executable quotes."""

import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
from hashlib import file_digest
import json
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
LONDON = ZoneInfo("Europe/London")
MINUTE = 60_000
PIP = 100  # HistData integer price encoding for USD-quoted majors.
TIMES = (16, 24, 32, 40)
MODELS = {"base": (250, 0.2), "stress": (1000, 0.8)}
NAMES = (
    "Average snapback", "Slope reclaim", "Semivariance reversal",
    "Efficient displacement", "Wick pressure fade", "Compression release",
    "Close concentration", "Outlier jump fade", "Acceleration",
    "Run exhaustion", "Alternation fade", "Median drift disagreement",
    "Three-block recover", "Stepping extremes", "Two-sided sweep fade",
    "Body impulse cluster", "Alternating overlap fade", "Midrange migration",
    "Hour disagreement retrace", "Shock wick fade",
)
CLOCKS = (16, 24, 32, 16, 24, 32, 40, 16, 24, 32, 40, 16, 24, 32, 40, 16, 24, 32, 40, 40)
RESERVE_PER_LOT_STEP = (18 + 1.4 + 2 * 0.8 + 2) * 0.1
LOT = np.floor(12.5 / RESERVE_PER_LOT_STEP) / 100


def load_month(path, year, month):
    """Decode HistData's fixed UTC-05 tick clock without row-wise date parsing."""
    with ZipFile(path) as archive:
        member, = (name for name in archive.namelist() if name.lower().endswith(".csv"))
        with archive.open(member) as stream:
            frame = pd.read_csv(stream, header=None, names=["stamp", "bid", "ask"],
                                usecols=[0, 1, 2], dtype={"stamp": str})
    stamps = frame.pop("stamp").to_numpy(dtype="S19")
    chars = stamps.view(np.uint8).reshape(-1, 19)
    prefix = np.frombuffer(f"{year}{month:02}".encode("ascii"), dtype=np.uint8)
    if len(chars) == 0 or not np.all(chars[:, :6] == prefix):
        raise ValueError(f"Unexpected archive month: {path}")
    if not np.all(chars[:, 8] == 32) or not np.all(chars[:, 18] == 0):
        raise ValueError(f"Unexpected tick clock format: {path}")
    digits = np.concatenate((chars[:, 6:8], chars[:, 9:18]), axis=1).astype(np.int32) - 48
    if (digits < 0).any() or (digits > 9).any():
        raise ValueError(f"Non-numeric tick clock: {path}")
    day, hour, minute, second = (digits[:, i] * 10 + digits[:, i + 1] for i in (0, 2, 4, 6))
    millis = digits[:, 8] * 100 + digits[:, 9] * 10 + digits[:, 10]
    if hour.max() > 23 or minute.max() > 59 or second.max() > 59 or day.min() < 1 or day.max() > 31:
        raise ValueError(f"Out-of-range tick clock: {path}")
    start = int(datetime(year, month, 1, 5, tzinfo=timezone.utc).timestamp() * 1000)
    ticks = start + (day.astype(np.int64) - 1) * 86_400_000 + hour * 3_600_000 + minute * MINUTE + second * 1000 + millis
    raw = frame.to_numpy() * 1_000_000
    prices = np.rint(raw)
    valid = np.isfinite(raw).all(axis=1) & (prices[:, 0] > 0) & (raw[:, 0] <= raw[:, 1])
    if not valid.any() or np.max(np.abs(raw[valid] - prices[valid])) >= 1e-5:
        raise ValueError(f"Invalid HistData price encoding: {path}")
    inversions = int(np.count_nonzero(np.diff(ticks) < 0))
    if inversions:
        order = np.argsort(ticks, kind="stable")
        order = order[valid[order]]
    else:
        order = valid
    quotes = SimpleNamespace(t=ticks[order], bid=prices[order, 0].astype(np.int32),
                             ask=prices[order, 1].astype(np.int32))
    record = dict(archive=path.name, sha256=digest(path), member=member,
                  raw_rows=len(ticks), invalid_quotes=int((~valid).sum()), timestamp_inversions=inversions)
    return quotes, record


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def days(start, end):
    for offset in range((end - start).days):
        day = start + timedelta(days=offset)
        if day.weekday() < 5:
            yield day


def hour_start(day):
    return int(datetime.combine(day, time(5), LONDON).timestamp() * 1000)


def utc_epoch(value):
    dt = datetime.strptime(value, "%Y.%m.%d %H:%M:%S").replace(tzinfo=timezone.utc)
    return int(dt.timestamp() * 1000)


def sealed_news(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    bounds = tuple(map(utc_epoch, lines[0].split(",")))
    return np.array(sorted(utc_epoch(x) for x in lines[1:] if x.strip())), bounds


def candles(quotes, edges, indices):
    mid = (quotes.bid[indices[0]:indices[-1]] + quotes.ask[indices[0]:indices[-1]]) * 0.5 / PIP
    first = indices[0]
    output = np.full((40, 4), np.nan)
    for i, (a, b) in enumerate(zip(indices[:40], indices[1:41])):
        if b - a < 5:
            continue
        ticks = quotes.t[a:b]
        if ticks[0] - edges[i] > 2 * MINUTE or edges[i + 1] - ticks[-1] > 2 * MINUTE:
            continue
        if np.diff(ticks).max() > 5 * MINUTE:
            continue
        values = mid[a - first:b - first]
        output[i] = values[0], values.max(), values.min(), values[-1]
    return output


def signals(window):
    o, h, lo, c = window.T
    d = np.diff(c)
    rng = np.median(h - lo)
    r = max(1.0, rng)
    body = c - o
    up = h - np.maximum(o, c)
    down = np.minimum(o, c) - lo
    s = lambda value: int(np.sign(value))
    out = np.zeros(20, dtype=np.int8)

    deviation = c[-1] - c.mean()
    if abs(deviation) >= 2 * r and d[-1] * deviation < 0:
        out[0] = -s(deviation)
    mean = c.mean()
    slope = c[4:].mean() - c[:4].mean()
    if abs(slope) >= 0.5 * r and s(slope) * (c[-2] - mean) <= 0 < s(slope) * (c[-1] - mean):
        out[1] = s(slope)
    positive, negative = np.square(d[d > 0]).sum(), np.square(d[d < 0]).sum()
    if positive > 0 and positive >= 2 * negative and d[-1] < 0:
        out[2] = -1
    if negative > 0 and negative >= 2 * positive and d[-1] > 0:
        out[2] = 1
    displacement = c[-1] - o[0]
    travel = abs(c[0] - o[0]) + np.abs(d).sum()
    if abs(displacement) >= max(2 * r, 0.7 * travel):
        out[3] = s(displacement)
    upper, lower = up[-4:].sum(), down[-4:].sum()
    if upper > 0 and upper >= 2 * lower and body[-1] < 0:
        out[4] = -1
    if lower > 0 and lower >= 2 * upper and body[-1] > 0:
        out[4] = 1
    if np.median((h - lo)[4:7]) <= 0.65 * np.median((h - lo)[:4]):
        if c[-1] >= h[4:7].max() + 0.5 * r:
            out[5] = 1
        if c[-1] <= lo[4:7].min() - 0.5 * r:
            out[5] = -1
    bottom, top = lo.min(), h.max()
    width = top - bottom
    if width > 0:
        if np.count_nonzero(c[3:7] >= top - width * 0.25) >= 3 and d[-1] > 0:
            out[6] = 1
        if np.count_nonzero(c[3:7] <= bottom + width * 0.25) >= 3 and d[-1] < 0:
            out[6] = -1
    largest = int(np.argmax(np.abs(d)))
    other = np.delete(d, largest)
    if abs(d[largest]) >= 1.5 * r and np.count_nonzero(other * d[largest] < 0) >= 4 and d[-1] * d[largest] < 0:
        out[7] = s(d[-1])
    acceleration = c[[3, 5, 7]] - o[[2, 4, 6]]
    direction = s(acceleration[-1])
    a, b, z = acceleration * direction
    if 0 < a < b < z and z >= r:
        out[8] = direction
    direction = s(d[-4])
    a, b, z = d[-4:-1] * direction
    if a >= r and a > b > z > 0 and d[-1] * direction <= -0.5 * r:
        out[9] = -direction
    if width > 0 and np.count_nonzero(d[1:] * d[:-1] < 0) >= 5:
        if c[-1] >= top - 0.2 * width:
            out[10] = -1
        if c[-1] <= bottom + 0.2 * width:
            out[10] = 1
    median_d = np.median(d)
    if abs(d.sum()) >= r and median_d * d.sum() < 0 and median_d * d[-1] > 0:
        out[11] = s(median_d)
    a, b, z = c[[3, 5, 7]] - o[[0, 4, 6]]
    if abs(a) >= 1.5 * r and a * b < 0 and a * z > 0 and abs(z) >= 0.5 * abs(b):
        out[12] = s(a)
    lows = lo[-6:].reshape(3, 2).min(axis=1)
    highs = h[-6:].reshape(3, 2).max(axis=1)
    if np.all(np.diff(lows) >= 0.5 * r) and c[-1] > highs[1]:
        out[13] = 1
    if np.all(np.diff(highs) <= -0.5 * r) and c[-1] < lows[1]:
        out[13] = -1
    top6, bottom6 = h[:6].max(), lo[:6].min()
    if top6 > bottom6 and h[6:].max() >= top6 and lo[6:].min() <= bottom6:
        loc = (c[-1] - bottom6) / (top6 - bottom6)
        if loc >= 0.75 or loc <= 0.25:
            out[14] = -1 if loc >= 0.75 else 1
    lo_body, hi_body = np.minimum(o, c), np.maximum(o, c)
    for direction in (-1, 1):
        aligned = (body[-4:] * direction >= 0.5 * r)
        extreme = h[-4:-1].max() if direction > 0 else lo[-4:-1].min()
        if aligned.sum() >= 3 and body[-4:][aligned].sum() * direction >= 2.5 * r and (c[-1] - extreme) * direction > 0:
            out[15] = direction
    overlap = np.minimum(hi_body[-3:-1], hi_body[-2:]) - np.maximum(lo_body[-3:-1], lo_body[-2:])
    body_min = np.minimum(np.abs(body[-3:-1]), np.abs(body[-2:]))
    excursion = c[-1] - o[-3]
    if np.all(body[-3:-1] * body[-2:] < 0) and np.all(body_min >= 0.25 * r):
        if np.all(overlap >= 0.65 * body_min) and abs(excursion) >= r:
            out[16] = -s(excursion)
    hi1, hi2 = h[:4].max(), h[4:].max()
    lo1, lo2 = lo[:4].min(), lo[4:].min()
    old = (hi1 + lo1) / 2
    shift = (hi2 + lo2) / 2 - old
    if min(hi1, hi2) > max(lo1, lo2) and abs(shift) >= r and (c[-1] - old) * s(shift) >= r:
        out[17] = s(shift)
    first, last = c[3] - o[0], c[-1] - o[4]
    if abs(first) >= r and first * last < 0 and abs(last) >= 0.75 * abs(first) and np.all(d[-2:] * last > 0):
        out[18] = s(last)
    span = h[-1] - lo[-1]
    prior = np.median(c[:-1])
    if span >= 2 * r and abs(body[-1]) <= 0.2 * span:
        if up[-1] >= 2 * down[-1] and c[-1] >= prior + r:
            out[19] = -1
        if down[-1] >= 2 * up[-1] and c[-1] <= prior - r:
            out[19] = 1
    return out


def execute(quotes, entry_clock, exit_clock, side, model, volume=LOT):
    delay, slip = MODELS[model]
    t, bid, ask = quotes.t, quotes.bid, quotes.ask
    a, z = map(int, np.searchsorted(t, [entry_clock + delay, exit_clock + delay]))
    if z >= len(t) or t[a] - entry_clock > 30_000 or t[z] - exit_clock > 30_000:
        return None
    if ask[a] - bid[a] > 1.5 * PIP or np.diff(t[a:z + 1]).max() > 5 * MINUTE:
        return None
    entry = (ask[a] if side > 0 else bid[a]) + side * slip * PIP
    close = bid if side > 0 else ask
    change = side * (close[a:z + 1] - entry) / PIP
    trigger = np.flatnonzero((change <= -18) | (change >= 36))
    reason, exit_at = "time", z
    outcome = change[-1] - slip
    for i in trigger:
        if t[a + i] >= exit_clock:
            break
        fill = min(int(np.searchsorted(t, t[a + i] + delay)), z)
        if change[i] <= -18:
            reason, exit_at, outcome = "stop", fill, change[fill - a] - slip
            break
        if change[fill - a] >= 36:
            reason, exit_at, outcome = "target", fill, 36.0
            break
    fees = 14 * volume
    value = 10 * volume
    mark = change[:exit_at - a + 1] * value - fees
    pnl = outcome * value - fees
    low, high = min(float(mark.min()), pnl, 0), max(float(mark.max()), pnl, 0)
    drawdown = max(float((np.maximum.accumulate(mark) - mark).max()), high - pnl, -low)
    return dict(pnl=pnl, low=low, high=high, drawdown=drawdown, reason=reason,
                duration_s=(int(t[exit_at]) - int(t[a])) / 1000,
                entry_ms=int(t[a]), exit_ms=int(t[exit_at]), side=side, volume=float(volume))


def scan_month(quotes, month_days, events, bounds, pair, rows, counters):
    by_clock = {idx: np.flatnonzero(np.array(CLOCKS) == idx) for idx in TIMES}
    for day in month_days:
        start = hour_start(day)
        edges = start + np.arange(42) * 15 * MINUTE
        indices = np.searchsorted(quotes.t, edges)
        bars = candles(quotes, edges, indices)
        for idx, ids in by_clock.items():
            bucket = counters[(pair, day.year, idx)]
            bucket["weekdays"] += 1
            window = bars[idx - 8:idx]
            if not np.isfinite(window).all():
                bucket["bad_candles"] += 1
                continue
            entry, exit_at = int(edges[idx]), int(edges[idx] + 90 * MINUTE)
            first_event = int(np.searchsorted(events, entry - 15 * MINUTE))
            if entry - 15 * MINUTE < bounds[0] or exit_at + 15 * MINUTE >= bounds[1]:
                bucket["outside_calendar"] += 1
                continue
            if first_event < len(events) and events[first_event] <= exit_at + 15 * MINUTE:
                bucket["news"] += 1
                continue
            bucket["eligible_windows"] += 1
            directions = signals(window)
            if not directions[ids].any():
                continue
            for model in MODELS:
                fills = {side: execute(quotes, entry, exit_at, side, model) for side in (-1, 1)}
                if fills[-1] is None or fills[1] is None:
                    bucket[model + "_unfillable"] += 1
                    continue
                control = sum(x["pnl"] for x in fills.values()) / 2
                for i in ids:
                    side = int(directions[i])
                    if side:
                        rows.append(dict(id=int(i + 1), pair=pair, date=day.isoformat(),
                                         model=model, control=control, **fills[side]))


def metrics(rows):
    pnl = np.array([x["pnl"] for x in rows])
    wins = pnl[pnl > 0]
    losses = pnl[pnl < 0]
    balance = peak = drawdown = 0
    for row in rows:
        drawdown = max(drawdown, peak - balance - row["low"], row["drawdown"])
        peak = max(peak, balance + row["high"])
        balance += row["pnl"]
    return dict(trades=len(pnl), net=round(float(pnl.sum()), 4),
                expectancy=round(float(pnl.mean()), 5) if len(pnl) else None,
                pf=round(float(-wins.sum() / losses.sum()), 5) if len(losses) else None,
                drawdown=round(drawdown, 4),
                without_top5=round(float(pnl.sum() - np.sort(wins)[-5:].sum()), 4),
                control_uplift=round(float(sum(x["pnl"] - x["control"] for x in rows)), 4))


def adjusted_p(groups):
    calendar = list(days(date(2024, 1, 1), date(2025, 1, 1)))
    index = {day.isoformat(): i for i, day in enumerate(calendar)}
    data = np.zeros((len(calendar), len(NAMES)))
    for i in range(len(NAMES)):
        for row in groups[(i + 1, "AUDUSD", "2024", "stress")]:
            data[index[row["date"]], i] = row["pnl"]
    means = data.mean(axis=0)
    scales = data.std(axis=0)
    scales[scales == 0] = np.inf
    observed = means / scales
    sampled = np.random.default_rng(261126).integers(0, len(calendar), (4999, 27, 1))
    blocks = ((sampled + np.arange(10)) % len(calendar)).reshape(4999, -1)[:, :len(calendar)]
    maxima = (((data[blocks].mean(axis=1) - means) / scales)).max(axis=1)
    return [(1 + int(np.count_nonzero(maxima >= value))) / (len(maxima) + 1) for value in observed]


def challenge(rows):
    lookup = {date.fromisoformat(r["date"]): r for r in rows}
    calendar = list(days(date(2023, 1, 1), date(2025, 1, 1)))
    outcomes = Counter()
    durations = []
    for start in range(len(calendar) - 179):
        stage, equity, qualifying, last = 1, 5000, 0, calendar[start]
        gross_wins = quick_wins = 0
        result = "unfinished"
        for n, day in enumerate(calendar[start:start + 180], 1):
            if (day - last).days >= 30:
                result = "inactivity"
                break
            row = lookup.get(day)
            if not row:
                continue
            max_risk = min(12.5, equity - 4750 - 0.01)
            lot = np.floor(max_risk / RESERVE_PER_LOT_STEP) / 100
            if lot < 0.01:
                continue
            scale = lot / row["volume"]
            low = row["low"] * scale
            if low <= -200 or equity + low <= 4600:
                result = "hard_breach"
                break
            if equity + low <= 4750:
                result = "internal_floor"
                break
            # One entry per day. Record any internal daily lock separately from a firm breach.
            if low <= -37.5:
                outcomes["internal_daily_lock_events"] += 1
            pnl = row["pnl"] * scale
            equity += pnl
            if pnl > 0:
                gross_wins += pnl
                if row["duration_s"] <= 30:
                    quick_wins += pnl
            qualifying += 1
            last = day
            if equity < (5400 if stage == 1 else 5200) or qualifying < 2 or quick_wins >= 0.30 * gross_wins:
                continue
            if stage == 2:
                result = "joint_pass"
                durations.append(n)
                break
            stage, equity, qualifying = 2, 5000, 0
            gross_wins = quick_wins = 0
        outcomes[result] += 1
    return dict(starts=len(calendar) - 179, outcomes=dict(outcomes),
                median_pass_weekdays=float(np.median(durations)) if durations else None)


def evaluate(rows):
    groups = defaultdict(list)
    for row in rows:
        year = row["date"][:4]
        groups[(row["id"], row["pair"], year, row["model"])].append(row)
        groups[(row["id"], row["pair"], "all", row["model"])].append(row)
    p_values = adjusted_p(groups)
    candidates = []
    for i, name in enumerate(NAMES, 1):
        report = {}
        for pair, periods in (("AUDUSD", ("2023", "2024", "all")), ("EURUSD", ("2025", "2026", "all"))):
            report[pair] = {period: {model: metrics(groups[(i, pair, period, model)])
                                     for model in MODELS} for period in periods}
        aud = report["AUDUSD"]
        gates = dict(
            sample=all(aud["all"][m]["trades"] >= 100 and min(aud[y][m]["trades"] for y in ("2023", "2024")) >= 35 for m in MODELS),
            positive_both_years=all(aud[y][m]["net"] > 0 for y in ("2023", "2024") for m in MODELS),
            profit_factor=(aud["all"]["base"]["pf"] or 0) >= 1.20,
            stress_ex_top5=aud["all"]["stress"]["without_top5"] > 0,
            stress_control_uplift=aud["2024"]["stress"]["control_uplift"] > 0,
            adjusted_significance=p_values[i - 1] <= 0.05,
        )
        candidates.append(dict(id=i, name=name, gates=gates, advance=all(gates.values()),
                               audusd_2024_adjusted_p=p_values[i - 1], metrics=report,
                               challenge={m: challenge(groups[(i, "AUDUSD", "all", m)]) for m in MODELS}))
    return sorted(candidates, key=lambda c: (sum(c["gates"].values()),
                  c["metrics"]["AUDUSD"]["2024"]["stress"]["expectancy"]
                  if c["metrics"]["AUDUSD"]["2024"]["stress"]["expectancy"] is not None else -np.inf), reverse=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-root", type=Path, default=Path.home() / "Documents/Codex/2026-11-26")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "RESULTS.json")
    args = parser.parse_args()
    old_work = args.codex_root / "go-x20/work"
    rows, sources = [], []
    coverage = defaultdict(Counter)
    calendar = ROOT / "artifacts/stellar-news.csv"
    events, bounds = sealed_news(calendar)
    feed_info = (
        ("AUDUSD", args.codex_root / "go-x20-2/work/m21-ticks", [(y, m) for y in (2023, 2024) for m in range(1, 13)]),
        ("EURUSD", old_work / "quotes", [(2025, m) for m in range(7, 13)] + [(2026, m) for m in range(2, 11)]),
    )
    for pair, folder, months in feed_info:
        for year, month in months:
            quotes, info = load_month(folder / f"{pair}_{year}{month:02}.zip", year, month)
            first = date(year, month, 1)
            end = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
            scan_month(quotes, days(first, end), events, bounds, pair, rows, coverage)
            sources.append(dict(pair=pair, **info))
            print(f"{pair} {year}-{month:02d} | {len(quotes.t):,} quotes | {len(rows):,} total fills", flush=True)
    rows.sort(key=lambda row: (row["date"], row["id"], row["model"], row["pair"]))
    report = dict(sources=sources, holdout_opened=False,
                  tool_hashes={name: digest(path) for name, path in
                               (("protocol", Path(__file__).with_name("PROTOCOL.md")),
                                ("script", Path(__file__)), ("calendar", calendar))},
                  coverage={f"{pair}-{year}-{idx}": dict(n) for (pair, year, idx), n in coverage.items()},
                  lot=float(LOT), trade_count=len(rows), candidates=evaluate(rows))
    args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    args.out.with_name("TRADE-LEDGER.json").write_text(json.dumps(rows) + "\n", encoding="utf-8")
    print("ADVANCING:", [c["id"] for c in report["candidates"] if c["advance"]])


if __name__ == "__main__":
    main()
