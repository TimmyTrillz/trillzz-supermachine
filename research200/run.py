"""Replay 20 frozen direction recipes and 10 clock/holding configurations."""
from bisect import bisect_left
from collections import Counter, defaultdict
import csv
from datetime import date, datetime, time, timedelta
import gzip
import json
import math
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "phase400"))
from run import execution, digest, screen, LOT, STEP_RISK


NAMES = (
    "15-minute reversal", "30-minute reversal", "Hour continuation", "Two-hour continuation",
    "Moving-average separation", "Typical-price snapback", "Range-location fade",
    "Semivariance continuation", "Wick-pressure fade", "Efficient trend", "Large-body fade",
    "Breadth continuation", "Linear fitted trend", "Acceleration", "Close-location pressure",
    "Volatility-conditioned drift", "Close-return median continuation", "Prior channel release",
    "Swing migration", "Directional flow reversal",
)
CLOCKS = (12, 18, 24, 30, 36)  # 15-minute intervals since 05:30 London.
SLOTS = tuple((clock, duration) for clock in CLOCKS for duration in (60, 180))
CONFIGS = tuple((rule, slot) for rule in range(len(NAMES)) for slot in range(len(SLOTS)))
AUD_DAYS = list(screen.days(date(2023, 1, 1), date(2025, 1, 1)))
AUD_INDEX = {day.isoformat(): i for i, day in enumerate(AUD_DAYS)}
AUD_DATE = [day.toordinal() for day in AUD_DAYS]
MINUTE = screen.MINUTE


def signals(w):
    o, h, lo, c = w.T
    change = np.diff(c)
    body = c - o
    ranges = h - lo
    bottom, top = lo.min(), h.max()
    location = (c[-1] - bottom) / max(top - bottom, 1)
    displacement = c[-1] - o[0]
    travel = abs(c[0] - o[0]) + np.abs(change).sum()
    wick = (np.minimum(o, c) - lo) - (h - np.maximum(o, c))
    semivariance = np.square(change[change > 0]).sum() - np.square(change[change < 0]).sum()
    hi_old, hi_new = h[:4].max(), h[4:].max()
    lo_old, lo_new = lo[:4].min(), lo[4:].min()
    release = (c[-1] > h[3:7].max()) - int(c[-1] < lo[3:7].min())
    swing = int(hi_new > hi_old and lo_new > lo_old) - int(hi_new < hi_old and lo_new < lo_old)
    scores = np.array((
        -change[-1], c[5] - c[7], c[7] - c[3], displacement,
        c[4:].mean() - c[:4].mean(), ((h + lo + c) / 3).mean() - c[-1],
        int(location <= .25) - int(location >= .75) if top > bottom else 0,
        semivariance, wick[4:].sum(),
        displacement if abs(displacement) >= .35 * travel else 0,
        -body[-1] if abs(body[-1]) >= np.median(np.abs(body[:-1])) else 0,
        np.sign(body).sum(), np.dot(np.arange(8) - 3.5, c - c.mean()),
        (c[7] - o[4]) - (c[3] - o[0]), ((2 * c - h - lo) / np.maximum(ranges, 1)).sum(),
        displacement if np.median(ranges[4:]) > np.median(ranges[:4]) else -displacement,
        np.median(change), release, swing, -(body / np.maximum(ranges, 1)).sum(),
    ))
    return np.where(np.abs(scores) < 1e-8, 0, np.sign(scores)).astype(np.int8)


