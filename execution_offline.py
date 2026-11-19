"""Deterministic FX quote-side simulation. All prices and money use Decimal."""
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from hashlib import sha256
import json
import re

D = Decimal


def require_numbers(*values, positive=False):
    if any(not isinstance(value, D) or not value.is_finite()
           or value < 0 or (positive and value == 0) for value in values):
        raise ValueError("missing or invalid decimal input")


@dataclass(frozen=True)
class Quote:
    time: datetime
    bid: D
    ask: D
    bid_time: datetime | None = None
    ask_time: datetime | None = None

    def __post_init__(self):
        require_numbers(self.bid, self.ask, positive=True)
        if not isinstance(self.time, datetime) or self.time.utcoffset() is None or self.bid > self.ask:
            raise ValueError("explicit time offset and noncrossed quote required")
        for stamp in (self.bid_time, self.ask_time):
            if stamp is not None and (not isinstance(stamp, datetime)
                    or stamp.utcoffset() is None or stamp.astimezone(UTC) > self.time.astimezone(UTC)):
                raise ValueError("quote side timestamp is invalid or in the future")


@dataclass(frozen=True)
class Contract:
    # FX contract inputs, explicitly sourced for the relevant symbol and time.
    units_per_lot: D
    tick_size: D
    min_lot: D
    lot_step: D
    max_lot: D
    quote_loss_to_account: D
    quote_gain_to_account: D
    base_to_account: D
    margin_per_lot_account: D
    evidence_id: str
    evidence: bytes = field(repr=False, default=b'')

    @classmethod
    def from_evidence(cls, evidence, expected_sha256):
        """Use a normalized contract record archived and hashed by the caller."""
        if not isinstance(evidence, bytes) or sha256(evidence).hexdigest() != expected_sha256:
            raise ValueError("contract evidence checksum mismatch")
        values = contract_values(evidence)
        return cls(**values, evidence_id=expected_sha256, evidence=evidence)

    def __post_init__(self):
        require_numbers(self.units_per_lot, self.tick_size, self.min_lot,
                        self.lot_step, self.max_lot, self.quote_loss_to_account,
                        self.quote_gain_to_account, self.base_to_account,
                        self.margin_per_lot_account, positive=True)
        if (self.min_lot > self.max_lot or
                self.quote_gain_to_account > self.quote_loss_to_account or
                not isinstance(self.evidence_id, str) or not re.fullmatch(r'[0-9a-f]{64}', self.evidence_id)):
            raise ValueError("invalid broker specification")
        if (not isinstance(self.evidence, bytes)
                or sha256(self.evidence).hexdigest() != self.evidence_id
                or any(getattr(self, name) != value for name, value in contract_values(self.evidence).items())):
            raise ValueError("contract values do not match archived evidence")


CONTRACT_FIELDS = (
    'units_per_lot', 'tick_size', 'min_lot', 'lot_step', 'max_lot',
    'quote_loss_to_account', 'quote_gain_to_account', 'base_to_account', 'margin_per_lot_account',
)


def contract_values(evidence):
    try:
        record = json.loads(evidence)
        if not isinstance(record, dict) or set(record) != set(CONTRACT_FIELDS):
            raise ValueError("unexpected contract evidence fields")
        if any(not isinstance(value, str) for value in record.values()):
            raise ValueError("contract values must be decimal strings")
        return {name: D(record[name]) for name in CONTRACT_FIELDS}
    except (ArithmeticError, UnicodeError) as exc:
        raise ValueError("invalid contract evidence encoding") from exc


@dataclass(frozen=True)
class Costs:
    slip_ticks: int
    commission_per_side_per_lot: D
    financing_per_lot: D

    def __post_init__(self):
        require_numbers(self.commission_per_side_per_lot, self.financing_per_lot)
        if type(self.slip_ticks) is not int or self.slip_ticks < 0:
            raise ValueError("slippage requires nonnegative whole ticks")


def require_executable_quote(quote):
    if not isinstance(quote, Quote):
        raise ValueError("validated quote required")
    require_numbers(quote.bid, quote.ask, positive=True)
    if quote.bid >= quote.ask:
        raise ValueError("executable quote requires a positive spread")


@dataclass(frozen=True)
class FillContext:
    time: datetime
    market_open: bool | None  # Confirmed session at quote and execution times.


def require_fill_context(quote, context):
    require_executable_quote(quote)
    if not isinstance(context, FillContext) or context.market_open is not True:
        raise ValueError("market closed or session status unknown")
    if not isinstance(context.time, datetime) or context.time.utcoffset() is None:
        raise ValueError("explicit fill clock required")
    execution_time = context.time.astimezone(UTC)
    quote_times = (quote.time, quote.bid_time or quote.time, quote.ask_time or quote.time)
    if any(not timedelta(0) <= execution_time - stamp.astimezone(UTC) <= timedelta(seconds=2)
           for stamp in quote_times):
        raise ValueError("fill quote stale or in the future")


