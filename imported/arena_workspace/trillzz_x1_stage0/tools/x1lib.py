"""X1 Stage 0 library: Japanese fixing calendar, gotobi classification and clock conversion.

Calendar
 * Japanese public holidays: official Cabinet Office syukujitsu.csv (raw/cao, hash in PROVENANCE).
 * Bank holidays added: Dec 31, Jan 2, Jan 3 (Japanese banks are closed Dec 31 - Jan 3; Jan 1 is a public holiday).
 * Fixing day = weekday that is neither a public nor a bank holiday (the Tokyo fixing is set on bank business days).
Day classes (Ito & Yamada 2017 sec. 3: "the 5th, 10th, 15th, 20th, 25th, and 30th ... as well as the end-of-month
trading day"; Table 5 dummies: 5th/10th days, Friday, last trading day of month):
 * MONTH_END : last fixing day of the calendar month.
 * GOTOBI    : nominal day 5/10/15/20/25/30 mapped to a fixing day (primary: PREVIOUS fixing day if the nominal day is
               not one - market convention; the paper does not state the rule, so NEXT is a sensitivity), excluding
               MONTH_END.  For February the nominal 30th does not exist and is covered by MONTH_END.
 * ORDINARY  : every other fixing day.
Clock
 * Tokyo fixing 09:55 JST = 00:55 UTC (Japan has no DST) on the same calendar date.
 * HistData states fixed EST without DST (UTC-5): 00:55 UTC on day D = 19:55 on day D-1 in the file's stamps.
 * The NY-local alternative (US DST) gives 20:55 on D-1 during US summer time.  Stage 0 tests which one holds.
"""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
UTC = timezone.utc
FIXED_EST = timezone(timedelta(hours=-5))
NY = ZoneInfo('America/New_York')
JST = timezone(timedelta(hours=9))

def public_holidays(path=ROOT / 'raw' / 'cao' / 'syukujitsu.csv'):
    out = set()
    for line in path.read_bytes().decode('cp932').splitlines()[1:]:
        d = line.split(',')[0].strip()
        if d:
            y, m, dd = (int(x) for x in d.split('/'))
            out.add(date(y, m, dd))
    return out

def bank_holidays(years):
    return {date(y, 12, 31) for y in years} | {date(y, 1, d) for y in years for d in (1, 2, 3)}

def fixing_days(start, end, hol=None):
    hol = (hol if hol is not None else public_holidays()) | bank_holidays(range(start.year - 1, end.year + 2))
    d, out = start, []
    while d <= end:
        if d.weekday() < 5 and d not in hol:
            out.append(d)
        d += timedelta(days=1)
    return out

def classify(days, roll='previous'):
    """Return {fixing_day: 'MONTH_END'|'GOTOBI'|'ORDINARY'} plus the nominal->mapped table."""
    s = sorted(days); ds = set(s); cls = {d: 'ORDINARY' for d in s}
    by_month = {}
    for d in s:
        by_month.setdefault((d.year, d.month), []).append(d)
    mapping = []
    for (y, m), lst in by_month.items():
        me = lst[-1]
        for nd in (5, 10, 15, 20, 25, 30):
            try:
                nom = date(y, m, nd)
            except ValueError:
                continue
            cand = nom; step = -1 if roll == 'previous' else 1
            while cand not in ds:
                cand += timedelta(days=step)
                if (cand.year, cand.month) != (y, m):
                    cand = None; break
            mapping.append((nom, cand))
            if cand is not None and cand != me:
                cls[cand] = 'GOTOBI'
        cls[me] = 'MONTH_END'
    return cls, mapping

def fix_utc(d):
    return datetime(d.year, d.month, d.day, 0, 55, tzinfo=UTC)

def utc_to_stamp(t, convention='FIXED_EST'):
    tz = FIXED_EST if convention == 'FIXED_EST' else NY
    return t.astimezone(tz).replace(tzinfo=None)

def stamp_to_utc(s, convention='FIXED_EST'):
    if convention == 'FIXED_EST':
        return s.replace(tzinfo=FIXED_EST).astimezone(UTC)
    return s.replace(tzinfo=NY).astimezone(UTC)
