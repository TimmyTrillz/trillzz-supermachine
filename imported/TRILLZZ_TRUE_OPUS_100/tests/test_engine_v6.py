"""Engine v6 synthetic tests (hand-calculated): accounting separation, fail-closed timing, independent guard."""
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.engine import Signal, CostModel
from fxlab import engine_v4 as E4
from fxlab.engine_v6 import (simulate_one, run, metrics, AccountGuard, scheduled_entry_slot, simulated_risk_report)
from test_engine_v2 import bars

C = CostModel("T", {"EURUSD": 1.0}, rollover_mult=1.0, use_recorded_max=False, entry_slip_pips=0.0,
              stop_slip_pips=0.0, commission_usd_rt=0.07)
T0 = datetime(2024, 12, 30, 10, 0)  # Monday
Q = timedelta(minutes=15)


def ladder(n, drop=(), start=T0, p0=1.10000, step=0.0001):
    times, rows = [], []
    for k in range(n):
        if k in drop:
            continue
        p = p0 + k * step
        times.append(start + k * Q); rows.append((p, p + 0.00002, p - 0.00002, p))
    return bars(rows, times=times)


def test_open_at_data_end_is_not_realised_and_no_exit_fabricated():
    # 6 bars; BUY at k=1 open 1.10010 + 1 pip = 1.10020; deadline 10 slots later never reached.
    p = ladder(6)
    r = simulate_one(p, Signal("EURUSD", 0, "BUY", 100, 100, 10), C, "X")
    assert r.status == "OPEN_AT_DATA_END" and r.exit is None and r.exit_i is None and r.realised_usd is None
    # unrealised mark at the last close 1.10050: (1.10050 - 1.10020)/pip = +3.0 pips -> $0.30 - $0.07 = $0.23
    assert abs(r.unrealised_usd - 0.23) < 1e-9
    # v4 scored the same mark as a realised exit (the defect)
    t4 = E4.simulate_one(p, Signal("EURUSD", 0, "BUY", 100, 100, 10), C, "X")
    assert t4.reason == "UNRESOLVED_END_OF_DATA" and abs(t4.pnl_usd - 0.23) < 1e-9


def test_completed_metrics_exclude_open_trades():
    # one closed winner (+3.0 pips: entry 1.10020, deadline 5 slots -> exit close of k=5 = 1.10050) and one open trade
    p = ladder(12)
    closed = Signal("EURUSD", 0, "BUY", 100, 100, 5)
    opened = Signal("EURUSD", 6, "BUY", 100, 100, 50)
    res, _ = run(p, [closed, opened], C, "X")
    m = metrics(res)
    assert m["closed_trades"] == 1 and abs(m["realised_usd"] - 0.23) < 1e-9 and m["win_rate_pct"] == 100.0
    assert m["open_at_data_end"] == 1 and m["open_unrealised_usd"] > 0
    assert m["profit_factor"] is None  # no losing closed trade: undefined, not inflated by the open mark


def test_delayed_entry_fails_closed_by_default():
    # scheduled entry slot k=1 missing -> NOT_FILLED under FAIL_CLOSED; FIRST_AVAILABLE reproduces v4 late fill at k=2
    p = ladder(12, drop={1})
    r = simulate_one(p, Signal("EURUSD", 0, "BUY", 100, 100, 5), C, "X")
    assert r.status == "NOT_FILLED_DELAYED_ENTRY" and r.entry is None
    r2 = simulate_one(p, Signal("EURUSD", 0, "BUY", 100, 100, 5), C, "X", entry_policy="FIRST_AVAILABLE")
    assert r2.status == "CLOSED" and abs(r2.entry - 1.10030) < 1e-12


def test_weekend_scheduled_entry_slot():
    assert scheduled_entry_slot(datetime(2024, 3, 22, 23, 45)) == datetime(2024, 3, 25, 0, 0)
    assert scheduled_entry_slot(datetime(2024, 3, 20, 0, 45)) == datetime(2024, 3, 20, 1, 0)


def test_missing_event_deadline_quote_fails_closed_but_generic_clock_fills_late():
    # deadline 02:15-equivalent = k=5 bar missing
    p = ladder(12, drop={5})
    D = T0 + 6 * Q
    r = simulate_one(p, Signal("EURUSD", 0, "BUY", 100, 100, 5), C, "X", exit_at=D)
    assert r.status == "UNRESOLVED_EVENT_QUOTE" and r.realised_usd is None and r.exit is None
    g = simulate_one(p, Signal("EURUSD", 0, "BUY", 100, 100, 5), C, "X")   # generic clock exit: observable late fill
    assert g.status == "CLOSED" and g.exit_reason == "TIME_LATE_MISSING_BAR" and abs(g.exit - 1.10060) < 1e-12


def test_guard_rejects_risk_budget_and_notional_independent_of_strategy():
    p = ladder(30, p0=0.65000, step=0.0)  # AUD-like price: 0.01 lot notional = $650 + spread
    g = AccountGuard()
    ok1 = Signal("EURUSD", 0, "BUY", 100, 100, 20)     # risk 100 x $0.10 = $10.00 <= 12.50, notional ~$650 -> admitted
    too_risky = Signal("EURUSD", 1, "BUY", 130, 100, 5)  # risk $13.00 > $12.50 -> rejected
    too_big = Signal("EURUSD", 2, "SELL", 50, 50, 5)    # risk ok, but $650 + $650 > $1,000 -> rejected
    res, rej = run(p, [ok1, too_risky, too_big], C, "X", guard=g)
    assert [why for _, why in rej] == ["RISK_BUDGET", "NOTIONAL_CAP"] and len(res) == 1
    # single EURUSD-like position at 1.10 (notional $1,100) is rejected outright
    q = ladder(10, p0=1.10000, step=0.0)
    res2, rej2 = run(q, [Signal("EURUSD", 0, "BUY", 50, 50, 5)], C, "X", guard=AccountGuard())
    assert not res2 and rej2[0][1] == "NOTIONAL_CAP"


def test_guard_releases_notional_after_exit():
    p = ladder(40, p0=0.65000, step=0.0)
    a = Signal("EURUSD", 0, "BUY", 50, 50, 3)    # exits at close of k=3 (deadline k=4 open)
    b = Signal("EURUSD", 5, "BUY", 50, 50, 3)    # enters k=6, after a has closed -> admitted
    res, rej = run(p, [a, b], C, "X", guard=AccountGuard())
    assert len(res) == 2 and not rej


def test_simulated_risk_report_is_labelled_reporting_only():
    p = ladder(12)
    res, _ = run(p, [Signal("EURUSD", 0, "BUY", 100, 100, 5)], C, "X")
    rep = simulated_risk_report(res, p)
    assert rep["label"].startswith("SIMULATED_RISK_REPORT") and "not funded-account rule enforcement" in rep["label"]
