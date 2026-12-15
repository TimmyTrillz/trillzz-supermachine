from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
MARKET = ROOT / "work" / "quotes"
OUTPUT = ROOT / "outputs"
DUBLIN = ZoneInfo("Europe/Dublin")
NEW_YORK = ZoneInfo("America/New_York")
SYDNEY = ZoneInfo("Australia/Sydney")
DAY = 86_400_000
HOUR = 3_600_000
M15 = 900_000
PIP = 0.0001
BEGIN = date(2026, 5, 1)
SPLIT = date(2026, 8, 1)
END = date(2026, 10, 31)
COSTS = {"spread_only": (0.0, 0.0), "base": (0.7, 0.2), "stress": (0.7, 1.0)}
EXITS = ("time", "static_atr", "trailing_atr")


def weekdays(first, last):
    while first <= last:
        if first.weekday() < 5:
            yield first
        first += timedelta(days=1)


def at(day, hour, zone):
    return int(datetime.combine(day, time(hour), zone).timestamp() * 1000)


def utc(ms):
    return datetime.fromtimestamp(int(ms) / 1000, timezone.utc).isoformat(timespec="milliseconds")


def riskday(ms):
    local = datetime.fromtimestamp(int(ms) / 1000, NEW_YORK)
    return (local.date() + timedelta(days=local.hour >= 17)).isoformat()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_market(symbol, months=None):
    records, files = [], []
    if months is None:
        months = [(2026, month) for month in range(5, 11)]
    for year, month in months:
        path = MARKET / f"{symbol}_{year}{month:02}.zip"
        with ZipFile(path) as archive:
            member, = (name for name in archive.namelist() if name.lower().endswith(".csv"))
            with archive.open(member) as stream:
                frame = pd.read_csv(stream, header=None, names=["timestamp", "bid", "ask"],
                                    usecols=[0, 1, 2], dtype={"timestamp": str})
        stamp = pd.to_datetime(frame["timestamp"], format="%Y%m%d %H%M%S%f")
        t = stamp.to_numpy(dtype="datetime64[ms]").astype("int64") + 5 * HOUR
        bid, ask = frame["bid"].to_numpy(), frame["ask"].to_numpy()
        good = np.isfinite(bid) & np.isfinite(ask) & (bid > 0) & (ask >= bid)
        assert (stamp.iloc[0].year, stamp.iloc[0].month) == (year, month), path
        assert (stamp.iloc[-1].year, stamp.iloc[-1].month) == (year, month), path
        steps = np.diff(t)
        inversions = steps[steps < 0]
        order = np.argsort(t, kind="stable")
        order = order[good[order]]
        records.append((t[order], bid[order], ask[order]))
        files.append({"archive": path.name, "sha256": digest(path), "member": member,
                      "raw_rows": len(t), "invalid_quotes": int(np.count_nonzero(~good)),
                      "timestamp_inversions": len(inversions),
                      "largest_timestamp_inversion_ms": int(-inversions.min()) if len(inversions) else 0,
                      "first_utc": utc(t[order[0]]), "last_utc": utc(t[order[-1]])})
    t, bid, ask = (np.concatenate(column) for column in zip(*records))
    assert np.all(np.diff(t) >= 0)
    return Market(t, bid, ask), files


@dataclass
class Bars:
    start: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray


class Market:
    def __init__(self, t, bid, ask):
        self.t, self.bid, self.ask = t, bid, ask
        self.mid = (bid + ask) / 2
        self.large_gap_at = np.flatnonzero(np.diff(t) > M15) + 1
        self.m15 = self.bars(M15)
        self.h1 = self.bars(HOUR)

    def index(self, ms):
        return int(np.searchsorted(self.t, ms))

    def has_gap(self, left, right):
        gap_index = np.searchsorted(self.large_gap_at, left, side="right")
        return gap_index < len(self.large_gap_at) and self.large_gap_at[gap_index] <= right

    def bars(self, duration):
        period = self.t // duration * duration
        starts = np.r_[0, np.flatnonzero(np.diff(period)) + 1]
        ends = np.r_[starts[1:] - 1, len(self.t) - 1]
        return Bars(period[starts], np.maximum.reduceat(self.mid, starts),
                    np.minimum.reduceat(self.mid, starts), self.mid[ends])

    def bounds(self, start, finish, exact_entry=None):
        a = self.index(start) if exact_entry is None else exact_entry
        b = self.index(finish)
        if a == len(self.t) or self.t[a] - start > 60_000:
            raise ValueError("no entry quote within 60 seconds")
        if b == len(self.t) or self.t[b] - finish > 60_000 or b <= a:
            raise ValueError("no time-exit quote within 60 seconds")
        if self.has_gap(a, b):
            raise ValueError("tick gap greater than 15 minutes")
        return a, b

    def atr(self, start):
        bars = self.m15
        current = start // M15 * M15
        end = np.searchsorted(bars.start, current)
        if end < 15 or not np.array_equal(bars.start[end-15:end],
                                          np.arange(current-15*M15, current, M15)):
            raise ValueError("incomplete ATR lookback")
        first = self.index(current - 15*M15)
        last = self.index(current)
        if self.has_gap(first, last-1):
            raise ValueError("ATR warm-up has a tick gap")
        high, low = bars.high[end-14:end], bars.low[end-14:end]
        prev = bars.close[end-15:end-1]
        return float(np.maximum.reduce((high-low, abs(high-prev), abs(low-prev))).mean() / PIP)


