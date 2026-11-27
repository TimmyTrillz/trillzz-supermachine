"""Deterministic execution-readiness checks on a resolved broker specification (no market data, no trading).

All money in USD; pairs are USD-quoted (pip = 0.0001; pip value per lot = contract_size * 0.0001 USD).
Internal research limits (unchanged baseline): $12.50 per-trade cost-inclusive stop risk, $25 aggregate planned stop
risk, $50 daily loss, $150 overall loss; P0 $1,000 notional baseline, P1 $5,000 research-only.
Every result records which evidence categories its inputs came from; in mode 'actual' any missing server fact makes the
check BLOCKED_UNKNOWN instead of being filled with an assumption.
"""
from dataclasses import dataclass, field

from .broker_spec import UnknownSpec, resolve

PIP = 0.0001
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


@dataclass(frozen=True)
class Limits:
    per_trade: float = 12.50
    aggregate: float = 25.0
    daily: float = 50.0
    overall: float = 150.0
    p0_notional: float = 1000.0
    p1_notional: float = 5000.0


LIMITS = Limits()


@dataclass
class Spec:
    symbol: str
    values: dict
    categories: dict
    missing: list = field(default_factory=list)

    def __getitem__(self, k):
        return self.values[k]

    @property
    def pip_value_per_lot(self):
        return self["contract_size"] * PIP


NEEDED = ("contract_size", "min_volume", "volume_step", "spread_typical_pips", "spread_rollover_pips", "commission_usd",
          "commission_basis", "swap_long", "swap_short", "swap_unit", "swap_triple_day", "leverage", "stops_level_points",
          "slippage_pips_per_side", "digits")


def build_spec(specset, symbol, mode):
    vals, cats, missing = {}, {}, []
    for f in NEEDED:
        try:
            v, c, _ = resolve(specset, symbol, f, mode)
            vals[f], cats[f] = v, c
        except UnknownSpec:
            missing.append(f)
    return Spec(symbol, vals, cats, missing)


def _need(spec, *fields):
    miss = [f for f in fields if f not in spec.values]
    if miss:
        return {"status": "BLOCKED_UNKNOWN", "missing": miss}
    return None


def commission_round_trip(spec, lots):
    b = spec["commission_basis"]; c = spec["commission_usd"]
    if b in ("per_side_per_lot", "per_side_unknown_lot_basis"):
        return 2 * c * lots                     # unknown lot basis treated as per lot (stricter reading)
    if b in ("round_trip_per_lot", "open_only_per_lot"):
        return c * lots
    raise ValueError(b)


def round_trip_cost(spec, lots, rollover=False):
    """Spread (paid once per round trip vs mid) + slippage both sides + commission, USD."""
    blk = _need(spec, "contract_size", "spread_typical_pips", "spread_rollover_pips", "slippage_pips_per_side", "commission_usd", "commission_basis")
    if blk:
        return blk
    sp = spec["spread_rollover_pips"] if rollover else spec["spread_typical_pips"]
    pv = spec.pip_value_per_lot * lots
    usd = (sp + 2 * spec["slippage_pips_per_side"]) * pv + commission_round_trip(spec, lots)
    return {"status": "OK", "usd": usd, "pips_equivalent": usd / pv}


def min_lot_feasibility(spec, stop_pips, limits=LIMITS):
    """Can the minimum volume carry a stop of `stop_pips` within the per-trade cost-inclusive budget?"""
    blk = _need(spec, "min_volume", "volume_step", "contract_size", "stops_level_points", "digits")
    if blk:
        return blk
    cost = round_trip_cost(spec, spec["min_volume"])
    if cost["status"] != "OK":
        return cost
    min_stop_pips = spec["stops_level_points"] / 10 ** (spec["digits"] - 4)
    risk = stop_pips * spec.pip_value_per_lot * spec["min_volume"] + cost["usd"]
    max_stop = (limits.per_trade - cost["usd"]) / (spec.pip_value_per_lot * spec["min_volume"])
    ok = risk <= limits.per_trade + 1e-9 and stop_pips >= min_stop_pips
    return {"status": "OK" if ok else "INFEASIBLE", "risk_usd_at_min_lot": risk, "max_stop_pips_at_min_lot": max_stop,
            "min_stop_distance_pips": min_stop_pips, "stop_pips": stop_pips}


