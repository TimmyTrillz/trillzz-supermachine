"""Two predeclared development candidates and first-failed-gate census."""
import argparse
from collections import Counter, defaultdict
from itertools import groupby
import json

import numpy as np

from portfolio_tape import move, efficiency, sp500_continuation
from sp500_retest import HERE, OPENING, OPEN, EXIT, NEWS_FILES, allowed_news, bars, clock
from sp500_retest import execute, quote_coverage, read_month, replay, scheduled_days, screen, sha


def gate(b):
    morning, midday = b.slice(570, 690), b.slice(690, 795)
    scale = float(np.median(morning[:, 1] - morning[:, 2]))
    impulse = float(move(morning))
    if scale <= 0 or abs(impulse) < 1.30 * scale:
        return "morning_impulse"
    if efficiency(morning) < .50:
        return "morning_efficiency"
    high, low = midday[:, 1].max(), midday[:, 2].min()
    if high - low > abs(impulse):
        return "midday_width"
    side = 1 if impulse > 0 else -1
    adverse = low if side == 1 else -high
    if adverse < side * morning[0, 0] + .50 * abs(impulse):
        return "midday_depth"
    return "setup" if sp500_continuation(b) is not None else "no_afternoon_break"


def afternoon_pullback(b):
    context = b.slice(690, 810)
    if context is None:
        return None
    scale = float(np.median(context[:, 1] - context[:, 2]))
    impulse = float(move(context[-4:]))
    if scale <= 0 or abs(impulse) < 1.25 * scale or efficiency(context[-4:]) < .50:
        return None
    side = 1 if impulse > 0 else -1
    anchor = side * context[-1, 3]
    adverse = anchor
    for minute in range(825, 901, 15):
        candle = b.table.get(minute - 15)
        if candle is None:
            return None
        op, high, low, close = candle
        adverse = min(adverse, low if side == 1 else -high)
        depth = anchor - adverse
        if depth > .65 * abs(impulse):
            return None
        if (depth >= .25 * abs(impulse) and side * close >= anchor - .25 * abs(impulse)
                and side * (close - op) >= .25 * scale
                and (high - close if side == 1 else close - low) <= .35 * (high - low)):
            return minute, side, float(max(2., 1.25 * scale, side * close - adverse + .15 * scale))
    return None


def test(label):
    days = scheduled_days(label)
    originals = json.loads((HERE / f"SP500-RETEST-{label}-RESULTS.json").read_text())
    calendars = [screen.sealed_news(NEWS_FILES[label])]
    rows = defaultdict(list)
    counts = Counter()
    quality = Counter()
    for (year, month), bucket in groupby(days, key=lambda d: (d.year, d.month)):
        path = OPENING / "histdata" / f"SPXUSD_{year}{month:02}.zip"
        quotes, _ = read_month(path, list(bucket), lambda d: (clock(d, OPEN)[0], clock(d, EXIT + 1)[0]))
        for day, q in quotes.items():
            b = bars(q, OPEN, day)
            if not quote_coverage(q, b, day):
                counts[gate(b)] += 1
            for label_setup, signal in (
                ("original", sp500_continuation(b)),
                ("wider_midday", sp500_continuation(b, require_shallow=False)),
                ("afternoon_pullback", afternoon_pullback(b)),
            ):
                if signal is None:
                    continue
                minute, side, stop = signal
                if allowed_news(day, minute, calendars, exit_minute=EXIT) != "clear":
                    quality[f"{label_setup}_news_blocked"] += 1
                    continue
                f = execute("US500", q, clock(day, minute)[1], clock(day, EXIT)[1], side, stop, "stress")
                if f:
                    rows[label_setup].append(dict(date=str(day), leg="sp500", minute=minute, stop=stop, **f))
                else:
                    quality[f"{label_setup}_no_fill"] += 1
    if len(rows["original"]) != len(originals["fills"]):
        raise ValueError("Frozen baseline fill count differs")
    for a, b in zip(rows["original"], originals["fills"]):
        if a != b:
            raise ValueError(f"Frozen baseline fill differs on {a['date']}")
    if sum(counts.values()) != originals["coverage"]["complete"]:
        raise ValueError("Coverage changed during follow-up")
    strings = list(map(str, days))
    return dict(first_failed_gate=dict(counts), execution_skips=dict(quality),
                protocol=sha(HERE / "SP500-FOLLOWUP-PROTOCOL.md"),
                setup={k: dict(fixed=replay(rows[k], strings), diagnostic=replay(rows[k], strings, challenge=False),
                               fills=rows[k]) for k in ("original", "wider_midday", "afternoon_pullback")})


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("label", choices=("2025", "2026"))
    label = p.parse_args().label
    out = HERE / f"SP500-FOLLOWUP-{label}.json"
    out.write_text(json.dumps(test(label), indent=2) + "\n", encoding="utf-8")
    print(out.name, flush=True)
