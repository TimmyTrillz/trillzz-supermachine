from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import json
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd

from session_replay import MARKET, OUTPUT, NEW_YORK, HOUR, at, digest, utc, weekdays

BEGIN = date(2026, 1, 1)
SPLIT = date(2026, 6, 1)
END = date(2026, 10, 31)
WARMUP = date(2025, 11, 3)
MONTHS = [(2025, 11), (2025, 12)] + [(2026, m) for m in range(1, 11)]
COHORTS = {
    "jan_may": (BEGIN, SPLIT - timedelta(days=1)),
    "jun_oct": (SPLIT, END),
}
MODELS = {
    "quote_only": (0, 0.0, 0.0, 0.0),
    "base": (250, 0.7, 0.2, 0.5),
    "stress": (1000, 0.7, 0.5, 1.0),
    "severe": (1000, 0.7, 1.0, 1.5),
}
MISSING_TOLERANCE = 60_000
UNITS_PER_PIP = 100


@dataclass
class Quotes:
    t: np.ndarray
    bid: np.ndarray
    ask: np.ndarray

    def __len__(self):
        return len(self.t)

    def fill(self, target, delay):
        i = int(np.searchsorted(self.t, target + delay))
        if i == len(self) or self.t[i] - target > MISSING_TOLERANCE:
            return None
        return i


EMPTY = Quotes(np.empty(0, dtype=np.int64), np.empty(0, dtype=np.int32),
               np.empty(0, dtype=np.int32))


def load_month(symbol, year, month):
    path = MARKET / f"{symbol}_{year}{month:02}.zip"
    with ZipFile(path) as archive:
        member, = (name for name in archive.namelist() if name.lower().endswith(".csv"))
        with archive.open(member) as source:
            frame = pd.read_csv(source, header=None, names=["stamp", "bid", "ask"],
                                usecols=[0, 1, 2], dtype={"stamp": str})
    raw = frame.pop("stamp")
    assert raw.str.startswith(f"{year}{month:02}").all(), path
    timestamp = pd.to_datetime(raw, format="%Y%m%d %H%M%S%f")
    epoch = timestamp.to_numpy(dtype="datetime64[ms]").astype(np.int64) + 5 * HOUR
    enc = frame.to_numpy() * 1_000_000
    rounded = np.rint(enc)
    valid = np.isfinite(enc).all(axis=1) & (rounded[:, 0] > 0) & (enc[:, 0] <= enc[:, 1])
    assert np.max(np.abs(enc[valid] - rounded[valid])) < 1e-5, path
    order = np.argsort(epoch, kind="stable")
    order = order[valid[order]]
    ticks = Quotes(epoch[order], rounded[order, 0].astype(np.int32),
                   rounded[order, 1].astype(np.int32))
    metadata = {"archive": path.name, "sha256": digest(path), "member": member,
                "raw_rows": len(epoch), "invalid_quotes": int((~valid).sum()),
                "timestamp_inversions": int(np.count_nonzero(np.diff(epoch) < 0)),
                "first_utc": utc(ticks.t[0]), "last_utc": utc(ticks.t[-1])}
    return ticks, metadata


def endpoints(day):
    return at(day - timedelta(days=1), 17, NEW_YORK), at(day, 17, NEW_YORK)


def load_tick_days(symbol, days, months=MONTHS, reader=load_month):
    segments = defaultdict(list)
    metadata = []
    windows = [endpoints(day) for day in days]
    for year, month in months:
        ticks, record = reader(symbol, year, month)
        metadata.append(record)
        for day, (opening, closing) in zip(days, windows):
            if closing <= ticks.t[0] or opening > ticks.t[-1]:
                continue
            a, b = np.searchsorted(ticks.t, (opening, closing))
            if a < b:
                segments[day].append(Quotes(ticks.t[a:b], ticks.bid[a:b], ticks.ask[a:b]))
        print(symbol, f"{year}-{month:02}", f"{len(ticks):,} quotes", flush=True)
    feeds = {}
    for day in days:
        parts = segments[day]
        if len(parts) <= 1:
            feeds[day] = parts[0] if parts else EMPTY
        else:
            feeds[day] = Quotes(*(np.concatenate([getattr(p, field) for p in parts])
                                  for field in ("t", "bid", "ask")))
            assert np.all(np.diff(feeds[day].t) >= 0)
    return feeds, metadata


