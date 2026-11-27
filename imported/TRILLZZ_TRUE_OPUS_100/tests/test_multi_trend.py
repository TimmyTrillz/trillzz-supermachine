"""Synthetic-data checks of the multi-asset trend engine (no real prices)."""
import os
import sys
from datetime import date, datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import multi_trend as mt
from fxlab import risk_policies as rp


def series(px, step, days=760, hours=(3, 10, 16, 22), wobble=0.002, seed=7):
    out, d, k, x = [], date(2010, 1, 4), 0, seed
    while (d - date(2010, 1, 4)).days < days:
        if d.weekday() < 5:
            for hr in hours:
                o = px
                k += 1
                x = (1103515245 * x + 12345) % 2 ** 31            # deterministic pseudo-random noise
                px = px * (1 + step) * (1 + wobble * (x / 2 ** 30 - 1))
                out.append((datetime(d.year, d.month, d.day, hr), o, max(o, px) * 1.0002, min(o, px) * 0.9998, px))
        d += timedelta(days=1)
    return out


def setup():
    sp = mt.specs()
    bars = {"EURUSD": series(1.10, 0.0001), "GBPUSD": series(1.50, -0.0001), "XAUUSD": series(1200.0, 0.0002),
            "US500": series(1500.0, 0.0001), "USDJPY": series(90.0, 0.00005)}
    return sp, bars


def test_trend_direction_risk_and_cap():
    sp, bars = setup()
    trades, events, shut = mt.simulate(bars, sp, rp.get_policy("SLEEVE_C"), start=datetime(2011, 1, 3), end=datetime(2012, 1, 1))
    assert trades
    dirs = {t["symbol"]: t["dir"] for t in trades}
    assert dirs.get("GBPUSD", "SELL") == "SELL" and dirs.get("XAUUSD", "BUY") == "BUY"
    for t in trades:
        assert t["planned_risk_usd"] <= 50.0 + 1e-6
        assert abs(abs(t["target"] - t["entry"]) - 4 * abs(t["entry"] - t["stop"])) < 1e-6
    opens = {}
    for t in trades:
        opens.setdefault(t["entry_time"][:10], set()).add(t["symbol"])
    # never more than 3 symbols entered on one rebalance day
    assert max(len(v) for v in opens.values()) <= 3


def test_signal_is_causal():
    sp, bars = setup()
    wc = {s: mt.weekly_closes(b) for s, b in bars.items()}
    sig = mt.weekly_signals(wc)
    for monday in sig:
        assert monday.weekday() == 0
    # changing a price AFTER a Monday must not change that Monday's picks
    m = sorted(sig)[10]
    bars2 = {s: [(t, o, h, l, c * (3 if t.date() >= m else 1)) for t, o, h, l, c in b] for s, b in bars.items()}
    sig2 = mt.weekly_signals({s: mt.weekly_closes(b) for s, b in bars2.items()})
    assert sig[m] == sig2[m]


# ---- S-MT3 'flip' mode (synthetic only) ----
def flip_series(px, days=1100, turn_day=700, seed=11):
    """Rises steadily, then falls steadily after turn_day (weekdays 4 bars/day)."""
    out, d, k, x = [], date(2010, 1, 4), 0, seed
    while (d - date(2010, 1, 4)).days < days:
        if d.weekday() < 5:
            step = 0.0004 if (d - date(2010, 1, 4)).days < turn_day else -0.0006
            for hr in (3, 10, 16, 22):
                o = px
                x = (1103515245 * x + 12345) % 2 ** 31
                px = px * (1 + step) * (1 + 0.002 * (x / 2 ** 30 - 1))
                out.append((datetime(d.year, d.month, d.day, hr), o, max(o, px) * 1.0002, min(o, px) * 0.9998, px))
        d += timedelta(days=1)
    return out


FN = {"name": "T", "per_trade": 187.5, "aggregate": 750.0, "daily": 750.0, "overall": 1750.0, "notional_cap": 100000.0,
      "max_open_positions": 4, "min_reward_risk": 3.0, "min_hold_bars": 480}


def test_flip_mode_holds_then_exits_on_flip():
    sp = mt.specs()
    bars = {"EURUSD": flip_series(1.10)}
    tr, ev, sh = mt.simulate(bars, sp, FN, start=datetime(2011, 1, 3), end=datetime(2013, 1, 1), risk=187.5, top_n=4,
                             balance=25000.0, mode="flip", entry_score=0.5)
    buys = [t for t in tr if t["dir"] == "BUY"]
    assert buys and buys[0]["reason"] in ("TREND_FLIP", "STOP", "TARGET")
    # held across many weeks, not reshuffled weekly
    first = buys[0]
    held_days = (datetime.strptime(first["exit_time"], "%Y.%m.%d %H:%M") - datetime.strptime(first["entry_time"], "%Y.%m.%d %H:%M")).days
    assert held_days > 28
    assert not any(t["reason"] == "REBALANCE" for t in tr)
    assert any(t["reason"] == "TREND_FLIP" for t in tr) or any(t["dir"] == "SELL" for t in tr)


def test_flip_mode_entry_score_and_carry_filter():
    sp = mt.specs()
    bars = {"EURUSD": flip_series(1.10)}
    tr_hi, _, _ = mt.simulate(bars, sp, FN, start=datetime(2011, 1, 3), end=datetime(2013, 1, 1), risk=187.5, top_n=4,
                              balance=25000.0, mode="flip", entry_score=99.0)
    assert tr_hi == []                                   # nothing is strong enough
    tr_c, ev_c, _ = mt.simulate(bars, sp, FN, start=datetime(2011, 1, 3), end=datetime(2013, 1, 1), risk=187.5, top_n=4,
                                balance=25000.0, mode="flip", entry_score=0.5, carry_ok=lambda s, d, v, p, t: False)
    assert tr_c == [] and any(e["event"] == "CARRY_FILTER_SKIPPED" for e in ev_c)
