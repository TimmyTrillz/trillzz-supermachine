"""Engine v3 outage-handling tests (hand-calculated). Run: python -m pytest -q tests -p no:cacheprovider"""
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from fxlab.engine import Signal, CostModel
from fxlab.engine_v3 import simulate_one
from test_engine_v2 import bars, FLAT  # reuse synthetic-bar helper

C = CostModel("T", {"EURUSD": 1.0}, rollover_mult=1.0, use_recorded_max=False, entry_slip_pips=0.0,
              stop_slip_pips=0.5, commission_usd_rt=0.0)
T = [datetime(2024, 7, 2, 11, 15), datetime(2024, 7, 2, 11, 30), datetime(2024, 7, 2, 11, 45),
     datetime(2024, 7, 3, 0, 0), datetime(2024, 7, 3, 0, 15), datetime(2024, 7, 3, 0, 30)]


def test_no_exit_at_pre_gap_price_stop_gap_at_reopen():
    # BUY entry ask 1.10000+1pip = 1.10010 (bar 1); stop 20 -> 1.09810. Reopen bar 3 opens 1.09700 (< stop).
    # v2 would have exited at bar-2 close 1.10020 (+1.0 pip). v3: STOP_GAP at 1.09700 - 0.5 slip = 1.09695 -> -31.5 pips.
    rows = [FLAT, FLAT, (1.1, 1.1003, 1.0999, 1.1002), (1.097, 1.0975, 1.0965, 1.097), FLAT, FLAT]
    t = simulate_one(bars(rows, times=T), Signal("EURUSD", 0, "BUY", 20, 50, 10), C, "X")
    assert t.reason == "STOP_GAP" and t.exit_i == 3 and abs(t.pnl_pips + 31.5) < 1e-6 and t.crossed_gap


def test_bar_count_policy_holds_through_gap():
    # Reopen 1.10050 is within stop/target: the trade continues; time exit at bar 1+4-1 = 4 close 1.10000 -> -1.0 pip
    rows = [FLAT, FLAT, FLAT, (1.1005, 1.1006, 1.1004, 1.1005), FLAT, FLAT]
    t = simulate_one(bars(rows, times=T), Signal("EURUSD", 0, "BUY", 20, 50, 4), C, "X")
    assert t.reason == "TIME" and t.exit_i == 4 and abs(t.pnl_pips + 1.0) < 1e-6 and t.crossed_gap


def test_conservative_policy_closes_at_first_available_open():
    # CONSERVATIVE: close at reopen open 1.10050 minus 1.0 pip gap slip = 1.10040 -> +3.0 pips; gross = (1.10050-1.10000) = +5.0
    rows = [FLAT, FLAT, FLAT, (1.1005, 1.1006, 1.1004, 1.1005), FLAT, FLAT]
    t = simulate_one(bars(rows, times=T), Signal("EURUSD", 0, "BUY", 20, 50, 4), C, "X", gap_policy="CONSERVATIVE")
    assert t.reason == "GAP_FIRST_AVAILABLE" and t.exit_i == 3 and abs(t.pnl_pips - 3.0) < 1e-6
    assert abs(t.gross_pips - 5.0) < 1e-6


def test_entry_before_hole_fills_at_reopen_not_rejected():
    # signal on bar 2 (11:45), hole follows: fill at bar-3 open 1.10500 + 1 pip = 1.10510, flagged entry_after_gap
    rows = [FLAT, FLAT, FLAT, (1.105, 1.1051, 1.1049, 1.105), FLAT, FLAT]
    t = simulate_one(bars(rows, times=T), Signal("EURUSD", 2, "BUY", 20, 50, 2), C, "X")
    assert t is not None and t.entry_i == 3 and abs(t.entry - 1.10510) < 1e-12 and t.entry_after_gap


def test_stale_fill_bar_no_longer_rejected_but_stale_signal_bar_is():
    stale_bar = (1.1, 1.1, 1.1, 1.1, 1, 0)
    assert simulate_one(bars([FLAT, stale_bar, FLAT]), Signal("EURUSD", 0, "BUY", 10, 10, 2), C, "X") is not None
    assert simulate_one(bars([stale_bar, FLAT, FLAT]), Signal("EURUSD", 0, "BUY", 10, 10, 2), C, "X") is None
