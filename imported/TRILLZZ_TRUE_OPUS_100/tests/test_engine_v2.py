"""Engine v2 deterministic tests with hand-calculated expected values.

Every expected number is written out arithmetically in the comment above its assertion.
Run: python -m pytest -q tests -p no:cacheprovider
"""
import os
import sys
from datetime import datetime, timedelta, date

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from fxlab.data import Bars
from fxlab.engine import Signal, CostModel
from fxlab.engine_v2 import (Prepared, simulate_one, accept_non_overlapping, account_path, funded_feasibility,
                             hole_after, is_weekend_gap)

E = 1e-9


def cm(spread=1.0, comm=0.0, eslip=0.0, sslip=0.0, roll=1.0, rec=False):
    return CostModel("T", {"EURUSD": spread}, rollover_mult=roll, use_recorded_max=rec, entry_slip_pips=eslip,
                     stop_slip_pips=sslip, commission_usd_rt=comm)


def bars(rows, start=datetime(2023, 3, 1, 10, 0), times=None):
    """rows: (o,h,l,c) or (o,h,l,c,tv,spr_pts)."""
    b = Bars("EURUSD")
    for k, r in enumerate(rows):
        t = times[k] if times else start + timedelta(minutes=15 * k)
        o, h, l, c = r[:4]
        tv = r[4] if len(r) > 4 else 100
        sp = r[5] if len(r) > 5 else 0
        b.ts.append(t); b.ts_str.append(t.strftime("%Y.%m.%d %H:%M:%S"))
        b.o.append(o); b.h.append(h); b.l.append(l); b.c.append(c); b.tv.append(tv); b.spr_pts.append(sp)
    b.n = len(rows)
    return Prepared({"EURUSD": b})


FLAT = (1.10000, 1.10001, 1.09999, 1.10000)


def test_signal_timing_fills_next_open_not_signal_close():
    # signal bar closes 1.10500, next bar opens 1.10300. BUY with 1.0 pip spread -> entry 1.10300 + 0.00010 = 1.10310
    p = bars([(1.1, 1.106, 1.099, 1.105), (1.103, 1.1031, 1.1029, 1.103), (1.103, 1.1031, 1.1029, 1.103)])
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 50, 50, 2), cm(), "X")
    assert t.entry_i == 1 and abs(t.entry - 1.10310) < E
    # time exit at close of bar 2 (bid 1.10300): pips = (1.10300 - 1.10310)/0.0001 = -1.0 ; gross = 0.0
    assert t.reason == "TIME" and t.exit_i == 2 and abs(t.pnl_pips + 1.0) < 1e-6 and abs(t.gross_pips) < 1e-6


def test_buy_stop_gap_fills_at_open_with_slippage():
    # entry ask = 1.10000 + 1.0 pip = 1.10010; stop 10 pips -> 1.09910. Bar 2 opens 1.09800 (gapped through stop).
    # exit = 1.09800 - 0.5 pip slip = 1.09795 ; pnl = (1.09795 - 1.10010)/0.0001 = -21.5 pips
    # gross (bid-to-bid, slippage removed) = (1.09800 - 1.10000)/0.0001 = -20.0
    p = bars([FLAT, (1.1, 1.10005, 1.09995, 1.1), (1.098, 1.0981, 1.0975, 1.0978)])
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 10, 30, 5), cm(sslip=0.5), "X")
    assert t.reason == "STOP_GAP" and abs(t.exit - 1.09795) < E
    assert abs(t.pnl_pips + 21.5) < 1e-6 and abs(t.gross_pips + 20.0) < 1e-6


def test_sell_target_gap_exits_at_ask_open():
    # SELL entry at bid 1.10000. target 10 pips -> ask 1.09900. Bar 2 bid opens 1.09850 -> ask 1.09860 <= target.
    # exit 1.09860 ; pnl = (1.10000 - 1.09860)/0.0001 = +14.0 ; gross = 1.10000 - 1.09850 = +15.0
    p = bars([FLAT, (1.1, 1.10005, 1.09995, 1.1), (1.0985, 1.0986, 1.0984, 1.0985)])
    t = simulate_one(p, Signal("EURUSD", 0, "SELL", 30, 10, 5), cm(), "X")
    assert t.reason == "TARGET_GAP" and abs(t.exit - 1.09860) < E and abs(t.pnl_pips - 14.0) < 1e-6
    assert abs(t.gross_pips - 15.0) < 1e-6