@dataclass(frozen=True)
class Signal:
    strategy: str
    side: int
    enter: int
    finish: int
    tick_index: int | None = None


def clock_signals(symbol, day):
    ny_open, ny_close = at(day, 8, NEW_YORK), at(day, 16, NEW_YORK)
    if symbol == "EURUSD":
        europe = at(day, 7, DUBLIN)
        return [Signal("EUR morning short", -1, europe, ny_open),
                Signal("EUR U.S. long", 1, ny_open, ny_close),
                Signal("EUR morning opposite", 1, europe, ny_open),
                Signal("EUR U.S. opposite", -1, ny_open, ny_close)]
    return [Signal("AUD Sydney short", -1, at(day, 10, SYDNEY), at(day, 16, SYDNEY)),
            Signal("AUD U.S. long", 1, ny_open, ny_close)]


def pivot_levels(bars):
    levels = ([], [])
    for i in range(5, len(bars.start) - 5):
        if bars.start[i + 5] - bars.start[i - 5] != 10 * HOUR:
            continue
        confirmed = bars.start[i + 5] + HOUR
        source = bars.start[i]
        if bars.high[i] == max(bars.high[i-5:i+6]) and np.count_nonzero(
                bars.high[i-5:i+6] == bars.high[i]) == 1:
            levels[0].append((confirmed, source, bars.high[i]))
        if bars.low[i] == min(bars.low[i-5:i+6]) and np.count_nonzero(
                bars.low[i-5:i+6] == bars.low[i]) == 1:
            levels[1].append((confirmed, source, bars.low[i]))
    return tuple(np.asarray(rows, dtype=float).reshape(-1, 3) for rows in levels)


def swing(market, day, levels):
    start, cutoff = at(day, 7, DUBLIN), at(day, 15, NEW_YORK)
    for hour in range(start, cutoff, HOUR):
        lo, hi = market.index(hour), market.index(hour + HOUR)
        if lo == 0 or hi <= lo:
            continue
        best = None
        for side, data in zip((1, -1), levels):
            i = np.searchsorted(data[:, 0], hour, side="right") - 1
            if i < 0 or hour - data[i, 1] > DAY:
                continue
            level = data[i, 2] * side
            quote = market.mid[lo-1:hi] * side
            fresh = (quote[:-1] <= level) & (quote[1:] > level)
            if data[i, 0] == hour:
                fresh[0] = False
            hits = np.flatnonzero(fresh)
            if len(hits):
                candidate = (lo + int(hits[0]), side)
                best = candidate if best is None else min(best, candidate)
        if best:
            return Signal("EUR confirmed swing breakout", best[1], int(market.t[best[0]]),
                          at(day, 16, NEW_YORK), best[0])
    return None


def sweep(market, day, symbol):
    bars = market.m15
    start, open_, cutoff, end = (at(day, hour, DUBLIN) for hour in (0, 7, 10, 12))
    left, middle, right = np.searchsorted(bars.start, (start, open_, cutoff))
    if not np.array_equal(bars.start[left:right], np.arange(start, cutoff, M15)):
        raise ValueError("missing M15 range or scan bar")
    if market.has_gap(market.index(start), market.index(cutoff)-1):
        raise ValueError("tick gap in range or scan")
    low, high = min(bars.low[left:middle]), max(bars.high[left:middle])
    for i in range(middle, right):
        upper = bars.high[i] >= high + PIP
        lower = bars.low[i] <= low - PIP
        if not low < bars.close[i] < high or not (upper or lower):
            continue
        if upper and lower:
            raise ValueError("ambiguous dual sweep")
        enter = int(bars.start[i]) + M15
        return Signal(f"{symbol[:3]} Asia/London sweep proxy", -1 if upper else 1,
                      enter, min(enter + 3 * HOUR, end))
    return None


