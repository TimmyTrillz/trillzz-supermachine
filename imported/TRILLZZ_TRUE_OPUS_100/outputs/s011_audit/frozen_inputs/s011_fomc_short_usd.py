"""S011: short-USD premium on scheduled FOMC announcement days (monetary-policy uncertainty premium)."""
from datetime import datetime, timedelta, date

from .common import allowed, mk
from .. import tz

# Statement days from https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm (read 2026-11-20).
# These dates are published about a year in advance, so they are point-in-time information, not lookahead.
FOMC_DAYS = [date(2023, 2, 1), date(2023, 3, 22), date(2023, 5, 3), date(2023, 6, 14), date(2023, 7, 26),
             date(2023, 9, 20), date(2023, 11, 1), date(2023, 12, 13), date(2024, 1, 31), date(2024, 3, 20),
             date(2024, 5, 1), date(2024, 6, 12), date(2024, 7, 31), date(2024, 9, 18), date(2024, 11, 7),
             date(2024, 12, 18)]

SPEC = {
    "id": "S011", "name": "FOMC-day short-USD (pre-announcement)", "family": "Monetary-policy uncertainty premium",
    "hypothesis": "On scheduled FOMC statement days the USD weakens against AUD, NZD, EUR and GBP, mostly before the "
                  "2:00pm ET statement.",
    "rationale": "Mueller, Tahbaz-Salehi & Vedolin (2017, JF; methods read in the SRC DP 54 version) find short-USD "
                 "returns concentrated on FOMC days, about 75% earned before 2:15pm ET. Their Table 1 (4pm NY sampling, "
                 "1994-2010) shows AUD +21.8bp (t 2.72), GBP +15.2bp (t 2.94), NZD +20.3bp (t 2.50), EUR +10.0bp (t 1.66). "
                 "They interpret it as compensation to constrained intermediaries for bearing policy uncertainty, "
                 "and report it survives bid-ask costs.",
    "features": "Public FOMC calendar; clock (EU-DST broker clock, US DST for the ET statement time); daily ATR.",
    "entry": "BUY all four XXXUSD. Decision on the completed broker 00:45 bar of the FOMC day (fill 01:00, just after "
             "the broker rollover hours).",
    "exit": "Time exit at the close of the bar ending exactly at the 14:00 ET statement (broker 20:45 or 19:45 bar "
            "depending on DST mismatch). Stop 1.0*ATRd, target 2.0*ATRd.",
    "failure_regime": "Post-2010 decay (paper sample ends 2010); hawkish-surprise regimes (2023 hikes); only 16 events.",
    "sources": "R019;R020",
    "falsifier": "Zero-cost average FOMC-day pre-announcement return not positive across 2023-24, or BASE net <= 0 in "
                 "either year.",
    "support": "DIRECT (same mechanism, same pairs, earlier sample). Unsupported assumption: 2023-24 persistence; "
               "our 01:00-broker entry instead of the paper's 4pm-NY prior-day sampling (avoids rollover spread).",
}

PARAMS = {"entry": "BROKER_0100", "exit": "PRE_ANNOUNCEMENT", "k_stop": 1.0, "k_tgt": 2.0}
VARIANTS = [
    {"entry": "BROKER_0100", "exit": "NY_1600", "k_stop": 1.0, "k_tgt": 2.0},
    {"entry": "PREV_NY_1600", "exit": "PRE_ANNOUNCEMENT", "k_stop": 1.0, "k_tgt": 2.0},
]


def _broker_from_ny(d, hh, mm):
    """Broker-clock datetime of NY local time hh:mm on date d (US DST for NY, EU-DST hypothesis for broker)."""
    ny = datetime(d.year, d.month, d.day, hh, mm)
    us = (tz._us_bounds(d.year)[0] <= ny + timedelta(hours=4) < tz._us_bounds(d.year)[1])
    utc = ny + timedelta(hours=4 if us else 5)
    a, b = tz._eu_bounds(d.year)
    return utc + timedelta(hours=3 if a <= utc < b else 2)


def generate(ctx, p):
    out = []
    for s, b in ctx.data.items():
        for d in FOMC_DAYS:
            if p["entry"] == "BROKER_0100":
                sig_t = datetime(d.year, d.month, d.day, 0, 45)
            else:  # 4pm NY on the previous US business day, minus one bar
                prev = d - timedelta(days=1)
                sig_t = _broker_from_ny(prev, 16, 0) - timedelta(minutes=15)
            ann = _broker_from_ny(d, 14, 0)
            end_t = ann if p["exit"] == "PRE_ANNOUNCEMENT" else _broker_from_ny(d, 16, 0)
            i = ctx.idx[s].get(sig_t)
            if i is None or not allowed(ctx, s, i):
                continue
            hold = int((end_t - (sig_t + timedelta(minutes=15))).total_seconds() // 900)
            atr = ctx.atrd[s][i]
            out.append(mk(s, i, "BUY", p["k_stop"] * atr, p["k_tgt"] * atr, hold))
    return out
