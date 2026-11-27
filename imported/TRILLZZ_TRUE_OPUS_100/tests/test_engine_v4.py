"""Engine v4 clock-exit tests (hand-calculated). Run: python -m pytest -q tests -p no:cacheprovider"""
import os
import sys
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.engine import Signal, CostModel
from fxlab.engine_v4 import simulate_one, add_market_slots, market_slots_between
from test_engine_v2 import bars

C = CostModel("T", {"EURUSD": 1.0}, rollover_mult=1.0, use_recorded_max=False, entry_slip_pips=0.0,
              stop_slip_pips=0.0, commission_usd_rt=0.0)
T0 = datetime(2024, 3, 20, 0, 45)   # Wednesday; signal bar 00:45, scheduled entry 01:00
Q = timedelta(minutes=15)


def ladder(n, drop=()):
    """n bars from T0; bar k has open = close = 1.10000 + k pips (distinct, so every fill price identifies its bar).
    Bars whose index is in `drop` are missing."""
    times, rows = [], []
    for k in range(n):
        if k in drop:
            continue
        p = 1.10000 + k * 0.0001
        times.append(T0 + k * Q); rows.append((p, p + 0.00002, p - 0.00002, p))
    return bars(rows, times=times)


def test_market_slot_clock_skips_weekend_only():
    # Fri 23:00 + 8 slots: 23:15, 23:30, 23:45, Mon 00:00, 00:15, 00:30, 00:45, 01:00 -> Monday 01:00
    assert add_market_slots(datetime(2024, 3, 22, 23, 0), 8) == datetime(2024, 3, 25, 1, 0)
    assert add_market_slots(datetime(2024, 3, 20, 1, 0), 76) == datetime(2024, 3, 20, 20, 0)  # S011 mismatch-week hold
    assert market_slots_between(datetime(2024, 3, 20, 1, 0), datetime(2024, 3, 20, 20, 0)) == 76


def test_reproduces_s011_defect_shape_and_fix():
    # 5-slot hold from 01:00 -> deadline 02:15. Bars k=1..5 have opens 01:00..02:00. Drop bar k=3 (01:30).
    # v1-v3 counting 5 AVAILABLE bars would exit at the close of k=6 (02:15 bar), i.e. AFTER the deadline.
    # v4: exit at the close of the bar ENDING at 02:15 = k=5 (02:00 bar): price 1.10000 + 5 pips = 1.10050.
    p = ladder(10, drop={3})
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 100, 100, 5), C, "X")
    assert t.reason == "TIME" and t.exit_deadline == datetime(2024, 3, 20, 2, 15)
    assert abs(t.exit - 1.10050) < 1e-12 and t.exit_fill_time == datetime(2024, 3, 20, 2, 15)
    assert t.missing_slots_in_window == 1
    # entry at k=1 open 1.10010 + 1 pip spread = 1.10020 -> pnl = +3.0 pips
    assert abs(t.pnl_pips - 3.0) < 1e-6


@pytest.mark.parametrize("drop", range(1, 6))
def test_missing_bar_at_every_position_in_window(drop):
    # Holding window bars k=1..5 (opens 01:00-02:00), deadline 02:15. Remove one bar at each position.
    p = ladder(10, drop={drop})
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 100, 100, 5), C, "X")
    if drop == 1:
        # entry bar missing: fill at first printed open after the signal = k=2 open 1.10020 (+1 pip) -> entry_late
        assert t.entry_late and abs(t.entry - 1.10030) < 1e-12
    if drop == 5:
        # bar immediately before the deadline missing: the pre-deadline price is unobservable.
        # Exit at the OPEN of the first bar at/after 02:15 = k=6 open 1.10060; never the earlier close 1.10040.
        assert t.reason == "TIME_LATE_MISSING_BAR" and abs(t.exit - 1.10060) < 1e-12
        assert t.exit_fill_time == datetime(2024, 3, 20, 2, 15)
    else:
        assert t.reason == "TIME" and abs(t.exit - 1.10050) < 1e-12 and t.exit_fill_time == datetime(2024, 3, 20, 2, 15)


def test_missing_bars_before_event_two_in_a_row():
    # Drop k=4 and k=5: first observable at/after deadline is k=6 open 1.10060
    t = simulate_one(ladder(10, drop={4, 5}), Signal("EURUSD", 0, "BUY", 100, 100, 5), C, "X")
    assert t.reason == "TIME_LATE_MISSING_BAR" and abs(t.exit - 1.10060) < 1e-12


def test_explicit_event_deadline_overrides_max_hold():
    # max_hold says 8 slots but the event deadline is 02:00 -> exit at the close of the 01:45 bar (k=4) = 1.10040
    t = simulate_one(ladder(12), Signal("EURUSD", 0, "BUY", 100, 100, 8), C, "X", exit_at=datetime(2024, 3, 20, 2, 0))
    assert t.reason == "TIME" and abs(t.exit - 1.10040) < 1e-12


def test_gap_through_stop_after_missing_bar():
    # BUY entry ask 1.10010+1 pip = 1.10020 (k=1); stop 10 -> 1.09920. k=2 missing; k=3 opens 1.09800 -> STOP_GAP at open
    times = [T0 + k * Q for k in (0, 1, 3, 4, 5, 6, 7)]
    rows = [(1.1, 1.1, 1.1, 1.1), (1.1001, 1.1002, 1.1, 1.1001), (1.098, 1.0981, 1.0979, 1.098)] + [(1.098,) * 4] * 4
    t = simulate_one(bars(rows, times=times), Signal("EURUSD", 0, "BUY", 10, 50, 5), C, "X")
    assert t.reason == "STOP_GAP" and abs(t.exit - 1.09800) < 1e-12 and abs(t.pnl_pips + 22.0) < 1e-6


def test_sell_late_exit_pays_spread_at_observed_open():
    # SELL entry bid open k=1 1.10010. Deadline bar k=5 missing -> exit at ask of k=6 open = 1.10060 + 1 pip = 1.10070
    t = simulate_one(ladder(10, drop={5}), Signal("EURUSD", 0, "SELL", 100, 100, 5), C, "X")
    assert t.reason == "TIME_LATE_MISSING_BAR" and abs(t.exit - 1.10070) < 1e-12 and abs(t.pnl_pips + 6.0) < 1e-6


def test_end_of_data_unresolved():
    t = simulate_one(ladder(4), Signal("EURUSD", 0, "BUY", 100, 100, 10), C, "X")
    assert t.reason == "UNRESOLVED_END_OF_DATA" and t.truncated
