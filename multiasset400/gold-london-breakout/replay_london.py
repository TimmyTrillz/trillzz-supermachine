"""Screen one London gold breakout on the fixed account and execution model."""
import argparse
from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta, timezone
import json
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "gold-ny-rejection"))
from replay_gold import FEES, OPENING, allowed_news, bars, clock, execute, read_month, replay, screen, sha

LONDON = ZoneInfo("Europe/London")
NY = ZoneInfo("America/New_York")
START, RANGE_END, FIRST_ENTRY, LAST_ENTRY, EXIT = 60, 420, 435, 630, 720
LEG = "gold_london_breakout"


def london_at(day, minute):
    return datetime.combine(day, time(*divmod(minute, 60)), LONDON)


def utc_ms(local):
    return int(local.timestamp() * 1000)


def broker_clock(day, minute):
    utc, broker = clock(day, 480)
    return utc_ms(london_at(day, minute)) + broker - utc


def source_intervals(day):
    # The fixed-EST reader converts intraday time-of-day fields from one date.
    # Split at fixed-EST midnight so post-midnight ticks keep their calendar day.
    midnight = utc_ms(datetime.combine(day, time(5), timezone.utc))
    return ((utc_ms(london_at(day, START)), midnight),
            (midnight, utc_ms(london_at(day, EXIT + 1))))


def quotes_by_day(days):
    need = defaultdict(list)
    for day in days:
        for part, (start, _) in enumerate(source_intervals(day)):
            partition = (datetime.fromtimestamp(start / 1000, timezone.utc)
                         - timedelta(hours=5)).date().replace(day=1)
            need[partition, part].append(day)
    parts, sources = defaultdict(list), []
    for month, part in sorted(need):
        archive = OPENING / "histdata" / f"XAUUSD_{month:%Y%m}.zip"
        quotes, meta = read_month(archive, need[month, part], lambda day: source_intervals(day)[part])
        if part == 0 or (month, 0) not in need:
            sources.append(meta)
        for day, tape in quotes.items():
            parts[day].append((part, tape))
    merged = {}
    for day, chunks in parts.items():
        ordered = [tape for _, tape in sorted(chunks)]
        merged[day] = tuple(np.concatenate(arrays) for arrays in zip(*ordered))
        if np.any(np.diff(merged[day][0]) < 0):
            raise ValueError(f"Quote time reversal on {day}")
    return merged, sources


def signal(q, day):
    if q is None:
        return "no_quotes", None
    # Rebase only the signal bars. Orders and account checks use the actual quote clock.
    shift = broker_clock(day, START) - clock(day, START)[1]
    table = bars((q[0] - shift, q[1], q[2]), START, day)
    overnight = table.slice(START, RANGE_END)
    if overnight is None:
        return "incomplete_range", None
    upper, lower = overnight[:, 1].max(), overnight[:, 2].min()
    previous = overnight[-1, 3]
    if upper - lower > .0035 * previous:
        return "range_too_wide", None
    scale = float(np.median(overnight[-8:, 1] - overnight[-8:, 2]))
    for minute in range(FIRST_ENTRY - 15, LAST_ENTRY, 15):
        candle = table.table.get(minute)
        if candle is None:
            return "incomplete_signal_bars", None
        opening, high, low, close = candle
        body = close - opening
        if lower <= previous <= upper and abs(body) >= max(.50 * scale, .50 * (high - low)):
            if close > upper and close >= upper + .10 * scale and body > 0:
                return "signal", (minute+15, 1, float(max(1.50, 1.25*scale, close-low+.15*scale)))
            if close < lower and close <= lower - .10 * scale and body < 0:
                return "signal", (minute+15, -1, float(max(1.50, 1.25*scale, high-close+.15*scale)))
        previous = close
    return "no_breakout", None


def score(rows, reference, dates, minimum):
    nasdaq = replay(reference, dates, minimum, challenge=False)
    gold = replay(rows, dates, minimum, challenge=False)
    combined = replay(rows + reference, dates, minimum, challenge=False)
    gap = nasdaq["maximum_gap"]
    if any(row["reason"] == "position_already_open" for row in combined["skipped"]):
        raise ValueError("Gold and Nasdaq executions overlap")
    fees = {(row["date"], row["entry_ms"]): row["fee"] for row in rows}
    return dict(nasdaq=nasdaq, gold=gold, combined=combined, fills_inside_nasdaq_gap=[
        row for row in combined["trades"]
        if row["leg"] == LEG and gap["start"] < row["date"] < gap["end"]],
        gold_commissions=round(sum(row["lot"] * fees[row["date"],row["entry_ms"]]
                                   for row in gold["trades"]), 4))


