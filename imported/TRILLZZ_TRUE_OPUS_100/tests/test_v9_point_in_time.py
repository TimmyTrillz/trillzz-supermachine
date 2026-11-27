"""Point-in-time and embargo tests for the batch-4 rate-differential study (synthetic inputs where possible)."""
import csv
import os
import sys
from datetime import date, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import event_study_v9 as ES


def test_signal_uses_first_fixing_strictly_after_effective_date():
    ds = [date(2020, 1, d) for d in (6, 7, 8, 9, 10, 13)]
    fxp = (ds, {d: 1.0 + 0.01 * k for k, d in enumerate(ds)})
    t0, p0, t1, p1 = ES.fwd(fxp, date(2020, 1, 7), 2)   # change in force on 7 Jan -> entry 8 Jan, never 7 Jan
    assert t0 == date(2020, 1, 8) and t1 == date(2020, 1, 10)


def test_events_net_same_date_changes_and_ignore_zero_net():
    r0 = {"USD": 1.0, "EUR": 1.0, "GBP": 1.0, "AUD": 1.0, "NZD": 1.0}
    r1 = {"USD": 1.25, "EUR": 1.25, "GBP": 1.0, "AUD": 1.5, "NZD": 1.0}
    ev = ES.events({date(2020, 1, 1): r0, date(2020, 1, 2): r1}, date(2019, 1, 1), date(2021, 1, 1))
    got = {p: dd for _, p, dd, _ in ev}
    # EUR and USD both +25 -> EURUSD differential unchanged -> no event; GBP -25bp; AUD +25bp; NZD -25bp
    assert got == {"GBPUSD": -25.0, "AUDUSD": 25.0, "NZDUSD": -25.0}


def test_dev_entry_is_after_the_effective_date_in_every_time_zone():
    # entry broker 19:00 (UTC+2/3 -> 16:00-17:00 UTC) on the next business day: later than 24:00 of E in NY (05:00 UTC E+1)
    ev = [(date(2024, 9, 19), "EURUSD", 50.0, 0.0)]   # Fed cut in force 19 Sep 2024 (announced 18 Sep)
    rows = ES.dev_rows(ev)
    assert rows[0]["entry"] == datetime(2024, 9, 20, 19, 0)


def test_downloaded_series_respect_embargo():
    rates = [r["date_in_force"] for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "v9", "POLICY_RATES_DAILY.csv")))]
    fx = [r["date"] for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "v9", "FX_H10_DAILY.csv")))]
    assert max(rates) <= "2024-12-31" and max(fx) <= "2022-09-30"


def test_aud_changes_match_rba_official_list_2000_2022():
    ev = [r["effective_date_first_in_force"] for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "v9", "RATE_CHANGE_EVENTS.csv")))
          if r["currency"] == "AUD" and "2000-01-01" <= r["effective_date_first_in_force"] < "2022-09-01"]
    assert len(ev) == 57 and ev[0] == "2000-02-02" and ev[-1] == "2022-08-03"
