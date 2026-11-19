"""Independent account-level, USD-only paper reservation checks."""
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta
import re
from zoneinfo import ZoneInfo

from execution_offline import D, Size, require_numbers
from risk_offline import ELIGIBLE_SIZES_USD, EQUITY_FLOOR_FRACTION, canonical_id


@dataclass(frozen=True)
class Snapshot:
    timestamp: datetime
    day_open_equity: D
    equity: D
    realized_losses: D  # Sum of losses, with no credits for wins.
    provider_remaining: D
    free_margin: D
    rollover_confirmed: bool  # Reconciled opening equity and current provider day.
    day_open_timestamp: datetime
    account_size: D | None = None
    floating_losses: D | None = None  # Gross open losses, with no credits for winners.


@dataclass(frozen=True)
class Reservation:
    proposal_id: str
    size: Size


def validate_snapshot(snapshot, *, now, server_zone, permissions_confirmed, reset_local_time, reset_evidence_sha256):
    if (not isinstance(reset_local_time, time) or reset_local_time.tzinfo is not None
            or not isinstance(reset_evidence_sha256, str)
            or not re.fullmatch(r'[0-9a-f]{64}', reset_evidence_sha256)):
        raise ValueError("verified local reset time required")
    if not isinstance(snapshot, Snapshot):
        raise ValueError("account snapshot missing or invalid")
    require_numbers(snapshot.day_open_equity, snapshot.equity, snapshot.account_size, positive=True)
    if snapshot.account_size not in ELIGIBLE_SIZES_USD:
        raise ValueError("ineligible account size")
    require_numbers(snapshot.floating_losses)
    require_numbers(snapshot.realized_losses, snapshot.provider_remaining, snapshot.free_margin)
    zone = ZoneInfo(server_zone)
    if any(not isinstance(mark, datetime) or mark.utcoffset() is None for mark in
           (now, snapshot.timestamp, snapshot.day_open_timestamp)):
        raise ValueError("timezone-aware snapshot required")
    observed = snapshot.timestamp.astimezone(UTC)
    age = now.astimezone(UTC) - observed
    server_now = now.astimezone(zone)
    server_open = snapshot.day_open_timestamp.astimezone(zone)
    reset_date = server_now.date() - timedelta(days=server_now.time() < reset_local_time)
    reset = datetime.combine(reset_date, reset_local_time, zone)
    if reset.utcoffset() != reset.replace(fold=1 - reset.fold).utcoffset():
        raise ValueError("ambiguous or nonexistent provider reset")
    if (snapshot.rollover_confirmed is not True or permissions_confirmed is not True
            or server_open.astimezone(UTC) != reset.astimezone(UTC)
            or snapshot.day_open_timestamp.astimezone(UTC) > observed
            or not timedelta(0) <= age <= timedelta(seconds=2)):
        raise ValueError("unverified permission, snapshot or rollover")


def reserve(snapshot, ledger, proposal, *, now, server_zone, permissions_confirmed, reset_local_time, reset_evidence_sha256):
    """Evaluate an offline budget. Use ReservationStore to persist atomically."""
    validate_snapshot(snapshot, now=now, server_zone=server_zone,
                      permissions_confirmed=permissions_confirmed, reset_local_time=reset_local_time,
                      reset_evidence_sha256=reset_evidence_sha256)
    reservations = (*ledger, proposal)
    for item in reservations:
        require_numbers(item.size.lots, item.size.stop_risk, item.size.notional,
                        item.size.margin, positive=True)
    ids = [canonical_id(item.proposal_id) for item in reservations]
    if not all(ids) or len(set(ids)) != len(ids):
        raise ValueError("missing or duplicate reservation ID")
    total_risk = sum(item.size.stop_risk for item in reservations)
    total_notional = sum(item.size.notional for item in reservations)
    total_margin = sum(item.size.margin for item in reservations)
    day_loss = max(snapshot.realized_losses + snapshot.floating_losses,
                   snapshot.day_open_equity - snapshot.equity)
    if (proposal.size.stop_risk > min(D('12.50'), snapshot.equity * D('0.0025'))
            or total_notional > D('1000') or day_loss + total_risk > D('50')
            or total_risk > snapshot.provider_remaining
            or snapshot.equity - total_risk < snapshot.account_size * EQUITY_FLOOR_FRACTION
            or total_risk > snapshot.equity * D('0.03')
            or total_margin > snapshot.free_margin):
        raise ValueError("account risk budget exceeded")
    return reservations
