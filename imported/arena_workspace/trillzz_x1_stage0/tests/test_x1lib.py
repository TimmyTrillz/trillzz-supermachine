"""Unit tests for the X1 clock and calendar. Run: python -I tests/test_x1lib.py"""
import sys
from datetime import date, datetime
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import x1lib as X

def eq(a, b, msg):
    assert a == b, f'{msg}: {a!r} != {b!r}'

def test_clock():
    # 09:55 JST == 00:55 UTC same date; == 19:55 previous date at fixed UTC-5
    eq(X.fix_utc(date(2012, 1, 4)).astimezone(X.JST).strftime('%Y-%m-%d %H:%M'), '2012-01-04 09:55', 'JST')
    eq(X.utc_to_stamp(X.fix_utc(date(2012, 1, 4))), datetime(2012, 1, 3, 19, 55), 'winter weekday')
    eq(X.utc_to_stamp(X.fix_utc(date(2015, 1, 5))), datetime(2015, 1, 4, 19, 55), 'Monday fix -> Sunday stamp')
    eq(X.utc_to_stamp(X.fix_utc(date(2016, 3, 1))), datetime(2016, 2, 29, 19, 55), 'leap-day month boundary')
    eq(X.utc_to_stamp(X.fix_utc(date(2013, 1, 1))), datetime(2012, 12, 31, 19, 55), 'year boundary')
    eq(X.utc_to_stamp(X.fix_utc(date(2012, 7, 2))), datetime(2012, 7, 1, 19, 55), 'summer, fixed EST')
    eq(X.utc_to_stamp(X.fix_utc(date(2012, 7, 2)), 'NY_LOCAL'), datetime(2012, 7, 1, 20, 55), 'summer, NY local (alternative)')
    eq(X.utc_to_stamp(X.fix_utc(date(2012, 1, 4)), 'NY_LOCAL'), datetime(2012, 1, 3, 19, 55), 'winter, NY local equals fixed')
    s = datetime(2014, 11, 2, 19, 55)            # US DST ends 2014-11-02: fixed stamp stays UTC-5
    eq(X.stamp_to_utc(s).strftime('%Y-%m-%d %H:%M'), '2014-11-03 00:55', 'round trip around a US DST change')

def test_calendar():
    days = X.fixing_days(date(2010, 1, 1), date(2017, 12, 31))
    ds = set(days)
    assert date(2010, 1, 4) in ds and date(2010, 1, 1) not in ds and date(2010, 12, 31) not in ds, 'bank holidays'
    assert date(2010, 3, 22) not in ds, 'substitute holiday from official CSV'
    assert date(2011, 1, 3) not in ds and date(2011, 1, 4) in ds, 'Jan 3 bank holiday'
    cls, mapping = X.classify(days)
    # 2010-01-10 is Sunday, 2010-01-11 Coming-of-Age Day -> previous fixing day is Fri 2010-01-08
    eq(dict(mapping)[date(2010, 1, 10)], date(2010, 1, 8), 'roll to previous fixing day')
    eq(cls[date(2010, 1, 29)], 'MONTH_END', 'month end (Jan 2010 last weekday)')
    eq(cls[date(2010, 2, 26)], 'MONTH_END', 'Feb month end')
    assert all(c in ('MONTH_END', 'GOTOBI', 'ORDINARY') for c in cls.values())
    cls_n, map_n = X.classify(days, roll='next')
    eq(dict(map_n)[date(2010, 1, 10)], date(2010, 1, 12), 'sensitivity: roll to next fixing day')

if __name__ == '__main__':
    test_clock(); test_calendar(); print('ALL X1 LIB TESTS PASSED')
