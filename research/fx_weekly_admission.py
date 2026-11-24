"""Prospectively check whether a PLANNED FX exit intersects a weekly closure.

Research only. Do not rewrite prior rejected ledger, fill any missing bar, or
pretend broker-specific 2017 quote sessions are historically verified.

For the new V2 *development* variant, conservatively disallow exposure over
Friday 16:00 New York through Sunday 17:00 New York. This is a deliberately
EARLY Friday cutoff, not a statement of exact broker tradability.

Entry/exit must already have independently authenticated UTC source clocks.
Historical periods with other absent quotes/holidays STILL fail closed.
"""
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo

UTC = timezone.utc
NY = ZoneInfo("America/New_York")
MAX_HOLD = timedelta(hours=24)
FRIDAY_CUTOFF_HOUR_NY = 16
SUNDAY_OPEN_HOUR_NY = 17


def _require_utc(ts, label):
    if not isinstance(ts, datetime) or ts.tzinfo is None or ts.utcoffset() != timedelta(0):
        raise ValueError(f"{label}: independently verified timezone-aware UTC datetime required")
    return ts.astimezone(UTC)


def _closed_local(ts):
    d = ts.weekday()  # Python: Monday=0, Friday=4, Sunday=6
    clock = ts.time()
    return d == 5 or (d == 4 and clock >= time(FRIDAY_CUTOFF_HOUR_NY)) or (
        d == 6 and clock < time(SUNDAY_OPEN_HOUR_NY)
    )


def entry_admission(entry_utc, planned_exit_utc, *, source_to_utc_verified=False):
    """Decision uses ONLY proposed timestamps and a fixed calendar rule.

    Does not inspect bar availability at the planned exit. Never labels missing
    future prices "known" when submitting the entry.
    """
    if source_to_utc_verified is not True:
        raise ValueError("source UTC mapping unverified; do not apply NY session filter")
    entry = _require_utc(entry_utc, "entry")
    planned_exit = _require_utc(planned_exit_utc, "planned_exit")
    if not entry < planned_exit <= entry + MAX_HOLD:
        raise ValueError("invalid planned holding window")
    local_entry = entry.astimezone(NY)
    local_exit = planned_exit.astimezone(NY)
    if _closed_local(local_entry):
        return {"admitted": False, "reason": "entry_in_conservative_weekend_blackout"}
    if _closed_local(local_exit):
        return {"admitted": False, "reason": "planned_exit_in_conservative_weekend_blackout"}
    day = local_entry.date()
    while day <= local_exit.date():
        if day.weekday() == 4:
            cutoff = datetime.combine(day, time(FRIDAY_CUTOFF_HOUR_NY), NY).astimezone(UTC)
            if entry < cutoff <= planned_exit:
                return {"admitted": False, "reason": "planned_exposure_crosses_friday_cutoff"}
        day += timedelta(days=1)
    return {
        "admitted": True,
        "reason": "fixed_weekly_calendar_allows_hypothetical_entry",
        "not_a_broker_session_attestation": True,
        "still_requires_full_contiguous_quotes_and_a_valid_actual_exit": True,
        "historical_weekly_holidays_verified": False,
    }


def from_epoch_seconds(entry_s, expiry_s, *, source_to_utc_verified=False):
    if (not isinstance(entry_s, int) or isinstance(entry_s, bool)
        or not isinstance(expiry_s, int) or isinstance(expiry_s, bool)):
        raise ValueError("integer epoch seconds required, not a local wall-clock string")
    return entry_admission(datetime.fromtimestamp(entry_s, UTC),
                           datetime.fromtimestamp(expiry_s, UTC),
                           source_to_utc_verified=source_to_utc_verified)
