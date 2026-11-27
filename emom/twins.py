"""Fixed-exposure random-direction twins for synthetic and later offline use."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
import random
from typing import Mapping, Sequence


TWIN_LIMITS = {
    "per_position": 50.0,
    "aggregate_open_risk": 300.0,
    "daily_loss": 200.0,
    "equity_floor": 9_400.0,
    "gross_notional": 20_000.0,
    "margin": 2_500.0,
}


def _as_date(value) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value)[:10])


def _fixed_exposure_breaches(trades: Sequence[Mapping]) -> list[str]:
    """Check date-overlapping exposure; exposures do not depend on twin side."""
    breaches = set()
    dates = sorted({_as_date(row["entry_date"]) for row in trades}
                   | {_as_date(row["exit_date"]) for row in trades})
    for trade in trades:
        if float(trade["risk_usd"]) > TWIN_LIMITS["per_position"]:
            breaches.add("per_position")
    for day in dates:
        active = [row for row in trades
                  if _as_date(row["entry_date"]) <= day <= _as_date(row["exit_date"])]
        if sum(float(row["risk_usd"]) for row in active) > TWIN_LIMITS["aggregate_open_risk"]:
            breaches.add("aggregate_open_risk")
        if sum(float(row["notional_usd"]) for row in active) > TWIN_LIMITS["gross_notional"]:
            breaches.add("gross_notional")
        if sum(float(row["margin_usd"]) for row in active) > TWIN_LIMITS["margin"]:
            breaches.add("margin")
    return sorted(breaches)


def generate_direction_twins(trades: Sequence[Mapping], observed_net: float,
                             n_twins: int = 10_000,
                             seed: int = 20_261_127,
                             starting_equity: float = 10_000.0) -> dict:
    """Randomize only direction while retaining each frozen trade's schedule.

    Required trade fields: trade_id, entry_date, exit_date, lots, risk_usd,
    notional_usd, margin_usd, gross_long_usd, stressed_costs_by_side (USD),
    daily_gross_long_by_date, observed_side. Costs are already computed under
    the frozen stress case. Daily marks are cumulative gross P&L from entry.
    Exit dates and quantities are fixed across twins; random directions do not
    change the tested event calendar, stop count, or sizing. Per-position and
    overlapping exposure checks are therefore invariant. Daily loss and equity
    floor are evaluated on each twin's close-date net P&L.
    """
    if n_twins < 10_000:
        raise ValueError("At least 10,000 random-direction twins are required")
    if not trades:
        raise ValueError("Cannot generate twins for an empty trade list")
    required = {"trade_id", "entry_date", "exit_date", "lots", "risk_usd",
                "notional_usd", "margin_usd", "gross_long_usd",
                "stressed_costs_by_side", "daily_gross_long_by_date",
                "observed_side"}
    for row in trades:
        missing = required - set(row)
        if missing:
            raise ValueError(f"Trade row missing fields: {sorted(missing)}")
        if row["observed_side"] not in {"long", "short"}:
            raise ValueError("observed_side must be long or short")
        if not {"long", "short"} <= set(row["stressed_costs_by_side"]):
            raise ValueError("stressed costs must be supplied for both directions")
    ids = [row["trade_id"] for row in trades]
    if len(set(ids)) != len(ids):
        raise ValueError("trade_id values must be unique")

    observed = 0.0
    for row in trades:
        gross = float(row["gross_long_usd"])
        side = row["observed_side"]
        observed += (gross if side == "long" else -gross)
        observed -= float(row["stressed_costs_by_side"][side])

    rng = random.Random(seed)
    distribution = []
    total_costs = []
    daily_breach_count = 0
    floor_breach_count = 0
    direction_examples = []
    fixed_breaches = _fixed_exposure_breaches(trades)
    all_days = sorted({_as_date(row["entry_date"]) for row in trades}
                      | {_as_date(row["exit_date"]) for row in trades}
                      | {_as_date(day) for row in trades
                         for day in row["daily_gross_long_by_date"]})
    prepared = []
    for row in trades:
        entry_day = _as_date(row["entry_date"])
        exit_day = _as_date(row["exit_date"])
        marks = {_as_date(day): float(value)
                 for day, value in row["daily_gross_long_by_date"].items()}
        for day in all_days:
            if entry_day < day < exit_day and day not in marks:
                raise ValueError(
                    f"Missing daily mark for open trade {row['trade_id']} on {day}")
        prepared.append((row, entry_day, exit_day, marks))
    for trial in range(n_twins):
        net = 0.0
        costs = 0.0
        outcomes = []
        directions = []
        for row, entry_day, exit_day, marks in prepared:
            side = "long" if rng.getrandbits(1) else "short"
            gross = float(row["gross_long_usd"])
            cost = float(row["stressed_costs_by_side"][side])
            pnl = (gross if side == "long" else -gross) - cost
            net += pnl
            costs += cost
            outcomes.append((entry_day, exit_day, marks, side, gross, cost, pnl))
            directions.append(side)
        equity = starting_equity
        daily_breach = False
        floor_breach = False
        closed_by_day = defaultdict(float)
        floating_by_day = defaultdict(float)
        for entry_day, exit_day, marks, side, gross, cost, pnl in outcomes:
            closed_by_day[exit_day] += pnl
            direction = 1.0 if side == "long" else -1.0
            for day, mark in marks.items():
                if entry_day <= day < exit_day:
                    # Reserve the full stressed round-trip cost while open.
                    floating_by_day[day] += direction * mark - cost
        realized = 0.0
        for day in all_days:
            realized += closed_by_day[day]
            current_equity = starting_equity + realized + floating_by_day[day]
            day_loss = equity - current_equity
            if day_loss > TWIN_LIMITS["daily_loss"]:
                daily_breach = True
            equity = current_equity
            if equity < TWIN_LIMITS["equity_floor"]:
                floor_breach = True
        daily_breach_count += int(daily_breach)
        floor_breach_count += int(floor_breach)
        distribution.append(net)
        total_costs.append(costs)
        if trial < 10:
            direction_examples.append(dict(zip(ids, directions)))

    exceed = sum(value >= observed_net for value in distribution)
    return {
        "n_twins": n_twins,
        "seed": seed,
        "observed_net_recomputed": observed,
        "observed_net_for_test": float(observed_net),
        "one_sided_p": (1 + exceed) / (n_twins + 1),
        "net_distribution": distribution,
        "stress_cost_total_distribution": total_costs,
        "daily_loss_breach_twins": daily_breach_count,
        "equity_floor_breach_twins": floor_breach_count,
        "fixed_exposure_breaches": fixed_breaches,
        "trade_count": len(trades),
        "entry_dates": [str(row["entry_date"]) for row in trades],
        "exit_dates": [str(row["exit_date"]) for row in trades],
        "lots": [float(row["lots"]) for row in trades],
        "risk_usd": [float(row["risk_usd"]) for row in trades],
        "notional_usd": [float(row["notional_usd"]) for row in trades],
        "margin_usd": [float(row["margin_usd"]) for row in trades],
        "direction_examples": direction_examples,
    }
