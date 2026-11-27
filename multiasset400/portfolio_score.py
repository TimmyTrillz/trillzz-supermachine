"""Select legs on development data, then replay the two fixed holdouts."""
from collections import defaultdict
from datetime import date, timedelta
import json

from portfolio_tape import HERE, LEGS, sha
from score import lots_for

INACTIVITY = 30


def replay(rows, days, minimum=.01, *, challenge=True):
    by_day = defaultdict(list)
    for row in rows:
        adjusted = row | {"margin_per_lot": row["margin_per_lot"] * 10 / 25}
        by_day[row["date"]].append(adjusted)

    equity = low = 5000.
    worst = gross_win = quick_win = 0.
    last = date.fromisoformat(days[0])
    trades, skipped = [], []
    trading_days = set()
    status, stop_date, stopped_leg = "sample_ended", days[-1], None
    for day in days:
        current = date.fromisoformat(day)
        if challenge and (current - last).days >= INACTIVITY:
            status, stop_date = "inactivity", str(last + timedelta(days=INACTIVITY))
            break
        opening_balance = equity
        closed_at = -1
        for row in sorted(by_day[day], key=lambda q: (q["entry_ms"], q["leg"])):
            leg = row["leg"]
            if row["entry_ms"] <= closed_at:
                skipped.append(dict(date=day, leg=leg, reason="position_already_open"))
                continue
            budget = min(50., equity - 4700. - .01, 75. + min(0., equity - opening_balance) - .01)
            volume = lots_for(row, budget, minimum)
            if not volume:
                skipped.append(dict(date=day, leg=leg, reason="below_minimum_volume",
                                    budget=round(budget, 4), minimum_risk=round(minimum * row["risk"], 4)))
                continue

            floating_low = equity + row["low"] * volume
            day_pnl = floating_low - opening_balance
            low, worst = min(low, floating_low), min(worst, day_pnl)
            if day_pnl <= -200. or floating_low <= 4600.:
                status, stop_date, stopped_leg = "hard_breach", day, leg
            elif day_pnl <= -75. or floating_low <= 4700.:
                status, stop_date, stopped_leg = "internal_stop", day, leg

            pnl = row["pnl"] * volume
            equity += pnl
            last = current
            closed_at = row["exit_ms"]
            if abs(pnl) > 1e-8:
                trading_days.add(day)
            if pnl > 0:
                gross_win += pnl
                if row["quick"]:
                    quick_win += pnl
            trades.append(dict(date=day, leg=leg, lot=volume, pnl=round(pnl, 4), balance=round(equity, 4),
                               entry_ms=row["entry_ms"], exit_ms=closed_at,
                               day_low=round(day_pnl, 4), equity_low=round(floating_low, 4)))
            if status != "sample_ended":
                break
            if challenge and equity >= 5400. and len(trading_days) >= 2 and quick_win < .30 * gross_win:
                status, stop_date = "pass", day
                break
        if status != "sample_ended":
            break

    finish = [dict(date=days[0], balance=5000.)] + trades
    peak = max(finish, key=lambda t: t["balance"])
    events = sorted({date.fromisoformat(t["date"]) for t in trades} |
                    {date.fromisoformat(days[0]), date.fromisoformat(stop_date)})
    gaps = [dict(start=str(a), end=str(b), days=(b - a).days) for a, b in zip(events, events[1:])]
    return dict(status=status, start=days[0], end=days[-1], outcome_date=stop_date,
                stopped_leg=stopped_leg, net=round(equity - 5000., 2), lowest_equity=round(low, 2),
                worst_intraday=round(worst, 2), peak=round(peak["balance"] - 5000., 2),
                peak_date=peak["date"], maximum_gap=max(gaps, key=lambda g: g["days"], default=None),
                last_fill=trades[-1]["date"] if trades else None,
                trade_days=len(trading_days), trades=trades, skipped=skipped)


def load(cohort):
    results = {}
    for leg in LEGS:
        path = HERE / f"PORTFOLIO-{cohort.upper()}-{leg.upper()}.json"
        results[leg] = json.loads(path.read_text(encoding="utf-8"))
    protocol = sha(HERE / "PORTFOLIO-PROTOCOL.md")
    if any(result["days"] != results["gold"]["days"] or result["protocol"] != protocol
           for result in results.values()):
        raise ValueError(f"Mismatched date or protocol for {cohort}")
    return results["gold"]["days"], results


def gap_attribution(diagnostics, portfolio):
    """Identify other genuine executable fills inside each leg's longest gap."""
    output = {}
    for leg, own in diagnostics.items():
        gap = own["maximum_gap"]
        if gap is None:
            continue
        output[leg] = dict(gap=gap, standalone_other_fills=[
            t for other, replay in diagnostics.items() if other != leg for t in replay["trades"]
            if gap["start"] < t["date"] < gap["end"]], qualifying_pool_fills=[
                t for t in portfolio["trades"] if t["leg"] != leg and gap["start"] < t["date"] < gap["end"]]
                if portfolio is not None else [])
    return output


def score():
    days, development = load("development")
    screening = {leg: replay(d["stressed_fills"], days, challenge=False)
                 for leg, d in development.items()}
    selected = [leg for leg, r in screening.items() if r["status"] == "sample_ended" and r["net"] > 0.]
    selection = dict(selected=selected, screening=screening)
    (HERE / "PORTFOLIO-SELECTION.json").write_text(json.dumps(selection, indent=2) + "\n", encoding="utf-8")
    print("Frozen selection", selected, {k: v["net"] for k, v in screening.items()}, flush=True)

    output = {"selection": selection, "holdouts": {}}
    for cohort in ("2014", "2015"):
        days, markets = load(cohort)
        individual = {leg: d["stressed_fills"] for leg, d in markets.items()}
        accounts = {}
        for minimum in (.01, .10):
            strict = {leg: replay(rows, days, minimum) for leg, rows in individual.items()}
            diagnostics = {leg: replay(rows, days, minimum, challenge=False)
                           for leg, rows in individual.items()}
            pooled = (replay([r for leg in selected for r in individual[leg]], days, minimum)
                      if selected else None)
            accounts[f"{minimum:.2f}"] = dict(standalone=strict, diagnostic=diagnostics, portfolio=pooled,
                                            gaps=gap_attribution(diagnostics, pooled))
        output["holdouts"][cohort] = accounts
    return output


if __name__ == "__main__":
    result = score()
    (HERE / "PORTFOLIO-RESULTS.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
