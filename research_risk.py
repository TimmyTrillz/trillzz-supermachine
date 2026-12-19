"""Independent account-level, USD-only paper reservation checks."""
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from execution_offline import D, Size, require_numbers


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


@dataclass(frozen=True)
class Reservation:
    proposal_id: str
    size: Size


def reserve(snapshot, ledger, proposal, *, now, server_zone, permissions_confirmed,
            notional_limit=D('1000')):
    """Return a new ledger or raise. Caller owns atomic persistence and reconciliation."""
    require_numbers(snapshot.day_open_equity, snapshot.equity, positive=True)
    require_numbers(notional_limit, positive=True)
    require_numbers(snapshot.realized_losses, snapshot.provider_remaining, snapshot.free_margin)
    zone = ZoneInfo(server_zone)
    if any(mark.utcoffset() is None for mark in
           (now, snapshot.timestamp, snapshot.day_open_timestamp)):
        raise ValueError("timezone-aware snapshot required")
    observed = snapshot.timestamp.astimezone(UTC)
    age = now.astimezone(UTC) - observed
    server_now = now.astimezone(zone)
    server_open = snapshot.day_open_timestamp.astimezone(zone)
    if (snapshot.rollover_confirmed is not True or permissions_confirmed is not True
            or server_open.date() != server_now.date()
            or any((server_open.hour, server_open.minute, server_open.second, server_open.microsecond))
            or snapshot.day_open_timestamp.astimezone(UTC) > observed
            or not timedelta(0) <= age <= timedelta(seconds=2)):
        raise ValueError("unverified permission, snapshot or rollover")
    for item in (*ledger, proposal):
        require_numbers(item.size.lots, item.size.stop_risk, item.size.notional,
                        item.size.margin, positive=True)
    ids = [item.proposal_id for item in (*ledger, proposal)]
    if any(not identifier.strip() for identifier in ids) or len(set(ids)) != len(ids):
        raise ValueError("missing or duplicate reservation ID")
    total_risk = sum(item.size.stop_risk for item in (*ledger, proposal))
    total_notional = sum(item.size.notional for item in (*ledger, proposal))
    total_margin = sum(item.size.margin for item in (*ledger, proposal))
    day_loss = max(snapshot.realized_losses, snapshot.day_open_equity - snapshot.equity)
    if (proposal.size.stop_risk > min(D('12.50'), snapshot.equity * D('0.0025'))
            or total_notional > notional_limit or day_loss + total_risk > D('50')
            or total_risk > snapshot.provider_remaining
            or snapshot.equity - total_risk < D('4850')
            or total_risk > snapshot.equity * D('0.03')
            or total_margin > snapshot.free_margin):
        raise ValueError("account risk budget exceeded")
    return (*ledger, proposal)