def scan(pair, quotes, dates, events, coverage, trades, audit):
    for day in dates:
        start = int(datetime.combine(day, time(5, 30), screen.LONDON).timestamp()) * 1000
        edges = start + np.arange(42) * 15 * MINUTE
        bars = screen.candles(quotes, edges, np.searchsorted(quotes.t, edges))
        directions = {}
        stamp = day.isoformat()
        for slot, (clock, minutes) in enumerate(SLOTS):
            bucket = coverage[(pair, day.year, slot)]
            bucket["windows"] += 1
            window = bars[clock - 8:clock]
            if not np.isfinite(window).all():
                bucket["bad_candles"] += 1
                continue
            at, until = int(edges[clock]), int(edges[clock] + minutes * MINUTE)
            first = int(np.searchsorted(events, at - 15 * MINUTE))
            if first < len(events) and events[first] <= until + 15 * MINUTE:
                bucket["news"] += 1
                continue
            if clock not in directions:
                directions[clock] = signals(window)
            signals_at = directions[clock]
            for mode in screen.MODELS:
                fills = {side: execution(quotes, at, until, side, mode) for side in (-1, 1)}
                if any(fill is None for fill in fills.values()):
                    bucket[mode + "_unfillable"] += 1
                    continue
                bucket[mode + "_covered"] += 1
                for rule, raw_side in enumerate(signals_at):
                    if not raw_side:
                        continue
                    side = int(raw_side)
                    config = rule * len(SLOTS) + slot + 1
                    row = dict(date=stamp, control=fills[-side]["pnl"], **fills[side])
                    trades[(config, pair, mode)].append(row)
                    audit.writerow(dict(config=config, pair=pair, mode=mode, **row))


def adjusted_p(trades):
    days = [d for d in AUD_DAYS if d.year == 2024]
    index = {day.isoformat(): i for i, day in enumerate(days)}
    daily = np.zeros((len(days), len(CONFIGS)))
    for config in range(1, len(CONFIGS) + 1):
        for row in trades[(config, "AUDUSD", "stress")]:
            if row["date"] in index:
                daily[index[row["date"]], config - 1] = row["pnl"]
    means = daily.mean(axis=0)
    scale = daily.std(axis=0)
    scale[scale == 0] = np.inf
    observed = means / scale
    rng = np.random.default_rng(261126)
    block_starts = rng.integers(0, len(days), size=(4999, math.ceil(len(days) / 10), 1))
    choices = ((block_starts + np.arange(10)) % len(days)).reshape(4999, -1)[:, :len(days)]
    frequencies = np.array([np.bincount(row, minlength=len(days)) for row in choices])
    null_max = ((frequencies @ ((daily - means) / scale)) / len(days)).max(axis=1)
    return [(1 + int(np.count_nonzero(null_max >= x))) / 5000 for x in observed]


def challenge(rows, max_idle):
    sequence = [(AUD_INDEX[r["date"]], r["pnl"], r["low"], r["quick"]) for r in rows]
    offsets = [item[0] for item in sequence]
    results = Counter()
    phase1_passes, pass_days = 0, []
    best_phase1 = 0.0
    for start in range(len(AUD_DAYS) - 179):
        stop = start + 180
        status, stage = "unfinished", 1
        balance, wins, quick = 5000.0, 0.0, 0.0
        trading_days, last = 0, start
        i = bisect_left(offsets, start)
        while i < len(sequence):
            idx, pnl, low, quick_exit = sequence[i]
            if idx >= stop:
                break
            i += 1
            if AUD_DATE[idx] - AUD_DATE[last] >= max_idle:
                status = "inactivity"
                break
            budget = min(12.50, balance - 4750 - .01)
            lots = math.floor(budget / STEP_RISK) / 100
            if lots < .01:
                continue
            ratio = lots / LOT
            open_loss = low * ratio
            if balance + open_loss <= 4600 or open_loss <= -200:
                status = "hard_breach"
                break
            if balance + open_loss <= 4750:
                status = "internal_floor"
                break
            if open_loss <= -37.50:
                # Such a path needs a fresh quote replay of the earlier emergency exit.
                status = "internal_daily_stop"
                break
            profit = pnl * ratio
            balance += profit
            if stage == 1:
                best_phase1 = max(best_phase1, balance - 5000)
            last = idx
            trading_days += int(abs(profit) > 1e-8)
            if profit > 0:
                wins += profit
                if quick_exit:
                    quick += profit
            target = 5400 if stage == 1 else 5200
            if balance >= target and trading_days >= 2 and quick < .30 * wins:
                if stage == 2:
                    status = "joint_pass"
                    pass_days.append(idx - start + 1)
                    break
                phase1_passes += 1
                stage, balance, wins, quick, trading_days = 2, 5000.0, 0.0, 0.0, 0
                last = min(idx + 1, stop - 1)
        if status == "unfinished" and AUD_DATE[stop - 1] - AUD_DATE[last] >= max_idle:
            status = "inactivity"
        results[status] += 1
    return dict(starts=len(AUD_DAYS) - 179, phase1=phase1_passes, joint=results["joint_pass"],
                outcomes=dict(results), best_phase1_booked=round(best_phase1, 2),
                median_days_to_joint=float(np.median(pass_days)) if pass_days else None)


