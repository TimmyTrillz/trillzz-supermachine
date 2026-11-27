"""Test one afternoon gold pullback alongside archived Nasdaq route fills."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from itertools import groupby
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gold-ny-rejection"))
from replay_gold import FEES, OPENING, allowed_news, bars, clock, execute, read_month, replay, screen, sha
from collect import efficiency, move

START, ANCHOR, FIRST_ENTRY, LAST_ENTRY, EXIT = 750, 855, 885, 930, 990
LEG = "gold_afternoon_pullback"


def signal(quotes, day):
    if quotes is None:
        return "no_quotes", None
    candles = bars(quotes, START, day)
    impulse = candles.slice(START, ANCHOR)
    if impulse is None:
        return "incomplete_signal_bars", None
    scale = float(np.median(impulse[:, 1] - impulse[:, 2]))
    advance = move(impulse)
    if scale <= 0 or abs(advance) < 1.5 * scale or efficiency(impulse) < .55:
        return "no_impulse", None
    direction = 1 if advance > 0 else -1
    anchor = impulse[-1, 3]
    retracement = 0.
    for minute in range(ANCHOR, LAST_ENTRY, 15):
        candle = candles.table.get(minute)
        if candle is None:
            return "incomplete_signal_bars", None
        opening, high, low, close = candle
        adverse = low if direction > 0 else high
        retracement = max(retracement, direction * (anchor - adverse))
        if retracement > .60 * abs(advance):
            return "pullback_too_deep", None
        if (minute + 15 >= FIRST_ENTRY and retracement >= .25 * abs(advance)
                and direction * (close - anchor) > -.25 * abs(advance)
                and direction * (close - opening) >= .25 * scale):
            extreme = anchor - direction * retracement
            stop = max(1., scale, direction * (close - extreme) + .15 * scale)
            return "signal", (minute + 15, direction, stop)
    return "no_resumption", None


def frozen_nasdaq(year):
    if year == 2015:
        directory, ledger = "quiet-gap", "frozen"
    else:
        directory, ledger = "nasdaq-regime", "routed"
    location = HERE.parent / directory
    tape = location / f"Q4-{year}.json"
    calendar = location / f"NEWS-{year}Q4.csv"
    data = json.loads(tape.read_text(encoding="utf-8"))
    return tape, calendar, data["dates"], data["ledger"][ledger]


def score(rows, reference, dates, minimum):
    nasdaq = replay(reference, dates, minimum, challenge=False)
    gold = replay(rows, dates, minimum, challenge=False)
    combined = replay(reference + rows, dates, minimum, challenge=False)
    gap = nasdaq["maximum_gap"]
    extra = [row for row in combined["trades"]
             if row["leg"] == LEG and gap["start"] < row["date"] < gap["end"]]
    if any(row["reason"] == "position_already_open" for row in combined["skipped"]):
        raise ValueError("Gold and Nasdaq executions overlap")
    commission = {(row["date"], row["entry_ms"]): row["fee"] for row in rows}
    paid = sum(row["lot"] * commission[row["date"], row["entry_ms"]] for row in gold["trades"])
    return dict(nasdaq=nasdaq, gold=gold, combined=combined,
                fills_inside_nasdaq_gap=extra, gold_commissions=round(paid, 4))


def run(year):
    saved_path, calendar, labels, reference = frozen_nasdaq(year)
    days = list(map(date.fromisoformat, labels))
    calendars = [screen.sealed_news(calendar)]
    last_nasdaq = defaultdict(int)
    for row in reference:
        last_nasdaq[row["date"]] = max(last_nasdaq[row["date"]], row["exit_ms"])
    fills = {profile: [] for profile in FEES}
    logs, sources = [], []
    for (y, m), group in groupby(days, key=lambda d: (d.year, d.month)):
        archive = OPENING / "histdata" / f"XAUUSD_{y}{m:02}.zip"
        month = list(group)
        quotes, source = read_month(archive, month, lambda d: (clock(d, START)[0], clock(d, EXIT + 1)[0]))
        sources.append(source)
        for day in month:
            q = quotes.get(day)
            state, instruction = signal(q, day)
            label = str(day)
            log = dict(date=label, state=state)
            logs.append(log)
            if instruction is None:
                continue
            minute, direction, stop = instruction
            at, end = (clock(day, t)[1] for t in (minute, EXIT))
            log.update(minute=minute, direction=direction, stop=stop)
            if at <= last_nasdaq[label]:
                raise ValueError(f"Gold signal before Nasdaq is flat on {label}")
            log["execution"] = allowed_news(day, minute, calendars, exit_minute=EXIT)
            if log["execution"] != "clear":
                continue
            index = int(np.searchsorted(q[0], at + 1000))
            if index < len(q[0]) and q[0][index] - at <= 30_000 and q[2][index] - q[1][index] > .25 * stop:
                log["execution"] = "spread_veto"
                continue
            for profile, fee in FEES.items():
                fill = execute("XAUUSD", q, at, end, direction, stop, "stress",
                               opening_commission_rate=fee)
                if fill is None:
                    log["execution"] = "unreconstructed"
                else:
                    fills[profile].append(dict(date=label, leg=LEG, time=minute, **fill))
        print(year, m, len(logs), {k: len(v) for k, v in fills.items()}, flush=True)
    close = str(date(year, 12, 31))
    account_dates = labels if close == labels[-1] else labels + [close]
    footprint = lambda rows: [(row["date"], row["entry_ms"], row["exit_ms"], row["reason"]) for row in rows]
    if len({tuple(footprint(rows)) for rows in fills.values()}) != 1:
        raise ValueError("The commission models produced different quote executions")
    accounts = {profile: {f"{lot:.2f}": score(rows, reference, account_dates, lot)
                          for lot in (.01, .10)}
                for profile, rows in fills.items()}
    coverage = dict(Counter(row["state"] for row in logs))
    executions = dict(Counter(row["execution"] for row in logs if "execution" in row))
    reliable = not ({"no_quotes", "incomplete_signal_bars"} & coverage.keys()
                    or {"unreconstructed", "calendar_unavailable"} & executions.keys())
    qualifies = reliable and all(
        a["gold"]["net"] > 0 and a["combined"]["net"] > 0
        and a["gold"]["status"] == a["combined"]["status"] == "sample_ended"
        and a["combined"]["maximum_gap"]["days"] < 30
        and any(row["leg"] == LEG for row in a["combined"]["trades"])
        for variants in accounts.values() for a in (variants["0.01"],))
    return dict(year=year, dates=account_dates, coverage=coverage, executions=executions,
                logs=logs, sources=sources, fills=fills, accounts=accounts, qualifies=qualifies,
                provenance={p.name: sha(p) for p in (
                    saved_path, calendar, HERE / "PROTOCOL.md", Path(__file__), HERE.parent / "collect.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year", type=int, choices=(2015, 2016, 2018))
    args = parser.parse_args()
    output = run(args.year)
    (HERE / f"Q4-{args.year}.json").write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(args.year, output["coverage"], output["executions"], output["qualifies"])
