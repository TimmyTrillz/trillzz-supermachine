"""Synthetic checks of the FX factory engine (no real prices)."""
import math
import os
import random
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))

import fx_factory as fx


def synth(n=1500, seed=3, start=1.10):
    rng, out, d, p = random.Random(seed), [], date(2000, 1, 3), start
    while len(out) < n:
        if d.weekday() < 5:
            p *= 1 + rng.gauss(0, 0.006)
            out.append((d, p))
        d += timedelta(days=1)
    return out


def setting(**kw):
    base = {k: "" for k in ("id", "family", "fast", "slow", "rebalance", "entry_n", "exit_n", "lookback", "hold", "ma_n",
                            "z_entry", "max_hold", "stop_mult")}
    base.update({k: str(v) for k, v in kw.items()})
    return base


ALL = [setting(id="a", family="A1_MA_CROSS", fast=5, slow=50, rebalance="daily", stop_mult=3),
       setting(id="b", family="A2_DONCHIAN", entry_n=20, exit_n=10, rebalance="daily", stop_mult="none"),
       setting(id="c", family="A3_TSMOM", lookback=60, hold=5, stop_mult=5),
       setting(id="d", family="B1_ZSCORE_MR", ma_n=10, z_entry=1.5, max_hold=5, rebalance="daily", stop_mult=3)]


def test_fill_is_next_day_and_no_lookahead():
    ser = synth()
    ind = fx.Ind(ser)
    dates = [d for d, _ in ser]
    for s in ALL:
        tr = fx.run_setting(s, ind, "EURUSD", dates[300], dates[-1])
        assert tr, s["family"]
        for pair, dr, d0, p0, d1, p1, why in tr:
            i0 = dates.index(d0)
            assert ser[i0][1] == p0 and i0 >= 300                     # fills on/after the period start (signal was the day before)
            assert ser[dates.index(d1)][1] == p1 and d1 > d0          # exit filled at that day's rate, after entry
        # changing prices from day T on must not change any trade that exited before T
        T = dates[900]
        ser2 = [(d, p * (1.5 if d >= T else 1.0)) for d, p in ser]
        tr2 = fx.run_setting(s, fx.Ind(ser2), "EURUSD", dates[300], dates[-1])
        early = [t for t in tr if t[4] < T]
        assert early == [t for t in tr2 if t[4] < T][:len(early)], s["family"]


def test_costs_and_swaps():
    # EURUSD long Tue -> Wed: 1 swap charge (Tue night); spread 1.0 + slip 0.6 + commission 1.4 pips + swap 0.07 pip
    c = fx.trade_cost_usd("EURUSD", 1, date(2024, 1, 2), date(2024, 1, 3), 1.10)
    assert abs(c - (1.0 + 0.6 + 1.4 + 0.07) * 0.10) < 1e-9
    # Wed night counts x3; AUDUSD long has a positive swap -> credit counted as 0
    assert fx.swap_charges(date(2024, 1, 3), date(2024, 1, 4)) == 3
    assert abs(fx.trade_cost_usd("AUDUSD", 1, date(2024, 1, 3), date(2024, 1, 4), 0.65) - 3.2 * 0.10) < 1e-9
    # AUDUSD short pays 14.8 pts per charge -> 3 charges = 4.44 pips
    assert abs(fx.trade_cost_usd("AUDUSD", -1, date(2024, 1, 3), date(2024, 1, 4), 0.65) - (3.2 + 4.44) * 0.10) < 1e-9


def test_twin_z_matches_monte_carlo():
    ser = synth(seed=9)
    tr = fx.run_setting(ALL[0], fx.Ind(ser), "EURUSD", ser[300][0], ser[-1][0])
    m, _ = fx.evaluate(tr)
    rng = random.Random(1)
    sims = []
    for _ in range(3000):
        flipped = [(p, dr * rng.choice((-1, 1)), d0, p0, d1, p1, w) for p, dr, d0, p0, d1, p1, w in tr]
        sims.append(fx.evaluate(flipped)[0]["net_usd"])
    p_mc = sum(1 for v in sims if v >= m["net_usd"]) / len(sims)
    assert abs(p_mc - m["twin_p"]) < 0.06, (p_mc, m["twin_p"])
