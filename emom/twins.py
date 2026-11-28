"""Path-consistent random-direction twins for the frozen EMOM portfolio."""

from __future__ import annotations

from collections import defaultdict
from datetime import date
import random
import statistics
from typing import Mapping, Sequence

from emom.execution import InstrumentSpec, estimate_stop_risk, round_trip_costs


TWIN_LIMITS = {
    "per_position": 50.0,
    "aggregate_open_risk": 300.0,
    "daily_loss": 200.0,
    "equity_floor": 9_400.0,
    "gross_notional": 20_000.0,
    "margin": 2_500.0,
}
LOT = 0.01
STRESS_SWAP_MULTIPLE = 2.0
CONTRACT_UNITS = 100_000


def as_date(value) -> date:
    return value if isinstance(value, date) else date.fromisoformat(str(value)[:10])


def _fx_price(trade: Mapping, day: date, pair_price: float) -> float | None:
    if trade["symbol"] == "EURUSD":
        return pair_price
    for raw_day, value in trade.get("eurusd_daily_closes", {}).items():
        if as_date(raw_day) == day:
            return float(value)
    return None


def gross_pnl_usd(spec: InstrumentSpec, side: str, entry: float,
                  exit_price: float, lots: float) -> float:
    """Convert a USD-cross's pair price move into account USD P&L."""
    units = CONTRACT_UNITS * lots
    quote_pnl = units * (exit_price - entry)
    pnl_usd = quote_pnl / exit_price if spec.usd_is_base else quote_pnl
    return pnl_usd if side == "long" else -pnl_usd


def simulate_position_path(trade: Mapping, side: str,
                           instruments: Mapping[str, InstrumentSpec],
                           swap_multiple: float = STRESS_SWAP_MULTIPLE) -> dict:
    """Replay one side through daily closes; stop on its own path or month-end."""
    if side not in {"long", "short"}:
        raise ValueError("side must be long or short")
    required = {"trade_id", "currency", "symbol", "entry_date", "entry_price",
                "lots", "stop_distance", "month_end_date", "daily_closes",
                "swap_roll_dates"}
    missing = required - set(trade)
    if missing:
        raise ValueError(f"Trade missing fields: {sorted(missing)}")
    symbol = trade["symbol"]
    spec = instruments[symbol]
    entry_date = as_date(trade["entry_date"])
    month_end = as_date(trade["month_end_date"])
    entry = float(trade["entry_price"])
    lots = float(trade["lots"])
    distance = float(trade["stop_distance"])
    stop = entry - distance if side == "long" else entry + distance
    close_path = sorted((as_date(day), float(price))
                        for day, price in trade["daily_closes"].items()
                        if entry_date < as_date(day) <= month_end)
    if not close_path or close_path[-1][0] != month_end:
        raise ValueError(f"{symbol} {trade['trade_id']} lacks month-end close")
    exit_date, exit_price, reason = month_end, close_path[-1][1], "month_end"
    for day, close in close_path:
        if (side == "long" and close <= stop) or (side == "short" and close >= stop):
            exit_date, exit_price, reason = day, close, "protective_stop"
            break

    entry_fx = _fx_price(trade, entry_date, entry)
    exit_fx = _fx_price(trade, exit_date, exit_price)
    roll_dates = [as_date(day) for day in trade["swap_roll_dates"]
                  if as_date(day) < exit_date]
    pair_prices = {entry_date: entry}
    pair_prices.update({as_date(day): float(price)
                        for day, price in trade["daily_closes"].items()})
    pair_prices.update({as_date(day): float(price)
                        for day, price in trade.get("roll_pair_prices", {}).items()})
    fx_prices = {as_date(day): float(price)
                 for day, price in trade.get("eurusd_daily_closes", {}).items()}
    fx_prices.update({as_date(day): float(price)
                      for day, price in trade.get("roll_eurusd_prices", {}).items()})
    if entry_fx is not None:
        fx_prices[entry_date] = entry_fx
    costs = round_trip_costs(
        spec, side, entry, exit_price, lots, roll_dates=roll_dates,
        stopped=reason == "protective_stop", swap_multiple=swap_multiple,
        entry_eurusd_price=entry_fx, exit_eurusd_price=exit_fx,
        price_by_roll_date=pair_prices, eurusd_by_roll_date=fx_prices,
    )
    gross = gross_pnl_usd(spec, side, entry, exit_price, lots)
    risk = estimate_stop_risk(spec, side, entry, distance, lots, entry_fx)
    return {
        "trade_id": trade["trade_id"], "currency": trade["currency"],
        "symbol": symbol, "side": side, "lots": lots,
        "actual_side": trade.get("actual_side", side),
        "entry_date": entry_date, "entry_price": entry,
        "month_end_date": month_end,
        "stop": stop, "stop_distance": distance,
        "exit_date": exit_date, "exit_price": exit_price,
        "exit_reason": reason, "gross_usd": gross,
        "costs": costs, "net_usd": gross - costs["total"],
        "stressed_stop_risk_usd": risk,
        "size_infeasible_flag": risk > TWIN_LIMITS["per_position"],
        "notional_usd": spec.notional_usd(entry, lots),
        "margin_usd": spec.notional_usd(entry, lots) * spec.margin_rate,
        "daily_closes": trade["daily_closes"],
        "eurusd_daily_closes": trade.get("eurusd_daily_closes", {}),
        "roll_pair_prices": trade.get("roll_pair_prices", {}),
        "roll_eurusd_prices": trade.get("roll_eurusd_prices", {}),
        "swap_roll_dates": trade["swap_roll_dates"],
        "daily_close_path": close_path,
    }