def run(year):
    regime = HERE.parent / "nasdaq-regime"
    saved = regime / f"Q4-{year}.json"
    calendar = {
        2016: regime / "NEWS-2016Q4.csv",
        2019: HERE.parent / "exit-path-audit/NEWS-2019Q4.csv",
        2020: OPENING / "NEWS-2020-2021.csv",
    }[year]
    reference = json.loads(saved.read_text(encoding="utf-8"))
    labels = reference["dates"]
    days = list(map(date.fromisoformat, labels))
    archived = reference["ledger"]["routed"]
    calendars = [screen.sealed_news(calendar)]
    quotes, sources = quotes_by_day(days)
    logs, fills = [], {key: [] for key in FEES}
    for day in days:
        label = str(day)
        q = quotes.get(day)
        open_nasdaq = clock(day, 570)[1]
        until = broker_clock(day, EXIT)
        if until + 30_000 >= open_nasdaq:
            raise ValueError(f"London cutoff too late for Nasdaq on {day}")
        state, event = signal(q, day)
        log = dict(date=label, state=state)
        logs.append(log)
        if event is None:
            continue
        minute, direction, stop = event
        at = broker_clock(day, minute)
        ny_entry, ny_exit = (london_at(day, m).astimezone(NY) for m in (minute,EXIT))
        log.update(london_minute=minute, direction=direction, stop=stop)
        log["execution"] = allowed_news(day, ny_entry.hour*60+ny_entry.minute, calendars,
                                        exit_minute=ny_exit.hour*60+ny_exit.minute)
        if log["execution"] != "clear":
            continue
        index = int(np.searchsorted(q[0], at+1000))
        if index < len(q[0]) and q[0][index] - at <= 30_000 and q[2][index] - q[1][index] > .25 * stop:
            log["execution"] = "spread_veto"
            continue
        for model, rate in FEES.items():
            row = execute("XAUUSD", q, at, until, direction, stop, "stress",
                          opening_commission_rate=rate)
            if row is None:
                log["execution"] = "unreconstructed"
                continue
            if row["exit_ms"] >= open_nasdaq:
                raise ValueError(f"Gold execution after Nasdaq open on {day}")
            fills[model].append(dict(date=label, time=minute, leg=LEG, **row))

    end = str(date(year,12,31))
    account_days = labels if labels[-1] == end else labels + [end]
    footprint = lambda rows: [(r["date"], r["entry_ms"], r["exit_ms"], r["reason"]) for r in rows]
    if footprint(fills["stellar_lite_per_side"]) != footprint(fills["opening_formula"]):
        raise ValueError("Commission changed the raw fills")
    accounts = {model: {f"{lot:.2f}": score(rows, archived, account_days, lot)
                        for lot in (.01,.10)} for model, rows in fills.items()}
    coverage = dict(Counter(log["state"] for log in logs))
    executions = dict(Counter(log["execution"] for log in logs if "execution" in log))
    missing = sum(coverage.get(key, 0) for key in ("no_quotes", "incomplete_range", "incomplete_signal_bars"))
    primary = [lots["0.01"] for lots in accounts.values()]
    qualifies = not (missing or {"unreconstructed","calendar_unavailable"} & executions.keys()) and all(
        a["gold"]["net"] > 0 and a["combined"]["net"] > 0
        and a["gold"]["status"] == a["combined"]["status"] == "sample_ended"
        and a["combined"]["maximum_gap"]["days"] < 30 for a in primary)
    return dict(year=year, dates=account_days, coverage=coverage, executions=executions,
                logs=logs, sources=sources, fills=fills, accounts=accounts, qualifies=qualifies,
                provenance={p.name: sha(p) for p in (saved,calendar,Path(__file__),
                    HERE / "PROTOCOL.md", HERE.parent / "collect.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year", type=int, choices=(2016, 2019, 2020))
    args = parser.parse_args()
    result = run(args.year)
    (HERE / f"Q4-{args.year}.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(args.year,result["coverage"],result["executions"],result["qualifies"])
