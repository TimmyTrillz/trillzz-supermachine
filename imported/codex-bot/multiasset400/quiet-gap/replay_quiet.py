"""Screen one frozen calendar-driven long beside the unchanged Nasdaq router."""
import argparse
from collections import Counter
from datetime import date, timedelta
from itertools import groupby
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "nasdaq-regime"))
from replay_regime import (
    EXCLUSIONS, OPENING, THRESHOLD, allowed_news, bars, cash_close, clock,
    execute, prior_volatility, read_month, replay, screen, sha, signals,
)

CLOSED = {"2015-09-07", "2015-11-26", "2015-12-25", "2016-11-24", "2016-12-26",
          "2017-11-23", "2017-12-25"}
SHORT = {"2015-11-27", "2015-12-24", "2016-11-25", "2017-11-24"}
ENTRY, EXIT = 810, 955
NAME = "turn_of_month"


def turn_days(sessions):
    result = set()
    for _, group in groupby(sessions, key=lambda day: (day.year, day.month)):
        month = list(group)
        result.update(month[:3])
        result.add(month[-1])
    return result


def candidate(q, day, quiet, scheduled):
    if not scheduled or not quiet:
        return "ineligible", None
    afternoon = bars(q, 690, day).slice(690, ENTRY) if q is not None else None
    if afternoon is None:
        return "incomplete_bars", None
    opening, _, _, close = afternoon[-1]
    if close <= max(opening, afternoon[-2, 3]):
        return "no_signal", None
    stop = max(18., 1.35 * float(np.median(afternoon[:, 1] - afternoon[:, 2])))
    return "signal", (ENTRY, 1, stop)


def account_view(ledger, days, minimum):
    accounts = {
        name: replay(rows, days, minimum, challenge=False)
        for name, rows in ledger.items()
    }
    accounts["combined"] = replay(
        ledger["frozen"] + ledger[NAME], days, minimum, challenge=False)
    gap = accounts["frozen"]["maximum_gap"]
    accounts["fills_inside_frozen_gap"] = [
        fill for fill in accounts["combined"]["trades"]
        if fill["leg"] == NAME and gap["start"] < fill["date"] < gap["end"]
    ] if gap else []
    final = accounts["combined"]
    events = sorted({date.fromisoformat(row["date"]) for row in final["trades"]}
                    | {date.fromisoformat(days[0]), date.fromisoformat(days[-1])})
    expiry = next((a + timedelta(days=30) for a, b in zip(events, events[1:])
                   if (b - a).days >= 30), None)
    accounts["combined_first_expiry"] = str(expiry) if expiry else None
    return accounts


def run(year):
    first, end = date(year, 10, 1), date(year + 1, 1, 1)
    sessions = [d for d in screen.days(date(year, 8, 15), end) if str(d) not in CLOSED]
    turn = turn_days(sessions)
    days = [d for d in sessions if str(d) not in (EXCLUSIONS | SHORT)]
    calendar = (HERE if year != 2016 else HERE.parent / "nasdaq-regime") / f"NEWS-{year}Q4.csv"
    calendars = [screen.sealed_news(calendar)]
    closes, logs, sources = [], [], []
    ledger = {"frozen": [], NAME: []}
    for (y, m), group in groupby(days, key=lambda d: (d.year, d.month)):
        path = OPENING / "histdata" / f"NSXUSD_{y}{m:02}.zip"
        month_days = list(group)
        quotes, meta = read_month(
            path, month_days, lambda d: (clock(d, 480)[0], clock(d, 961)[0]))
        sources.append(meta)
        for d in month_days:
            q = quotes.get(d)
            vol = prior_volatility(closes)
            closes.append(cash_close(q, d))
            if d < first:
                continue
            route = ("drive" if vol >= THRESHOLD else "fade") if vol is not None else None
            state, events = signals(q, d)
            state_new, event_new = candidate(q, d, route == "fade", d in turn)
            log = dict(date=str(d), route=route, vol=vol, frozen_state=state,
                       candidate_state=state_new, turn=d in turn, outcomes={})
            logs.append(log)
            for key, leg, event, cutoff in (
                ("frozen", route, events.get(route), 870),
                (NAME, NAME, event_new, EXIT),
            ):
                if event is None:
                    continue
                minute, side, stop = event
                news = (allowed_news(d, minute, calendars) if key == "frozen"
                        else allowed_news(d, minute, calendars, exit_minute=cutoff))
                log["outcomes"][key] = news
                if news != "clear":
                    continue
                trade = execute("USTEC", q, clock(d, minute)[1], clock(d, cutoff)[1],
                                side, stop, "stress")
                log["outcomes"][key] = "filled" if trade else "no_reconstructible_fill"
                if trade:
                    ledger[key].append(dict(date=str(d), leg=leg, time=minute,
                                            prior_vol=vol, stop=stop, **trade))
        print(year, m, len(logs), {leg: len(rows) for leg, rows in ledger.items()}, flush=True)
    dates = [row["date"] for row in logs]
    if year == 2016:
        baseline = json.loads((HERE.parent / "nasdaq-regime/Q4-2016.json").read_text())
        keys = ("date", "leg", "time", "prior_vol", "entry_ms", "exit_ms", "pnl", "risk", "low")
        def footprint(rows):
            return [tuple(row[k] for k in keys) for row in rows]
        if dates != baseline["dates"] or footprint(ledger["frozen"]) != footprint(baseline["ledger"]["routed"]):
            raise ValueError("Frozen stream differs from the saved 2016 replay")
    coverage = {
        "router": dict(Counter(row["frozen_state"] for row in logs)),
        "missing_prior_vol": [row["date"] for row in logs if row["route"] is None],
        "candidate": dict(Counter(row["candidate_state"] for row in logs)),
        "uncertain_replays": [
            [row["date"], leg, state] for row in logs for leg, state in row["outcomes"].items()
            if state not in ("filled", "blocked")
        ],
    }
    accounts = {f"{minimum:.2f}": account_view(ledger, dates, minimum)
                for minimum in (.01, .10)}
    primary = accounts["0.01"]
    qualifies = (
        primary[NAME]["net"] > 0 and primary["combined"]["net"] > 0
        and primary[NAME]["status"] == primary["combined"]["status"] == "sample_ended"
        and primary["combined_first_expiry"] is None
        and not coverage["missing_prior_vol"] and all(
            row["candidate_state"] != "incomplete_bars" and row["frozen_state"] == "observed"
            for row in logs)
        and not coverage["uncertain_replays"]
    )
    return dict(year=year, dates=dates, quotes=sources, coverage=coverage, logs=logs,
                ledger=ledger, accounts=accounts, qualifies=qualifies,
                provenance={p.name: sha(p) for p in (calendar, Path(__file__),
                    HERE / "PROTOCOL.md", HERE.parent / "collect.py",
                    HERE.parent / "nasdaq-regime/replay_regime.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("year", type=int, choices=(2015, 2016, 2017))
    args = parser.parse_args()
    result = run(args.year)
    (HERE / f"Q4-{args.year}.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