def evaluate(trades):
    adjusted = adjusted_p(trades)
    output = []
    for config, (rule, slot) in enumerate(CONFIGS, 1):
        clock, duration = SLOTS[slot]
        hour, minute = divmod(330 + clock * 15, 60)
        stats = {}
        for pair, years in (("AUDUSD", ("2023", "2024")), ("EURUSD", ("2025", "2026"))):
            stats[pair] = {}
            for mode in screen.MODELS:
                rows = trades[(config, pair, mode)]
                stats[pair][mode] = {year: screen.metrics([r for r in rows if r["date"].startswith(year)]) for year in years}
                stats[pair][mode]["all"] = screen.metrics(rows)
        aud = stats["AUDUSD"]
        paths = {mode: challenge(trades[(config, "AUDUSD", mode)], 30) for mode in screen.MODELS}
        paths_60 = {mode: challenge(trades[(config, "AUDUSD", mode)], 60) for mode in screen.MODELS} if any(p["phase1"] for p in paths.values()) else None
        gates = dict(
            sample=all(m["all"]["trades"] >= 100 and min(m[y]["trades"] for y in ("2023", "2024")) >= 35 for m in aud.values()),
            positive=all(m[y]["net"] > 0 for m in aud.values() for y in ("2023", "2024")),
            pf=(aud["base"]["all"]["pf"] or 0) >= 1.2,
            top5=aud["stress"]["all"]["without_top5"] > 0,
            adjusted_p=adjusted[config - 1] <= .05,
            target=all(p["joint"] / p["starts"] >= .60 and p["outcomes"].get("hard_breach", 0) / p["starts"] <= .05
                       for p in paths.values()),
        )
        output.append(dict(id=config, rule=NAMES[rule], time=f"{hour:02d}:{minute:02d}", minutes=duration,
                           stats=stats, challenges=paths, inactivity_60=paths_60,
                           familywise_p=adjusted[config - 1], gates=gates, qualifies=all(gates.values())))
    return output


def main():
    sources, trades, coverage = [], defaultdict(list), defaultdict(Counter)
    codex = Path.home() / "Documents/Codex/2026-11-26"
    news = HERE.parent / "artifacts/stellar-news.csv"
    events, (news_start, news_end) = screen.sealed_news(news)
    assert news_start < 1672531200000 and news_end >= 1793491200000
    feeds = (
        ("AUDUSD", codex / "go-x20-2/work/m21-ticks", [(y, m) for y in (2023, 2024) for m in range(1, 13)]),
        ("EURUSD", codex / "go-x20/work/quotes", [(2025, m) for m in range(7, 13)] + [(2026, m) for m in range(2, 11)]),
    )
    audit_path = HERE / "TRADE-LEDGER.csv.gz"
    with gzip.open(audit_path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["config", "pair", "mode", "date", "control", "pnl", "low",
                               "high", "drawdown", "side", "reason", "fill_ms", "exit_ms", "quick"])
        writer.writeheader()
        for pair, folder, months in feeds:
            for year, month in months:
                quotes, source = screen.load_month(folder / f"{pair}_{year}{month:02d}.zip", year, month)
                first = date(year, month, 1)
                end = (first.replace(day=28) + timedelta(days=4)).replace(day=1)
                scan(pair, quotes, screen.days(first, end), events, coverage, trades, writer)
                sources.append(dict(pair=pair, **source))
                print(pair, first.isoformat(), len(quotes.t), "quotes", flush=True)
    outcomes = evaluate(trades)
    total = sum(len(g) for g in trades.values())
    artifact = dict(sources=sources, trade_count=total, holdout_opened=False, lot=LOT,
                    sha256={p.name: digest(p) for p in (Path(__file__), HERE/"PROTOCOL.md", news, audit_path)},
                    coverage={f"{pair}-{year}-{slot}": dict(v) for (pair, year, slot), v in coverage.items()},
                    strategies=outcomes)
    (HERE / "RESULTS.json").write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(f"{len(outcomes)} configurations | {total:,} modeled trades | {sum(x['qualifies'] for x in outcomes)} qualifiers")


if __name__ == "__main__":
    main()