def summarize_bar(day, quotes, monday_feed=False):
    if not len(quotes):
        return None, "no quotes"
    open_time, close_time = endpoints(day)
    observed_hours = 1 + np.count_nonzero(np.diff(quotes.t // HOUR))
    open_allowance = HOUR
    if monday_feed and day.weekday() == 0:
        sunday_open = datetime.fromtimestamp(open_time/1000, NEW_YORK)
        open_allowance += int(sunday_open.dst().total_seconds() * 1000)
    if quotes.t[0] - open_time > open_allowance or close_time - quotes.t[-1] > HOUR:
        return None, "session boundary farther than one hour"
    if observed_hours < 20:
        return None, "fewer than twenty observed hours"
    mid2 = quotes.bid + quotes.ask
    return (int(mid2.max()), int(mid2.min()), int(mid2[-1])), None


@dataclass(frozen=True)
class Fill:
    day: date
    stamp: int
    side: int
    indices: dict


def paired_fill(day, hour, side, feeds, models=MODELS):
    stamp = at(day, hour, NEW_YORK)
    paired = {model: feeds[day].fill(stamp, cfg[0]) for model, cfg in models.items()}
    if None in paired.values():
        return None
    return Fill(day, stamp, side, paired)


@dataclass(frozen=True)
class Trade:
    enter: Fill
    exit: Fill
    signal_bar: date
    exit_reason: str


def signals_and_positions(feeds, days, start, end, monday_feed=False):
    terminal = max(weekdays(start, end))
    invalid = {}
    missed = []
    trades = []
    history = []
    opened, pending = None, False
    previous_valid = False
    for day in days:
        if day > terminal:
            break
        if day >= start and previous_valid:
            signal_day, (_, _, last_close) = history[-1]
        else:
            signal_day, last_close = None, None
        if day >= start:
            if opened:
                entry, entry_signal = opened
                if signal_day is not None and len(history) >= 11:
                    preceding = [value for _, value in history[-11:-1]]
                    hit = (last_close < min(row[1] for row in preceding) if entry.side > 0
                           else last_close > max(row[0] for row in preceding))
                    pending = pending or hit
                if pending:
                    close = paired_fill(day, 8, -entry.side, feeds)
                    if close:
                        trades.append(Trade(entry, close, entry_signal, "10-day channel"))
                        opened, pending = None, False
                    else:
                        missed.append({"date": day.isoformat(), "type": "pending exit retry"})
            elif signal_day is not None and len(history) >= 21:
                preceding = [value for _, value in history[-21:-1]]
                long = last_close > max(row[0] for row in preceding)
                short = last_close < min(row[1] for row in preceding)
                assert not (long and short)
                if long or short:
                    fill = paired_fill(day, 8, 1 if long else -1, feeds)
                    if fill:
                        opened = fill, signal_day
                    else:
                        missed.append({"date": day.isoformat(), "type": "unfilled entry"})
            if day == terminal and opened:
                entry, entry_signal = opened
                close = paired_fill(day, 16, -entry.side, feeds)
                if not close:
                    raise ValueError(f"Mandatory block close missing on {day}")
                trades.append(Trade(entry, close, entry_signal, "period end"))
        bar, problem = summarize_bar(day, feeds[day], monday_feed)
        previous_valid = bar is not None
        if previous_valid:
            history.append((day, bar))
        else:
            invalid[day.isoformat()] = problem
    return trades, invalid, missed


def price(quotes, side, index):
    return int(quotes.ask[index] if side > 0 else quotes.bid[index])


def spot_mid(quotes, index):
    return (int(quotes.ask[index]) + int(quotes.bid[index]))/2


def trade_paths(trade, feeds, days, model, models=MODELS, commission_from_usd=False):
    enter, close = trade.enter, trade.exit
    _, commission, slippage, financing = models[model]
    side = enter.side
    ei, xi = enter.indices[model], close.indices[model]
    price_in = price(feeds[enter.day], side, ei)
    price_out = price(feeds[close.day], -side, xi)
    if commission_from_usd:
        commission *= spot_mid(feeds[enter.day], ei) / 1e6
    cumulative_units = 0
    paths = {}
    gap_flags = []
    prior_mark = 0.0
    for day in days:
        if day < enter.day:
            continue
        if day > close.day:
            break
        quotes = feeds[day]
        a = ei if day == enter.day else 0
        b = xi+1 if day == close.day else len(quotes)
        mark_quotes = quotes.bid[a:b] if side > 0 else quotes.ask[a:b]
        if len(mark_quotes):
            gross = (mark_quotes.astype(float) - price_in)*side/UNITS_PER_PIP
            path = gross - commission - slippage - cumulative_units * financing
            gaps = np.diff(quotes.t[a:b])
            if len(gaps) and gaps.max() > HOUR:
                gap_flags.append([day.isoformat(), int(gaps.max())])
            prior_mark = float(path[-1])
        else:
            path = np.array([prior_mark])
            gap_flags.append([day.isoformat(), "no marked quotes"])
        if day == close.day:
            path = np.r_[path, prior_mark - slippage]
        else:
            units = 3 if day.weekday() == 2 else 1
            cumulative_units += units
            path = np.r_[path, prior_mark - units * financing]
        prior_mark = float(path[-1])
        paths[day] = {
            "end": prior_mark, "high": float(path.max()), "low": float(path.min()),
            "draw": float(np.max(np.maximum.accumulate(path) - path)),
        }
    quote_return = (price_out - price_in)*side/UNITS_PER_PIP
    assert np.isclose(prior_mark, quote_return - commission - 2*slippage -
                       cumulative_units*financing)
    return paths, {
        "entry_time_utc": utc(feeds[enter.day].t[ei]), "exit_time_utc": utc(feeds[close.day].t[xi]),
        "entry_bid_ask_quote": price_in/1e6, "exit_bid_ask_quote": price_out/1e6,
        "entry_midquote": spot_mid(feeds[enter.day], ei)/1e6,
        "quote_return_pips": quote_return, "commission_pips": commission,
        "residual_slippage_pips": 2*slippage, "financing_debit_pips": cumulative_units*financing,
        "rollover_units": cumulative_units, "net_pips": prior_mark, "held_quote_gaps": gap_flags,
        "most_negative_trade_mark_pips": min([0.0]+[x["low"] for x in paths.values()]),
    }


def drawdown_and_days(trades, feeds, days, model, models=MODELS, commission_from_usd=False):
    realized = peak = drawdown = worst_day = previous = 0.0
    trade_map = {}
    ledger = []
    for trade in trades:
        paths, descriptor = trade_paths(trade, feeds, days, model, models, commission_from_usd)
        for day, segment in paths.items():
            assert day not in trade_map
            trade_map[day] = segment, day == trade.exit.day
        ledger.append(descriptor)
    daily = {}
    for day in days:
        if day in trade_map:
            segment, settled = trade_map[day]
            floor, ceiling = realized + segment["low"], realized + segment["high"]
            drawdown = max(drawdown, peak - floor, segment["draw"])
            peak = max(peak, ceiling)
            worst_day = max(worst_day, previous - floor)
            current_equity = realized + segment["end"]
            if settled:
                realized = current_equity
        else:
            current_equity = realized
        daily[day.isoformat()] = {"equity_pips": current_equity, "change_pips": current_equity - previous,
                                  "running_drawdown_pips": drawdown, "running_peak_pips": peak,
                                  "floor_pips": floor if day in trade_map else current_equity}
        previous = current_equity
    return {"net_pips": realized, "max_drawdown_pips": drawdown,
            "worst_risk_day_loss_pips": worst_day, "daily": daily}, ledger


def bootstrap(values):
    values = np.asarray(values)
    width = 10
    n = len(values)
    generator = np.random.default_rng(20261126)
    start = generator.integers(0, n, size=(5000, (n + width-1)//width, 1))
    samples = values[((start+np.arange(width)) % n).reshape(5000, -1)[:, :n]]
    return [float(x) for x in np.quantile(samples.mean(axis=1), (.025, .975))]


def model_combine(first, second, names):
    final = {}
    for name in names:
        a, b = first[name], second[name]
        offset = a["net_pips"]
        peak = max((d["running_peak_pips"] for d in a["daily"].values()), default=0)
        worst_against_first_peak = max(peak-offset-d["floor_pips"] for d in b["daily"].values())
        all_days = list(a["daily"].values())+list(b["daily"].values())
        final[name] = {
            "net_pips": offset+b["net_pips"],
            "max_drawdown_pips": max(a["max_drawdown_pips"], b["max_drawdown_pips"],
                                     worst_against_first_peak),
            "worst_risk_day_loss_pips": max(a["worst_risk_day_loss_pips"],
                                            b["worst_risk_day_loss_pips"]),
            "bootstrap_daily_mean_ci95": bootstrap([d["change_pips"] for d in all_days]),
        }
    return final


def analyze(symbol, monday_feed=False):
    all_days = list(weekdays(WARMUP, END))
    feeds, sources = load_tick_days(symbol, all_days)
    cohorts = {}
    for label, (start, end) in COHORTS.items():
        positions, invalid, missed = signals_and_positions(feeds, all_days, start, end, monday_feed)
        days = list(weekdays(start, end))
        setups = {}
        ledger = []
        for trade in positions:
            mid_entry = spot_mid(feeds[trade.enter.day], trade.enter.indices["quote_only"])
            mid_exit = spot_mid(feeds[trade.exit.day], trade.exit.indices["quote_only"])
            ledger.append({
                "entry_day": trade.enter.day.isoformat(), "exit_day": trade.exit.day.isoformat(),
                "intended_entry_utc": utc(trade.enter.stamp), "intended_exit_utc": utc(trade.exit.stamp),
                "signal_day": trade.signal_bar.isoformat(), "side": trade.enter.side,
                "exit_reason": trade.exit_reason,
                "midquote_net": (mid_exit-mid_entry)*trade.enter.side/UNITS_PER_PIP,
                "calendar_days_held": (trade.exit.day-trade.enter.day).days, "models": {},
            })
        for model in MODELS:
            setups[model], rows = drawdown_and_days(positions, feeds, days, model)
            for item, price_leg in zip(ledger, rows):
                item["models"][model] = price_leg
        cohorts[label] = {
            "start": start.isoformat(), "end": end.isoformat(),
            "trades": len(positions), "ledger": ledger, "models": setups,
            "immediate_midquote_pips": sum(t["midquote_net"] for t in ledger),
            "invalid_bars": {d: why for d, why in invalid.items() if start.isoformat() <= d <= end.isoformat()},
            "unfilled_orders": missed, "scheduled_weekdays": len(days),
        }
    full = model_combine(*[h["models"] for h in cohorts.values()], MODELS)
    checks = {
        "positive_in_both_blocks_at_base_and_stress": all(
            x["models"][name]["net_pips"] > 0 for x in cohorts.values() for name in ("base", "stress")),
        "at_least_five_trades_in_both_blocks": all(x["trades"] >= 5 for x in cohorts.values()),
        "stress_drawdown_at_most_300_pips": full["stress"]["max_drawdown_pips"] <= 300,
        "stress_bootstrap_lower_bound_above_zero": full["stress"]["bootstrap_daily_mean_ci95"][0] > 0,
    }
    return {"archive_provenance": sources, "cohorts": cohorts, "full": full, "gates": checks,
            "passes": all(checks.values())}


def main():
    monday_feed = "--monday-feed" in sys.argv[1:]
    report = {"spec_sha256": digest(OUTPUT/"daily-fx-breakout-spec.txt"), "cost_model": MODELS,
              "symbols": {}, "coverage_sensitivity": (
                  "Monday opening tolerance extended by one hour in New York daylight time; "
                  "post-hoc coverage diagnostic, original specification governs the primary run."
                  if monday_feed else None)}
    for symbol in ("GBPUSD", "NZDUSD"):
        report["symbols"][symbol] = analyze(symbol, monday_feed)
        path = OUTPUT/("daily-fx-monday-coverage-check.json" if monday_feed else
                       "daily-fx-breakout-results.json")
        temporary = path.with_suffix(".tmp")
        temporary.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
        temporary.replace(path)
        r = report["symbols"][symbol]
        print(symbol, r["gates"], r["full"]["stress"], flush=True)


if __name__ == "__main__":
    main()