def test_spread_and_commission_reconcile():
    # flat market, BUY, spread 1.2 pips, commission $0.07: pnl_pips = -1.2 ; usd = -1.2*0.10 - 0.07 = -0.19
    # net pips incl. commission = -0.19 / 0.10 = -1.9 ; gross = 0
    p = bars([FLAT] * 4)
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 50, 50, 2), cm(spread=1.2, comm=0.07), "X")
    assert abs(t.pnl_pips + 1.2) < 1e-6 and abs(t.pnl_usd + 0.19) < 1e-9 and abs(t.net_pips_incl_comm + 1.9) < 1e-6
    assert abs(t.gross_pips) < 1e-6 and abs(t.spread_entry_pips - 1.2) < 1e-6


def test_sell_pays_spread_at_exit():
    # flat market, SELL entry bid 1.10000, time exit at ask = 1.10000 + 1.6 pip -> pnl -1.6 pips
    p = bars([FLAT] * 4)
    t = simulate_one(p, Signal("EURUSD", 0, "SELL", 50, 50, 2), cm(spread=1.6), "X")
    assert abs(t.pnl_pips + 1.6) < 1e-6 and abs(t.spread_exit_pips - 1.6) < 1e-6 and abs(t.gross_pips) < 1e-6


def test_rollover_multiplier_and_recorded_spread_max():
    # bar at 23:00 broker: spread 1.0 * 2 = 2.0 pips. Recorded spread 30 points = 3.0 pips > 2.0 -> 3.0 used.
    start = datetime(2023, 3, 1, 22, 45)
    p = bars([FLAT, FLAT + (100, 30), FLAT], start=start)
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 50, 50, 1), cm(roll=2.0, rec=True), "X")
    assert abs(t.spread_entry_pips - 3.0) < 1e-6
    p2 = bars([FLAT, FLAT + (100, 0), FLAT], start=start)
    t2 = simulate_one(p2, Signal("EURUSD", 0, "BUY", 50, 50, 1), cm(roll=2.0, rec=True), "X")
    assert abs(t2.spread_entry_pips - 2.0) < 1e-6


def test_same_bar_stop_and_target_is_stop_with_slippage():
    # entry ask 1.10010 ; stop 10 -> 1.09910, target 10 -> 1.10110. Bar spans both. Stop assumed: exit 1.09910 - 0.3 pip
    # pnl = (1.09907 - 1.10010)/0.0001 = -10.3
    p = bars([FLAT, (1.1, 1.103, 1.097, 1.1)])
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 10, 10, 3), cm(sslip=0.3), "X")
    assert t.reason == "STOP" and abs(t.pnl_pips + 10.3) < 1e-6


def test_stale_quote_rejected():
    stale_bar = (1.1, 1.1, 1.1, 1.1, 1, 0)
    p = bars([stale_bar, FLAT, FLAT])
    assert simulate_one(p, Signal("EURUSD", 0, "BUY", 10, 10, 2), cm(), "X") is None  # stale signal bar
    p = bars([FLAT, stale_bar, FLAT])
    assert simulate_one(p, Signal("EURUSD", 0, "BUY", 10, 10, 2), cm(), "X") is None  # stale fill bar
    p = bars([(1.1, 1.1, 1.1, 1.1, 50, 0), FLAT, FLAT])  # flat but active (tv=50): not stale
    assert simulate_one(p, Signal("EURUSD", 0, "BUY", 10, 10, 2), cm(), "X") is not None


def test_missing_candles_force_gap_exit_and_block_fills():
    # bars at 10:00, 10:15, 10:30 then a hole until 14:00 (like 2024-07-02). BUY on bar 0, hold 10.
    times = [datetime(2024, 7, 2, 10, 0), datetime(2024, 7, 2, 10, 15), datetime(2024, 7, 2, 10, 30),
             datetime(2024, 7, 2, 14, 0), datetime(2024, 7, 2, 14, 15)]
    rows = [FLAT, (1.1, 1.1002, 1.0999, 1.1), (1.1, 1.1003, 1.0999, 1.1002), (1.105, 1.106, 1.104, 1.105), FLAT]
    p = bars(rows, times=times)
    assert p.hole["EURUSD"] == [False, False, True, False, False]
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 50, 100, 10), cm(), "X")
    # exit at close of bar 2 (last bar before hole) = 1.10020 bid ; entry 1.10010 -> +1.0 pip
    assert t.reason == "GAP_EXIT" and t.exit_i == 2 and abs(t.pnl_pips - 1.0) < 1e-6
    # a signal on bar 2 would fill after the hole -> rejected
    assert simulate_one(p, Signal("EURUSD", 2, "BUY", 50, 100, 10), cm(), "X") is None


