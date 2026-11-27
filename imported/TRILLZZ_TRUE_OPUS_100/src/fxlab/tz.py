"""Broker clock -> UTC and financial-centre local time.

Working hypothesis (from outputs/DATA_QUALITY.md, NOT verified with the broker):
broker clock = UTC+2 in winter, UTC+3 during EU summer time (last Sunday of March 01:00 UTC
to last Sunday of October 01:00 UTC). Evidence: the US 08:30 ET payrolls spike falls on broker
15:30 in most months but on broker 14:30 in early November (EU already on winter time, US still
on summer time). This is inconsistent with a fixed offset and with the US-DST-driven
'NY close' convention, and consistent with EU-DST rules.

Implemented manually because the Windows Python here has no tzdata package for zoneinfo.
"""
from datetime import datetime, timedelta
from functools import lru_cache


def _last_sunday(year, month):
    d = datetime(year, month + 1, 1) - timedelta(days=1) if month < 12 else datetime(year, 12, 31)
    return d - timedelta(days=(d.weekday() - 6) % 7)


def _nth_sunday(year, month, n):
    d = datetime(year, month, 1)
    d += timedelta(days=(6 - d.weekday()) % 7)
    return d + timedelta(days=7 * (n - 1))


@lru_cache(maxsize=None)
def _eu_bounds(year):
    return (_last_sunday(year, 3) + timedelta(hours=1), _last_sunday(year, 10) + timedelta(hours=1))


@lru_cache(maxsize=None)
def _us_bounds(year):
    # DST starts 2nd Sunday March 02:00 local (07:00 UTC), ends 1st Sunday Nov 02:00 local (06:00 UTC)
    return (_nth_sunday(year, 3, 2) + timedelta(hours=7), _nth_sunday(year, 11, 1) + timedelta(hours=6))


def broker_offset_hours(broker_t):
    """Offset of broker clock from UTC under the EU-DST hypothesis."""
    a, b = _eu_bounds(broker_t.year)
    # bounds are in UTC; approximate by comparing broker time minus 2h (exact except within the switch hour)
    u = broker_t - timedelta(hours=2)
    return 3 if a <= u < b else 2


def to_utc(broker_t):
    return broker_t - timedelta(hours=broker_offset_hours(broker_t))


def london(utc_t):
    a, b = _eu_bounds(utc_t.year)
    return utc_t + timedelta(hours=1 if a <= utc_t < b else 0)


def new_york(utc_t):
    a, b = _us_bounds(utc_t.year)
    return utc_t - timedelta(hours=4 if a <= utc_t < b else 5)


def tokyo(utc_t):
    return utc_t + timedelta(hours=9)