def simulate(market, signal):
    a, b = market.bounds(signal.enter, signal.finish, signal.tick_index)
    assert riskday(market.t[a]) == riskday(market.t[b]), signal
    side = signal.side
    atr = market.atr(signal.enter)
    distance = max(2.0 * atr, 1.0)
    entry = market.ask[a] if side > 0 else market.bid[a]
    executable = market.bid[a:b+1] if side > 0 else market.ask[a:b+1]
    marks = (executable - entry) * side / PIP
    trailing_level = np.maximum(-distance, np.maximum.accumulate(marks) - distance)
    outcomes = {}
    for variant in EXITS:
        n = len(marks) - 1
        if variant != "time":
            stop = -distance if variant == "static_atr" else trailing_level
            hits = np.flatnonzero(marks <= stop)
            if len(hits):
                n = min(n, int(hits[0]))
        path = marks[:n+1]
        for cost, (fee, slip) in COSTS.items():
            marked = path - fee - slip
            net = float(marked[-1] - slip)
            path_with_close = np.r_[marked, net]
            running_peak = np.maximum.accumulate(path_with_close)
            outcomes[variant, cost] = {
                "net": net, "min": float(path_with_close.min()), "max": float(path_with_close.max()),
                "drawdown": float(np.max(running_peak - path_with_close)),
                "exit": int(market.t[a+n]), "stopped": n != len(marks) - 1}
    return {"strategy": signal.strategy, "risk_date": riskday(market.t[a]), "side": side,
            "entry": int(market.t[a]), "entry_tick_index": a,
            "entry_price": float(entry), "atr_pips": atr,
            "scheduled_exit": signal.finish, "mid_net": float((market.mid[b] - market.mid[a]) * side / PIP),
            "outcomes": outcomes}


def run_pair(symbol, market):
    rejected, scheduled, trades, reasons = defaultdict(Counter), Counter(), [], []
    levels = pivot_levels(market.h1) if symbol == "EURUSD" else None

    def run(signal):
        scheduled[signal.strategy] += 1
        try:
            trades.append(simulate(market, signal))
        except ValueError as exc:
            rejected[signal.strategy][str(exc)] += 1
            reasons.append({"strategy": signal.strategy, "risk_date": riskday(signal.enter),
                            "reason": str(exc)})

    for day in weekdays(BEGIN, END):
        for signal in clock_signals(symbol, day):
            run(signal)
        if levels is not None:
            signal = swing(market, day, levels)
            if signal:
                run(signal)
            else:
                rejected["EUR confirmed swing breakout"]["no qualifying signal"] += 1
        try:
            signal = sweep(market, day, symbol)
            if signal:
                run(signal)
            else:
                rejected[f"{symbol[:3]} Asia/London sweep proxy"]["no qualifying signal"] += 1
        except ValueError as exc:
            rejected[f"{symbol[:3]} Asia/London sweep proxy"][str(exc)] += 1
            reasons.append({"strategy": f"{symbol[:3]} Asia/London sweep proxy",
                            "risk_date": day.isoformat(), "reason": str(exc)})
    return trades, scheduled, rejected, reasons