def swap_cost(spec, lots, side, entry_weekday, nights):
    """Swap charged over `nights` rollovers starting on entry_weekday's rollover (weekday names). Triple on the triple day;
    no rollover charged on Saturday/Sunday nights (weekend carried by the triple day). Returns USD (negative = cost)."""
    blk = _need(spec, "swap_long", "swap_short", "swap_unit", "swap_triple_day", "contract_size")
    if blk:
        return blk
    if spec["swap_unit"] != "pips":
        if spec["swap_unit"] == "points":
            per = (spec["swap_long"] if side == "long" else spec["swap_short"]) / 10 ** (spec["digits"] - 4)
        else:
            return {"status": "UNSUPPORTED_UNIT", "unit": spec["swap_unit"]}
    else:
        per = spec["swap_long"] if side == "long" else spec["swap_short"]
    d = WEEKDAYS.index(entry_weekday); charges = 0
    for k in range(nights):
        day = WEEKDAYS[(d + k) % 7]
        if day in ("Saturday", "Sunday"):
            continue
        charges += 3 if day == spec["swap_triple_day"] else 1
    return {"status": "OK", "usd": per * charges * spec.pip_value_per_lot * lots, "charges": charges}


def gap_through_stop(spec, lots, stop_pips, gap_pips_beyond_stop, limits=LIMITS):
    """Adverse gap opens beyond the stop: fill at stop + gap. Reports which internal limits the single loss breaches."""
    cost = round_trip_cost(spec, lots)
    if cost["status"] != "OK":
        return cost
    loss = (stop_pips + gap_pips_beyond_stop) * spec.pip_value_per_lot * lots + cost["usd"]
    planned = stop_pips * spec.pip_value_per_lot * lots + cost["usd"]
    return {"status": "OK", "planned_loss_usd": planned, "realised_loss_usd": loss,
            "breaches": [n for n, lim in (("per_trade_12.50", limits.per_trade), ("daily_50", limits.daily), ("overall_150", limits.overall)) if loss > lim + 1e-9]}


def floating_path(spec, lots, pip_path, start_equity_drawdown=0.0, limits=LIMITS):
    """Mark an open position along a path of cumulative pip moves (adverse negative). Returns the first breach index and
    worst floating loss including round-trip cost (charged up front, conservative)."""
    cost = round_trip_cost(spec, lots)
    if cost["status"] != "OK":
        return cost
    worst = 0.0; first = {}
    for i, p in enumerate(pip_path):
        pnl = p * spec.pip_value_per_lot * lots - cost["usd"]
        worst = min(worst, pnl)
        for n, lim in (("daily_50", limits.daily), ("overall_150", limits.overall - start_equity_drawdown)):
            if n not in first and -pnl > lim + 1e-9:
                first[n] = i
    return {"status": "OK", "worst_floating_usd": worst, "first_breach_index": first}


def margin_and_notional(spec, lots, price, limits=LIMITS):
    blk = _need(spec, "contract_size", "leverage")
    if blk:
        return blk
    notional = spec["contract_size"] * lots * price
    return {"status": "OK", "notional_usd": notional, "margin_usd": notional / spec["leverage"],
            "fits_P0": notional <= limits.p0_notional + 1e-9, "fits_P1": notional <= limits.p1_notional + 1e-9}


def aggregate_risk(planned_losses, limits=LIMITS):
    tot = sum(planned_losses)
    return {"status": "OK" if tot <= limits.aggregate + 1e-9 else "EXCEEDS_25", "aggregate_planned_usd": tot}
