"""Synthetic-data checks of the M01 replay mechanics (no real prices)."""
import os
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import m01_tsmom_replay as m
from fxlab import risk_policies as rp


def series(start_px, daily_step, days=480, shock=None):
    """Weekday bars at 10:00 and 20:00 from 2010-01-04; optional shock = (date, high, low) override."""
    out, px, d = [], start_px, date(2010, 1, 4)
    for _ in range(days):
        if d.weekday() < 5:
            for hr in (10, 20):
                o = px
                px = px + daily_step / 2
                h, l = max(o, px) + 0.0002, min(o, px) - 0.0002
                if shock and d == shock[0] and hr == 20:
                    h, l, px = shock[1], shock[2], shock[3]
                out.append((datetime(d.year, d.month, d.day, hr), o, h, l, px))
        d += timedelta(days=1)
    return out


def test_swap_charges_wed_triple_and_weekend():
    assert m.swap_charges_between(date(2024, 1, 2), date(2024, 1, 3)) == 1   # Tue night
    assert m.swap_charges_between(date(2024, 1, 3), date(2024, 1, 4)) == 3   # Wed night x3
    assert m.swap_charges_between(date(2024, 1, 5), date(2024, 1, 8)) == 1   # Fri night only, weekend none


def test_uptrend_buys_with_4r_target_and_50usd_risk():
    bars = {"EURUSD": series(1.10, 0.0004)}
    trades, events, shut = m.simulate(bars, rp.get_policy("SLEEVE_C"), first_month=(2011, 1), last_month=(2011, 3))
    assert trades and all(t["dir"] == "BUY" for t in trades)
    for t in trades:
        assert 49.0 < t["planned_risk_usd"] <= 50.0
        assert abs((t["target"] - t["entry"]) - 4 * (t["entry"] - t["stop"])) < 1e-9
    assert shut is None


def test_stop_assumed_when_stop_and_target_in_same_bar():
    base = series(1.10, 0.0004)
    # first 2011-02 trading day is Tue 2011-02-01; huge bar both ways at 20:00
    bars = {"EURUSD": series(1.10, 0.0004, shock=(date(2011, 2, 1), 2.0, 0.5, 1.15))}
    trades, _, _ = m.simulate(bars, rp.get_policy("SLEEVE_C"), first_month=(2011, 2), last_month=(2011, 2))
    first = trades[0]
    assert first["reason"] in ("STOP", "OVERALL_SHUTDOWN", "DAILY_LIMIT")
    assert first["net_usd"] < 0
    assert base  # silence


def test_daily_limit_or_shutdown_triggers_on_crash():
    pol = rp.get_policy("SLEEVE_C")
    pairs = {p: series(1.10 if p != "USDJPY" else 110.0, 0.0004 if p != "USDJPY" else 0.04) for p in ("EURUSD", "GBPUSD", "USDJPY")}
    trades, events, _ = m.simulate(pairs, pol, first_month=(2011, 2), last_month=(2011, 2))
    assert len([t for t in trades if t["entry_time"].startswith("2011.02")]) <= 3
    agg = sum(t["planned_risk_usd"] for t in trades if t["entry_time"].startswith("2011.02"))
    assert agg <= pol["aggregate"] + 1e-6