def block_ci(values):
    values = np.asarray(values)
    width = 5
    starts = np.random.default_rng(20261126).integers(0, len(values),
                size=(5000, (len(values) + width - 1) // width, 1))
    entries = (starts + np.arange(width)) % len(values)
    sample = values[entries.reshape(5000, -1)[:, :len(values)]].mean(axis=1)
    return [float(x) for x in np.quantile(sample, [0.025, 0.975])]


def stats(trades, variant, cost, days):
    peak = close_peak = equity = max_dd = close_dd = 0.0
    daily = dict.fromkeys(days, 0.0)
    daily_start = daily_low = 0.0
    worst_daily = net_gain = net_loss = 0.0
    current_day, previous_exit = None, -1
    positives = stopped = 0
    curve = []
    for trade in trades:
        x = trade["outcomes"][variant, cost]
        assert trade["entry"] >= previous_exit, (trade["strategy"], variant)
        previous_exit = x["exit"]
        day = trade["risk_date"]
        if day != current_day:
            daily_start = daily_low = equity
            current_day = day
        daily_low = min(daily_low, equity + x["min"])
        worst_daily = max(worst_daily, daily_start - daily_low)
        max_dd = max(max_dd, peak - (equity + x["min"]), x["drawdown"])
        peak = max(peak, equity + x["max"])
        equity += x["net"]
        close_peak = max(close_peak, equity)
        close_dd = max(close_dd, close_peak - equity)
        daily[day] += x["net"]
        positives += x["net"] > 0
        net_gain += max(x["net"], 0)
        net_loss += min(x["net"], 0)
        stopped += x["stopped"]
        curve.append([day, equity])
    n = len(trades)
    return {"trades": n, "net_pips": equity, "expectancy_pips": equity / n if n else None,
            "tick_drawdown_pips": max_dd, "closed_drawdown_pips": close_dd,
            "worst_riskday_pips": worst_daily,
            "win_pct": 100 * positives / n if n else None, "stops": stopped,
            "profit_factor": -net_gain / net_loss if net_loss else None,
            "daily_net_ci95": block_ci(list(daily.values())),
            "daily_net": daily, "closed_curve": curve}


def report(trades, daily_ranges):
    groups = defaultdict(list)
    for trade in trades:
        groups[trade["strategy"]].append(trade)
    groups["EUR combined"] = groups["EUR morning short"] + groups["EUR U.S. long"]
    groups["EUR opposite combined"] = groups["EUR morning opposite"] + groups["EUR U.S. opposite"]
    groups["AUD combined"] = groups["AUD Sydney short"] + groups["AUD U.S. long"]
    result = {}
    for name, group in groups.items():
        result[name] = {}
        for label, (start, end) in daily_ranges.items():
            cohort = sorted((t for t in group if start.isoformat() <= t["risk_date"] <= end.isoformat()),
                            key=lambda t: t["entry"])
            days = [d.isoformat() for d in weekdays(start, end)]
            exits = {v: {c: stats(cohort, v, c, days) for c in COSTS} for v in EXITS}
            delta = np.asarray(list(exits["trailing_atr"]["base"]["daily_net"].values()))
            delta -= np.asarray(list(exits["static_atr"]["base"]["daily_net"].values()))
            result[name][label] = {"exits": exits, "time_mid_net": sum(t["mid_net"] for t in cohort),
                                   "paired_trailing_minus_static_base_net": float(delta.sum()),
                                   "paired_daily_change_ci95": block_ci(delta)}
    return result


def main():
    all_trades, provenance, scheduled, rejected, reasons = [], [], Counter(), {}, []
    for symbol in ("EURUSD", "AUDUSD"):
        market, files = read_market(symbol)
        trades, counts, skips, log = run_pair(symbol, market)
        all_trades.extend(trades)
        provenance.extend(files)
        scheduled.update(counts)
        rejected.update(skips)
        reasons.extend(log)
        print(symbol, "in-scope trade entries", len(trades), flush=True)
        del market
    ranges = {"may_jul": (BEGIN, SPLIT - timedelta(days=1)),
              "aug_oct": (SPLIT, END), "all": (BEGIN, END)}
    results = report(all_trades, ranges)
    for group in results.values():
        group["passes"] = {
            v: all(group[s]["exits"][v][c]["net_pips"] > 0
                   for s in ("may_jul", "aug_oct") for c in ("base", "stress"))
               and group["aug_oct"]["exits"][v]["stress"]["daily_net_ci95"][0] > 0
               and group["all"]["exits"][v]["stress"]["tick_drawdown_pips"] <= 300
            for v in EXITS}
    payload = {"spec_sha256": digest(OUTPUT / "backtest-spec.txt"),
               "input_files": provenance, "scheduled_signals": scheduled,
               "rejected": rejected, "rejected_detail": reasons, "strategies": results}
    (OUTPUT / "backtest-results.json").write_text(json.dumps(payload, indent=2, allow_nan=False),
                                                  encoding="utf-8")
    for trade in all_trades:
        trade["entry_utc"] = utc(trade.pop("entry"))
        trade["scheduled_exit_utc"] = utc(trade.pop("scheduled_exit"))
        trade["outcomes"] = {f"{variant}/{cost}": {**x, "exit_utc": utc(x["exit"])}
                             for (variant, cost), x in trade["outcomes"].items()}
    (OUTPUT / "trade-ledger.json").write_text(json.dumps(all_trades, indent=2, allow_nan=False),
                                             encoding="utf-8")


if __name__ == "__main__":
    main()

