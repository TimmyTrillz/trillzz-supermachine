"""Structural no-look-ahead and cost checks for hunt H1 (no real prices)."""
import os
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import hunt_h1 as h


def test_signal_ends_before_trade_starts():
    assert len(h.STRATS) == 12 and len({s[0] for s in h.STRATS}) == 12
    for sid, name, sig, (ta, tb, nxt), legs, mult in h.STRATS:
        assert ta < tb, sid
        if sig[0] == "intra":
            assert not nxt and sig[2] < sig[3] <= ta, sid          # signal window closes at/before entry
        else:
            assert nxt, sid                                         # daily close signal -> next day only


def test_future_prices_do_not_change_trades():
    def mk(seed_shift):
        data = {}
        for sym in ["XAUUSD", "EURUSD", "US500", "AUDUSD", "NZDUSD", "USDJPY", "USDCHF", "USDCAD", "GBPUSD"]:
            dd, d, p = {}, date(2015, 1, 5), 100.0 + len(sym)
            for i in range(60):
                while d.weekday() > 4:
                    d += timedelta(days=1)
                v = {t: p + ((i * 7 + k * 3) % 11 - 5) * 0.1 for k, t in enumerate(h.TIMES)}
                v["_close"] = p + (i % 5 - 2) * 0.2
                if d >= date(2015, 2, 16):
                    v = {k: x * seed_shift for k, x in v.items()}   # perturb only the future
                dd[d] = v
                d += timedelta(days=1)
            data[sym] = dd
        return data
    a, b = mk(1.0), mk(1.5)
    cut = date(2015, 2, 16)
    for s in h.STRATS:
        ta = [t for t in h.run_strategy(s, a) if t[0] < cut]
        tb = [t for t in h.run_strategy(s, b) if t[0] < cut]
        assert ta == tb, s[0]


def test_costs():
    g, c = h.leg_pnl("XAUUSD", 1, 2000.0, 2001.0, "decide")
    assert g == 1.0 and c == 0.35
    g, c = h.leg_pnl("EURUSD", -1, 1.1000, 1.0990, "decide")
    assert abs(g - 1.0) < 1e-9 and abs(c - (0.75 * 0.10 + 0.14)) < 1e-12
    g, c = h.leg_pnl("USDJPY", 1, 150.0, 150.1, "decide")
    assert abs(g - 1000 * 0.1 / 150.1) < 1e-9 and abs(c - (0.75 * 10 / 150.1 + 0.14)) < 1e-12