def _percentile(values: Sequence[float], percentile: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * percentile / 100.0
    low = int(position)
    high = min(low + 1, len(ordered) - 1)
    fraction = position - low
    return ordered[low] * (1.0 - fraction) + ordered[high] * fraction


def _risk_breaches(trade_results: Sequence[Mapping], starting_equity: float) -> set[str]:
    breaches = set()
    days = sorted({day for result in trade_results
                   for day, _ in result["daily_close_path"]})
    days = sorted(set(days) | {result["entry_date"] for result in trade_results}
                  | {result["exit_date"] for result in trade_results})
    day_index = {day: index for index, day in enumerate(days)}
    for result in trade_results:
        if result["stressed_stop_risk_usd"] > TWIN_LIMITS["per_position"]:
            breaches.add("per_position")
    exposure_deltas = {name: [0.0] * (len(days) + 1)
                       for name in ("risk", "notional", "margin")}
    realized_by_day = defaultdict(float)
    floats = defaultdict(float)
    for result in trade_results:
        start = day_index[result["entry_date"]] + 1
        end = day_index[result["exit_date"]]
        if start > end:
            continue
        for name, field_name in (("risk", "stressed_stop_risk_usd"),
                                 ("notional", "notional_usd"),
                                 ("margin", "margin_usd")):
            exposure_deltas[name][start] += float(result[field_name])
            exposure_deltas[name][end] -= float(result[field_name])
        realized_by_day[result["exit_date"]] += result["net_usd"]
        entry = result["entry_price"]
        direction = 1 if result["side"] == "long" else -1
        # Open-position daily floating P&L uses the same side's daily path.
        # Reserve full stressed costs while a position is open.
        for day, close in result["daily_close_path"]:
            if result["entry_date"] <= day < result["exit_date"]:
                spec_units = CONTRACT_UNITS * result["lots"]
                if result["symbol"].startswith("USD"):
                    gross = spec_units * (close - entry) / close
                else:
                    gross = spec_units * (close - entry)
                floats[day] += direction * gross - result["costs"]["total"]
    exposure = {name: 0.0 for name in exposure_deltas}
    previous_equity = starting_equity
    cumulative_realized = 0.0
    risk_caps = {"risk": TWIN_LIMITS["aggregate_open_risk"],
                 "notional": TWIN_LIMITS["gross_notional"],
                 "margin": TWIN_LIMITS["margin"]}
    breach_names = {"risk": "aggregate_open_risk", "notional": "gross_notional",
                    "margin": "margin"}
    for index, day in enumerate(days):
        for name, deltas in exposure_deltas.items():
            exposure[name] += deltas[index]
            if exposure[name] > risk_caps[name]:
                breaches.add(breach_names[name])
        cumulative_realized += realized_by_day[day]
        equity = starting_equity + cumulative_realized + floats[day]
        if previous_equity - equity > TWIN_LIMITS["daily_loss"]:
            breaches.add("daily_loss")
        if equity < TWIN_LIMITS["equity_floor"]:
            breaches.add("equity_floor")
        previous_equity = equity
    return breaches


def generate_direction_twins(trades: Sequence[Mapping],
                             instruments: Mapping[str, InstrumentSpec],
                             n_twins: int = 10_000,
                             seed: int = 20261127,
                             starting_equity: float = 10_000.0) -> dict:
    """Path-consistent twins; only each opened position's side is randomized.

    Input rows must be the positions the actual run opened. Entry dates,
    instruments, 0.01-lot sizes, entry marks, stop distances, daily close paths,
    swap-roll dates, and month-end exit dates are identical in every twin.
    Each side is drawn independently 50/50. Stops are placed on the twin's own
    side and exits occur at the first daily close beyond that stop or at the
    scheduled month-end. Stressed costs use 2x swaps and the frozen price-ratio
    conversion for SEK/NOK. A twin position above $50 remains held and flagged.
    """
    if n_twins < 10_000:
        raise ValueError("At least 10,000 random-direction twins are required")
    if not trades:
        raise ValueError("Cannot generate twins for an empty opened-position list")
    ids = [row["trade_id"] for row in trades]
    if len(set(ids)) != len(ids):
        raise ValueError("trade_id values must be unique")
    rng = random.Random(seed)
    actual_results = [simulate_position_path(row, row["actual_side"], instruments)
                      for row in trades]
    actual_net = sum(row["net_usd"] for row in actual_results)
    nets = []
    cost_totals = []
    flagged_twins = 0
    flagged_positions = 0
    risk_breach_counts = defaultdict(int)
    examples = []
    for trial in range(n_twins):
        sides = ["long" if rng.getrandbits(1) else "short" for _ in trades]
        results = [simulate_position_path(trade, side, instruments)
                   for trade, side in zip(trades, sides)]
        net = sum(result["net_usd"] for result in results)
        flagged = any(result["size_infeasible_flag"] for result in results)
        flagged_twins += int(flagged)
        flagged_positions += sum(result["size_infeasible_flag"] for result in results)
        breaches = _risk_breaches(results, starting_equity)
        for breach in breaches:
            risk_breach_counts[breach] += 1
        nets.append(net)
        cost_totals.append(sum(result["costs"]["total"] for result in results))
        if trial < 10:
            examples.append({result["trade_id"]: {
                "side": result["side"], "exit_date": result["exit_date"].isoformat(),
                "exit_reason": result["exit_reason"],
            } for result in results})
    p_value = (1 + sum(net >= actual_net for net in nets)) / (n_twins + 1)
    return {
        "n_twins": n_twins, "seed": seed,
        "actual_stressed_net": actual_net,
        "one_sided_p": p_value,
        "twin_mean": statistics.fmean(nets),
        "twin_sd": statistics.stdev(nets) if len(nets) > 1 else 0.0,
        "twin_percentiles": {p: _percentile(nets, p) for p in (5, 25, 50, 75, 95)},
        "twin_net_distribution": nets,
        "stress_cost_total_distribution": cost_totals,
        "flagged_twins": flagged_twins,
        "flagged_twins_share": flagged_twins / n_twins,
        "flagged_positions_share": flagged_positions / (n_twins * len(trades)),
        "risk_breach_twin_counts": dict(sorted(risk_breach_counts.items())),
        "trade_count_per_twin": len(trades),
        "entry_dates": [as_date(row["entry_date"]).isoformat() for row in trades],
        "symbols": [row["symbol"] for row in trades],
        "lots": [float(row["lots"]) for row in trades],
        "entry_prices": [float(row["entry_price"]) for row in trades],
        "stop_distances": [float(row["stop_distance"]) for row in trades],
        "actual_exits": [{"trade_id": r["trade_id"],
                           "exit_date": r["exit_date"].isoformat(),
                           "exit_reason": r["exit_reason"]} for r in actual_results],
        "direction_examples": examples,
    }