def market_price(quote, action, contract, costs, *, context):
    require_fill_context(quote, context)
    return _market_price(quote, action, contract, costs)


def _market_price(quote, action, contract, costs):
    if action not in ('buy', 'sell'):
        raise ValueError("unknown order side")
    if quote.bid % contract.tick_size or quote.ask % contract.tick_size:
        raise ValueError("quote price is off the contract tick grid")
    slip = costs.slip_ticks * contract.tick_size
    fill = quote.ask + slip if action == 'buy' else quote.bid - slip
    require_numbers(fill, positive=True)
    return fill


def stop_price(quote, entry_side, stop, contract, costs, *, context):
    require_fill_context(quote, context)
    require_numbers(stop, positive=True)
    if stop % contract.tick_size:
        raise ValueError("off-grid stop")
    if entry_side == 'buy':
        return _market_price(quote, 'sell', contract, costs) if quote.bid <= stop else None
    if entry_side == 'sell':
        return _market_price(quote, 'buy', contract, costs) if quote.ask >= stop else None
    raise ValueError("unknown order side")


def entry_fill(quotes, side, signal_time, latency, max_wait, contract, costs, *, context_for):
    """First executable event strictly after signal, within the configured window."""
    if (side not in ('buy', 'sell') or not isinstance(signal_time, datetime)
            or signal_time.utcoffset() is None or latency < timedelta(0)
            or max_wait < latency):
        raise ValueError("invalid execution window")
    signal_utc = signal_time.astimezone(UTC)
    previous = None
    for quote in quotes:
        if not isinstance(quote, Quote):
            raise ValueError("validated quote required")
        event_time = quote.time.astimezone(UTC)
        if previous is not None and event_time < previous:
            raise ValueError("out-of-order quote")
        previous = event_time
        delay = event_time - signal_utc
        if delay > max_wait:
            break
        if delay > timedelta(0) and delay >= latency and quote.bid != quote.ask:
            context = context_for(quote)
            if isinstance(context, FillContext) and context.market_open is False:
                continue
            price = market_price(quote, side, contract, costs, context=context)
            if context.time.astimezone(UTC) - signal_utc <= max_wait:
                return quote, price
    return None


def trade_pnl(side, entry, exit_price, lots, contract, costs):
    if side not in ('buy', 'sell'):
        raise ValueError("unknown order side")
    require_numbers(entry, exit_price, lots, positive=True)
    if not contract.min_lot <= lots <= contract.max_lot or (lots - contract.min_lot) % contract.lot_step:
        raise ValueError("off-grid volume")
    delta = exit_price - entry if side == 'buy' else entry - exit_price
    conversion = contract.quote_gain_to_account if delta >= 0 else contract.quote_loss_to_account
    fees = 2 * costs.commission_per_side_per_lot + costs.financing_per_lot
    return lots * (delta * contract.units_per_lot * conversion - fees)


@dataclass(frozen=True)
class Size:
    lots: D
    stop_risk: D
    notional: D
    margin: D


def size_for_stop(side, entry, stop, gap_ticks, contract, costs, *,
                  risk_budget, notional_budget, free_margin):
    require_numbers(entry, stop, positive=True)
    require_numbers(risk_budget, notional_budget, free_margin)
    if (side not in ('buy', 'sell') or type(gap_ticks) is not int or gap_ticks < 0
            or entry % contract.tick_size or stop % contract.tick_size
            or (entry <= stop if side == 'buy' else entry >= stop)):
        raise ValueError("invalid protective stop")
    move = abs(entry - stop) + (gap_ticks + costs.slip_ticks) * contract.tick_size
    if side == 'buy' and entry <= move:
        raise ValueError("invalid stressed exit price")
    risk_per_lot = (move * contract.units_per_lot * contract.quote_loss_to_account
                    + 2 * costs.commission_per_side_per_lot + costs.financing_per_lot)
    notional_per_lot = contract.units_per_lot * contract.base_to_account
    cap = min(risk_budget / risk_per_lot, notional_budget / notional_per_lot,
              free_margin / contract.margin_per_lot_account, contract.max_lot)
    if cap < contract.min_lot:
        return None
    steps = (cap - contract.min_lot) // contract.lot_step
    lots = contract.min_lot + steps * contract.lot_step
    size = Size(lots, lots * risk_per_lot, lots * notional_per_lot,
                lots * contract.margin_per_lot_account)
    if (size.stop_risk > risk_budget or size.notional > notional_budget
            or size.margin > free_margin):
        return None
    return size