def test_weekend_gap_is_not_a_hole():
    fri, mon = datetime(2024, 7, 5, 23, 45), datetime(2024, 7, 8, 0, 0)
    assert is_weekend_gap(fri, mon)
    assert not is_weekend_gap(datetime(2024, 7, 2, 11, 45), datetime(2024, 7, 3, 0, 0))


def test_position_overlap_rejected_and_counted():
    p = bars([FLAT] * 20)
    sigs = [Signal("EURUSD", 0, "BUY", 50, 50, 5), Signal("EURUSD", 3, "SELL", 50, 50, 5),
            Signal("EURUSD", 5, "BUY", 50, 50, 5), Signal("EURUSD", 6, "BUY", 50, 50, 5)]
    acc, tr, rej = accept_non_overlapping(p, sigs, cm(), "X")
    # trade 1 occupies bars 1..5 -> signals at 3 and 5 rejected (i <= exit_i 5); signal at 6 accepted
    assert [s.i for s in acc] == [0, 6] and rej == {"OVERLAP": 2}


def test_floating_drawdown_and_day_boundary():
    # BUY entered 2023-03-01 23:30 (ask 1.10010, spread 1.0). Day 1 last bar closes 1.09700 bid -> MTM -31 pips = -$3.10
    # minus $0.07 commission = -3.17 on 2023-03-01. Exits 2023-03-02 at time exit close 1.10200 -> +19 pips = +1.90 - 0.07
    # = +1.83 total; change booked on day 2 = 1.83 - (-3.17) = +5.00. Floating max DD = 3.17 (realised never negative).
    times = [datetime(2023, 3, 1, 23, 15), datetime(2023, 3, 1, 23, 30), datetime(2023, 3, 1, 23, 45),
             datetime(2023, 3, 2, 0, 0), datetime(2023, 3, 2, 0, 15)]
    rows = [FLAT, FLAT, (1.1, 1.1, 1.097, 1.097), (1.097, 1.102, 1.097, 1.102), (1.102, 1.1021, 1.1019, 1.102)]
    p = bars(rows, times=times)
    c = cm(comm=0.07)
    t = simulate_one(p, Signal("EURUSD", 0, "BUY", 100, 100, 3), c, "X")
    assert t.reason == "TIME" and t.exit_i == 3 and abs(t.pnl_usd - 1.83) < 1e-9
    a = account_path(p, [t], c, date(2023, 3, 1), date(2023, 3, 2))
    assert abs(a["series"][0][1] - (5000 - 3.17)) < 1e-9 and abs(a["series"][1][1] - 5001.83) < 1e-9
    assert abs(a["max_dd_usd"] - 3.17) < 1e-9 and abs(a["worst_day_usd"] + 3.17) < 1e-9


def test_account_concurrency_risk_and_limits():
    p = bars([FLAT] * 30)
    sigs = [Signal("EURUSD", 0, "BUY", 20, 50, 10)]
    t1 = simulate_one(p, sigs[0], cm(), "A")
    t2 = simulate_one(p, Signal("EURUSD", 2, "SELL", 30, 50, 10), cm(), "B")  # different strategy id, concurrent
    a = account_path(p, [t1, t2], cm(), date(2023, 3, 1), date(2023, 3, 1))
    # open stop risk = (20 + 30) pips * $0.10 = $5.00 ; two concurrent positions
    assert a["max_concurrent_positions"] == 2 and abs(a["max_open_stop_risk_usd"] - 5.0) < 1e-9
    assert not a["breach_hyp_daily_loss_5pct"] and not a["breach_hyp_max_dd_10pct"]
    f = funded_feasibility([t1, t2], a, risk_pct=0.5)
    # median stop of [20,30] (upper median) = 30 pips ; lot = $25 / (30 * $10) = 0.0833 -> 0.08 lot
    assert f["median_stop_pips"] == 30 and abs(f["lot_for_risk"] - 0.08) < 1e-9
