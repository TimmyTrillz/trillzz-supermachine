"""HistData ASCII tick parsing, quality checks and bid/ask M15 aggregation (stdlib only).

Format (HistData specification): "YYYYMMDD HHMMSSNNN,bid,ask,volume". The specification says EST WITHOUT daylight
saving (UTC-5). EMPIRICAL FINDING (outputs/v11/first_pass_EST_FIXED/M15_RECONCILIATION.csv): under that reading every
US-summer month is shifted by exactly one hour against the project's broker candles, and the Friday close lands at
21:59 UTC instead of 20:59 UTC. The stamps behave as NEW YORK LOCAL time (EST/EDT). Primary convention: NY_LOCAL.
Broker time (project hypothesis, fxlab.tz, independently supported by FOMC/NFP timing) = UTC+2 winter / UTC+3 EU summer.
Quotes are a third-party provider's (HistData) - NOT FundedNext prices or fills.
"""
from datetime import datetime, timedelta

from .tz import _eu_bounds, _us_bounds

EMBARGO_UTC = datetime(2025, 1, 1)
PIP = 0.0001
SESSIONS_UTC = (("Asia (22-07 UTC)", 22, 7), ("London (07-12 UTC)", 7, 12), ("London-NY overlap (12-16 UTC)", 12, 16),
                ("New York (16-21 UTC)", 16, 21), ("Rollover (21-22 UTC)", 21, 22))


def ny_local_to_utc(t):
    u = t + timedelta(hours=5)
    a, b = _us_bounds(u.year)
    return t + timedelta(hours=4) if a <= u < b else u


def eu_dst_to_utc(t):
    """UTC = raw + 4 h during EU summer time, else + 5 h (i.e. raw = broker UTC+2/+3 clock minus 7 h)."""
    u = t + timedelta(hours=5)
    a, b = _eu_bounds(u.year)
    return t + timedelta(hours=4) if a <= u < b else u


def histdata_v12_to_utc(t):
    """v12 convention (outputs/v12/TZ_AUDIT_DAILY.csv, HISTDATA_TIMEZONE_AUDIT.md): files from 2019 follow EU DST
    (decided per day against project candles 2023-24, 935 days; session edges 2019-22); 2018 files follow NY local time
    (session edges only: Sunday open 17:00 / Friday close 16:59 raw in the March 2018 mismatch weeks)."""
    return ny_local_to_utc(t) if t.year < 2019 else eu_dst_to_utc(t)


def parse_line(line, convention="NY_LOCAL"):
    """Default NY_LOCAL is kept only so that v11 outputs reproduce byte for byte; v12 work uses HISTDATA_V12."""
    s, b, a, _v = line.rstrip("\r\n").split(",")
    t = datetime(int(s[0:4]), int(s[4:6]), int(s[6:8]), int(s[9:11]), int(s[11:13]), int(s[13:15]), int(s[15:18]) * 1000)
    if convention == "EST_FIXED":
        return t + timedelta(hours=5), float(b), float(a)       # the specification's reading (rejected empirically)
    if convention == "EU_DST":
        return eu_dst_to_utc(t), float(b), float(a)
    if convention == "HISTDATA_V12":
        return histdata_v12_to_utc(t), float(b), float(a)
    if convention != "NY_LOCAL":
        raise ValueError(convention)
    return ny_local_to_utc(t), float(b), float(a)              # -> UTC (v11 reading; wrong in 2019-24 mismatch weeks)


def utc_to_broker(t):
    a, b = _eu_bounds(t.year)
    return t + timedelta(hours=3 if a <= t < b else 2)


def session(t_utc):
    h = t_utc.hour
    for name, a, b in SESSIONS_UTC:
        if (a < b and a <= h < b) or (a > b and (h >= a or h < b)):
            return name
    return "other"


def quantile(v, q):
    if not v:
        return None
    v = sorted(v); k = (len(v) - 1) * q; f = int(k); c = min(f + 1, len(v) - 1)
    return v[f] + (v[c] - v[f]) * (k - f)


class TickQC:
    """Streaming quality checks and aggregation for one file."""

    def __init__(self, pair):
        self.pair = pair
        self.n = self.dup = self.out_of_order = self.crossed = self.zero_spread = self.weekend = self.embargo = 0
        self.prev = None; self.prev_mid = None; self.gaps = []
        self.bars = {}               # broker M15 start -> [bo,bh,bl,bc, ao,ah,al,ac, ticks]
        self.minute_spread = {}      # utc minute -> last spread (pips)
        self.tick_spreads = []
        self.jumps = []              # candidate bad ticks: (t, jump_pips)
        self.first = self.last = None

    def add(self, t, bid, ask):
        self.n += 1
        if t >= EMBARGO_UTC:
            self.embargo += 1
            return
        if self.prev is not None:
            if (t, bid, ask) == self.prev:
                self.dup += 1
                return
            if t < self.prev[0]:
                self.out_of_order += 1
            gap = (t - self.prev[0]).total_seconds()
            if gap > 600 and not _weekend_gap(self.prev[0], t):
                self.gaps.append((self.prev[0], t, gap))
        if t.weekday() == 5 or (t.weekday() == 6 and t.hour < 21) or (t.weekday() == 4 and t.hour >= 22):
            self.weekend += 1
        spr = (ask - bid) / PIP
        if spr < 0:
            self.crossed += 1
        elif spr == 0:
            self.zero_spread += 1
        mid = (bid + ask) / 2
        if self.prev_mid is not None and abs(mid - self.prev_mid) / PIP > 20:
            self.jumps.append((t, (mid - self.prev_mid) / PIP))
        self.prev, self.prev_mid = (t, bid, ask), mid
        self.first = self.first or t; self.last = t
        self.tick_spreads.append(spr)
        self.minute_spread[t.replace(second=0, microsecond=0)] = spr
        bt = utc_to_broker(t)
        k = bt.replace(minute=bt.minute - bt.minute % 15, second=0, microsecond=0)
        r = self.bars.get(k)
        if r is None:
            self.bars[k] = [bid, bid, bid, bid, ask, ask, ask, ask, 1]
        else:
            r[1] = max(r[1], bid); r[2] = min(r[2], bid); r[3] = bid
            r[5] = max(r[5], ask); r[6] = min(r[6], ask); r[7] = ask; r[8] += 1


def _weekend_gap(a, b):
    """True if the gap spans the regular weekend close (Fri ~21-22 UTC to Sun ~21-22 UTC) or a known holiday close."""
    return (b - a).total_seconds() > 24 * 3600 or (a.weekday() == 4 and a.hour >= 20) or a.weekday() == 5 or (a.weekday() == 6 and a.hour < 23)
