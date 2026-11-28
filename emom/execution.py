"""Frozen EMOM execution and risk helpers; exercised only with synthetic data."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
import csv
import math
import statistics

from emom.signals import aggregate_scores


RISK_LIMITS = {
    "per_position": 50.0,
    "basket": 300.0,
    "daily_loss": 200.0,
    "equity_floor": 9_400.0,
    "gross_notional": 20_000.0,
    "margin": 2_500.0,
}
LOT = 0.01
CONTRACT_UNITS = 100_000
COMMISSION_RT_PER_001 = 0.14
BASE_SLIPPAGE_PIPS_PER_SIDE = 0.3
STOP_SLIPPAGE_PIPS = 1.0
MAX_MONTHLY_SWAP_UNITS = 41  # 31 nights plus five Wednesday triple-roll uplifts.


@dataclass(frozen=True)
class InstrumentSpec:
    symbol: str
    currency: str
    usd_is_base: bool
    pip_size: float
    spread_pips: float
    swap_long_pips: float
    swap_short_pips: float
    swap_source: str
    price_scaled_costs: bool = False
    fallback_swap: bool = False
    margin_rate: float = 0.01  # 1:100 modeled margin, per captured demo specification.

    def pip_value_usd(self, price: float, lots: float = LOT) -> float:
        """USD value of one pip for the requested lots at this price."""
        units = CONTRACT_UNITS * lots
        quote_to_usd = 1.0 / price if self.usd_is_base else 1.0
        return units * self.pip_size * quote_to_usd

    def notional_usd(self, price: float, lots: float = LOT) -> float:
        units = CONTRACT_UNITS * lots
        return units if self.usd_is_base else units * price


@dataclass(frozen=True)
class Position:
    currency: str
    symbol: str
    pair_side: str
    score: float
    lots: float
    entry: float
    stop: float
    stop_distance: float
    stop_risk_usd: float
    notional_usd: float
    margin_usd: float


@dataclass
class ExecutionState:
    positions: dict[str, Position] = field(default_factory=dict)
    stopped_currencies: set[str] = field(default_factory=set)
    stop_events: list[dict] = field(default_factory=list)

    def begin_month_end_rebalance(self) -> None:
        """Reset stop re-entry blocks only at the next scheduled rebalance."""
        self.positions.clear()
        self.stopped_currencies.clear()


def load_swap_rates(path: str) -> dict[str, dict[str, float]]:
    """Read MT5 SYMBOL_SWAP_MODE_POINTS as pips/night (10 points = 1 pip).

    Missing pairs are deliberately absent; ``make_instruments`` applies the
    frozen -1.0 pip/night/side fallback and records it as the source.
    """
    fields: dict[str, dict[str, str]] = {}
    with open(path, newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            if row.get("field") in {"swap_long", "swap_short", "swap_unit"}:
                fields.setdefault(row["symbol"], {})[row["field"]] = row["value"]
    result = {}
    for symbol, values in fields.items():
        if "swap_long" not in values or "swap_short" not in values:
            continue
        scale = 10.0 if values.get("swap_unit", "points").lower() == "points" else 1.0
        result[symbol] = {
            "long": float(values["swap_long"]) / scale,
            "short": float(values["swap_short"]) / scale,
        }
    return result


def make_instruments(swap_rates: Mapping[str, Mapping[str, float]] | None = None,
                     eurusd_spread_pips: float = 1.0) -> dict[str, InstrumentSpec]:
    """Build USD-cross specifications using the cost-skill spread schedule."""
    swaps = swap_rates or {}
    # symbol, currency, USD is pair base, pip size, spread
    rows = (
        ("EURUSD", "EUR", False, 0.0001, eurusd_spread_pips),
        ("USDJPY", "JPY", True, 0.01, 1.0),
        ("GBPUSD", "GBP", False, 0.0001, 1.4),
        ("USDCHF", "CHF", True, 0.0001, 1.6),
        ("USDCAD", "CAD", True, 0.0001, 1.6),
        ("USDSEK", "SEK", True, 0.0001, 3.0 * eurusd_spread_pips),
        ("AUDUSD", "AUD", False, 0.0001, 1.2),
        ("NZDUSD", "NZD", False, 0.0001, 1.6),
        ("USDNOK", "NOK", True, 0.0001, 3.0 * eurusd_spread_pips),
    )
    instruments = {}
    for symbol, currency, usd_base, pip_size, spread in rows:
        rates = swaps.get(symbol)
        source = "mt5_spec_20261126" if rates else "fallback -1.0 pip/night/side"
        instruments[symbol] = InstrumentSpec(
            symbol=symbol, currency=currency, usd_is_base=usd_base,
            pip_size=pip_size, spread_pips=spread,
            swap_long_pips=float(rates["long"]) if rates else -1.0,
            swap_short_pips=float(rates["short"]) if rates else -1.0,
            swap_source=source,
            price_scaled_costs=symbol in {"USDSEK", "USDNOK"},
            fallback_swap=rates is None,
        )
    return instruments


PAIR_BY_CURRENCY = {
    "EUR": "EURUSD", "JPY": "USDJPY", "GBP": "GBPUSD",
    "CHF": "USDCHF", "CAD": "USDCAD", "SEK": "USDSEK",
    "AUD": "AUDUSD", "NZD": "NZDUSD", "NOK": "USDNOK",
}


def _pair_side(currency_score_direction: int, spec: InstrumentSpec) -> str:
    # Direction +1 means long the named currency vs USD.
    pair_long = -currency_score_direction if spec.usd_is_base else currency_score_direction
    return "long" if pair_long > 0 else "short"


def _price_scale(spec: InstrumentSpec, price: float,
                 eurusd_price: float | None) -> float:
    if not spec.price_scaled_costs:
        return 1.0
    if eurusd_price is None or eurusd_price <= 0:
        raise ValueError(f"{spec.symbol} pip costs require the same-date EURUSD price")
    return price / eurusd_price


def pip_cost_parameters(spec: InstrumentSpec, price: float,
                        eurusd_price: float | None = None) -> dict[str, float]:
    """Return spread/slippage/swap parameters in pair pips at the given prices."""
    scale = _price_scale(spec, price, eurusd_price)
    swap_scale = scale if spec.fallback_swap else 1.0
    return {
        "spread_pips": spec.spread_pips * scale,
        "base_slippage_pips": BASE_SLIPPAGE_PIPS_PER_SIDE * scale,
        "stop_slippage_pips": STOP_SLIPPAGE_PIPS * scale,
        "swap_long_pips": spec.swap_long_pips * swap_scale,
        "swap_short_pips": spec.swap_short_pips * swap_scale,
    }


def _stop_cost_reserve(spec: InstrumentSpec, pair_side: str,
                       price: float, lots: float = LOT,
                       eurusd_price: float | None = None) -> float:
    pip_value = spec.pip_value_usd(price, lots)
    commission_pips = (COMMISSION_RT_PER_001 * lots / LOT) / pip_value
    params = pip_cost_parameters(spec, price, eurusd_price)
    swap_pips = (params["swap_long_pips"] if pair_side == "long"
                 else params["swap_short_pips"])
    # Reserve only adverse swap, stressed 2x, across a full calendar month.
    swap_reserve = max(-swap_pips, 0.0) * 2.0 * MAX_MONTHLY_SWAP_UNITS
    return (params["spread_pips"] + params["base_slippage_pips"]
            + params["stop_slippage_pips"]
            + commission_pips + swap_reserve) * pip_value


def estimate_stop_risk(spec: InstrumentSpec, pair_side: str, entry: float,
                       stop_distance: float, lots: float = LOT,
                       eurusd_price: float | None = None) -> float:
    """Stressed stop risk without applying the actual-run $50 skip rule."""
    stop_cash = (stop_distance / spec.pip_size
                 * spec.pip_value_usd(entry, lots))
    return stop_cash + _stop_cost_reserve(spec, pair_side, entry, lots,
                                          eurusd_price)


def make_position(currency: str, score: float, entry: float,
                  trailing_monthly_log_returns: Sequence[float],
                  instruments: Mapping[str, InstrumentSpec],
                  lots: float = LOT,
                  eurusd_price: float | None = None
                  ) -> tuple[Position | None, str | None]:
    """Create a 1.5-sigma 12-month close stop and stressed stop-risk estimate."""
    if currency not in PAIR_BY_CURRENCY or score == 0:
        return None, "unsupported_or_zero_score"
    if lots < LOT or round((lots / LOT) - round(lots / LOT), 8) != 0:
        return None, "size_infeasible"
    returns = list(trailing_monthly_log_returns[-12:])
    if len(returns) < 12 or not all(math.isfinite(float(x)) for x in returns):
        return None, "size_infeasible"
    symbol = PAIR_BY_CURRENCY[currency]
    spec = instruments[symbol]
    side = _pair_side(1 if score > 0 else -1, spec)
    monthly_std = statistics.stdev(float(x) for x in returns)
    distance = 1.5 * monthly_std * entry
    if distance <= 0 or entry <= 0:
        return None, "size_infeasible"
    stop = entry - distance if side == "long" else entry + distance
    pip_value = spec.pip_value_usd(entry, lots)
    stop_cash = distance / spec.pip_size * pip_value
    risk = stop_cash + _stop_cost_reserve(spec, side, entry, lots, eurusd_price)
    if risk > RISK_LIMITS["per_position"]:
        return None, "size_infeasible"
    notional = spec.notional_usd(entry, lots)
    return Position(currency, symbol, side, score, lots, entry, stop, distance,
                    risk, notional, notional * spec.margin_rate), None


def _ranked_candidates(scores: Mapping[str, float], count: int,
                       blocked: set[str] | None = None) -> list[tuple[str, int]]:
    blocked = {item.upper() for item in (blocked or set())}
    ranked = sorted(((c, float(s)) for c, s in scores.items()
                     if c.upper() not in {"US", "USD"} and c.upper() not in blocked
                     and s != 0), key=lambda item: (item[1], item[0]))
    side_count = min(count, len(ranked) // 2)
    longs = [(c, 1) for c, _ in ranked[-side_count:][::-1]] if side_count else []
    shorts = [(c, -1) for c, _ in ranked[:side_count]]
    # Each side remains ordered strongest score first.
    return longs + shorts


def select_basket(scores: Mapping[str, float],
                  risk_by_currency: Mapping[str, float],
                  blocked: set[str] | None = None) -> tuple[list[tuple[str, int]], list[dict]]:
    """Top-3/bottom-3, then frozen 2/2 and weakest-|score| risk fallback."""
    candidates = _ranked_candidates(scores, 3, blocked)
    skips: list[dict] = []

    def total(items):
        return sum(float(risk_by_currency.get(currency, math.inf)) for currency, _ in items)

    if total(candidates) > RISK_LIMITS["basket"]:
        candidates = _ranked_candidates(scores, 2, blocked)
        while candidates and total(candidates) > RISK_LIMITS["basket"]:
            weakest = min(candidates, key=lambda item: (abs(float(scores[item[0]])), item[0]))
            candidates.remove(weakest)
            skips.append({"currency": weakest[0], "reason": "basket_risk_fallback"})
    feasible = []
    for currency, direction in candidates:
        risk = float(risk_by_currency.get(currency, math.inf))
        if risk > RISK_LIMITS["per_position"]:
            skips.append({"currency": currency, "reason": "size_infeasible"})
        else:
            feasible.append((currency, direction))
    return feasible, skips


def fill_cost(spec: InstrumentSpec, pair_side: str, price: float,
              lots: float, fill: str,
              eurusd_price: float | None = None) -> dict[str, float]:
    """Cost for one execution fill; commission and half-spread charged each fill."""
    if fill not in {"entry", "exit", "stop_exit"}:
        raise ValueError("fill must be entry, exit, or stop_exit")
    pip_value = spec.pip_value_usd(price, lots)
    params = pip_cost_parameters(spec, price, eurusd_price)
    slippage = (params["stop_slippage_pips"] if fill == "stop_exit"
                else params["base_slippage_pips"])
    return {
        "commission": COMMISSION_RT_PER_001 * lots / LOT / 2.0,
        "spread": params["spread_pips"] * pip_value / 2.0,
        "slippage": slippage * pip_value,
        "swap": 0.0,
    }


def swap_cost(spec: InstrumentSpec, pair_side: str, roll_dates: Sequence[date],
              price: float, lots: float, multiple: float = 2.0,
              eurusd_price: float | None = None,
              price_by_roll_date: Mapping[date, float] | None = None,
              eurusd_by_roll_date: Mapping[date, float] | None = None) -> float:
    """Signed cost (positive is paid); Wednesday roll is charged three times."""
    total = 0.0
    for day in roll_dates:
        day_price = (price_by_roll_date or {}).get(day, price)
        day_eurusd = (eurusd_by_roll_date or {}).get(day, eurusd_price)
        params = pip_cost_parameters(spec, day_price, day_eurusd)
        rate = (params["swap_long_pips"] if pair_side == "long"
                else params["swap_short_pips"])
        units = 3 if day.weekday() == 2 else 1
        total -= rate * units * multiple * spec.pip_value_usd(day_price, lots)
    return total


def round_trip_costs(spec: InstrumentSpec, pair_side: str,
                     entry: float, exit_price: float, lots: float,
                     roll_dates: Sequence[date] = (), stopped: bool = False,
                     swap_multiple: float = 2.0,
                     eurusd_price: float | None = None,
                     entry_eurusd_price: float | None = None,
                     exit_eurusd_price: float | None = None,
                     price_by_roll_date: Mapping[date, float] | None = None,
                     eurusd_by_roll_date: Mapping[date, float] | None = None
                     ) -> dict[str, float]:
    entry_fx = entry_eurusd_price if entry_eurusd_price is not None else eurusd_price
    exit_fx = exit_eurusd_price if exit_eurusd_price is not None else eurusd_price
    entry_cost = fill_cost(spec, pair_side, entry, lots, "entry", entry_fx)
    exit_cost = fill_cost(spec, pair_side, exit_price, lots,
                          "stop_exit" if stopped else "exit", exit_fx)
    result = {key: entry_cost[key] + exit_cost[key] for key in entry_cost}
    result["swap"] = swap_cost(spec, pair_side, roll_dates, exit_price, lots,
                               swap_multiple, exit_fx, price_by_roll_date,
                               eurusd_by_roll_date)
    result["total"] = sum(result.values())
    return result


def check_risk_limits(equity: float, day_start_equity: float,
                      positions: Sequence[Position]) -> dict[str, bool]:
    open_risk = sum(position.stop_risk_usd for position in positions)
    notional = sum(position.notional_usd for position in positions)
    margin = sum(position.margin_usd for position in positions)
    daily_loss = max(day_start_equity - equity, 0.0)
    return {
        "per_position": all(p.stop_risk_usd <= RISK_LIMITS["per_position"]
                            for p in positions),
        "aggregate_open_risk": open_risk <= RISK_LIMITS["basket"],
        "daily_loss": daily_loss <= RISK_LIMITS["daily_loss"],
        "equity_floor": equity >= RISK_LIMITS["equity_floor"],
        "gross_notional": notional <= RISK_LIMITS["gross_notional"],
        "margin": margin <= RISK_LIMITS["margin"],
    }


def admit_positions(candidates: Sequence[Position], equity: float,
                    day_start_equity: float,
                    existing: Sequence[Position] = ()) -> tuple[list[Position], list[dict]]:
    """Admit positions in supplied score order without exceeding any risk cap."""
    admitted = list(existing)
    skips = []
    for position in candidates:
        proposed = admitted + [position]
        checks = check_risk_limits(equity, day_start_equity, proposed)
        failed = [name for name, passes in checks.items() if not passes]
        if failed:
            skips.append({"currency": position.currency,
                          "reason": "risk_limit:" + ",".join(failed)})
        else:
            admitted.append(position)
    return admitted, skips


def aggregate_as_of(sub_strategy_weights: Mapping[str, Mapping[str, float]],
                    daily_substrategy_returns: Mapping[str, Sequence[float]],
                    as_of_index: int, burn_in_days: int = 756,
                    decay: float = 0.94) -> tuple[dict[str, float], dict[str, float]]:
    """Aggregate using returns no later than the inclusive as-of observation."""
    if as_of_index < 0:
        raise ValueError("as_of_index must be nonnegative")
    sliced = {name: values[:as_of_index + 1]
              for name, values in daily_substrategy_returns.items()}
    if any(len(values) <= as_of_index for values in daily_substrategy_returns.values()):
        raise ValueError("as_of_index is outside a daily return series")
    return aggregate_scores(sub_strategy_weights, sliced, burn_in_days, decay)


def check_daily_stops(state: ExecutionState, closes: Mapping[str, float],
                      day: date, instruments: Mapping[str, InstrumentSpec]) -> list[dict]:
    """Close positions breached at a daily close; block that currency to rebalance."""
    events = []
    for currency, position in list(state.positions.items()):
        close = closes.get(position.symbol)
        if close is None:
            continue
        triggered = (close <= position.stop if position.pair_side == "long"
                     else close >= position.stop)
        if not triggered:
            continue
        spec = instruments[position.symbol]
        # Slippage is represented once in round_trip_costs(stop=True); retain
        # the observed close here as the execution reference price.
        exit_price = close
        event = {"date": day.isoformat(), "currency": currency,
                 "symbol": position.symbol, "close": close,
                 "exit_price": exit_price, "reason": "protective_stop"}
        events.append(event)
        state.positions.pop(currency)
        state.stopped_currencies.add(currency)
    state.stop_events.extend(events)
    return events
