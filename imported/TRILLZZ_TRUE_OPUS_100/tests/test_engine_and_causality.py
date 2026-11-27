"""Engine correctness on synthetic bars + no-lookahead truncation test for every implemented strategy.

Run: python -m pytest -q tests   (pytest is installed; no other dependencies)
"""
import copy
import importlib
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from fxlab.data import Bars, load_all
from fxlab.engine import Signal, CostModel, simulate_one, accept_non_overlapping
from fxlab.strategies.common import Context

FLAT = CostModel("T", {"EURUSD": 1.0}, rollover_mult=1.0, use_recorded_max=False, entry_slip_pips=0.0,
                 stop_slip_pips=0.0, commission_usd_rt=0.0)


def synth(rows, start=datetime(2023, 3, 1, 10, 0)):
    b = Bars("EURUSD")
    for k, (o, h, l, c) in enumerate(rows):
        t = start + timedelta(minutes=15 * k)
        b.ts.append(t); b.ts_str.append(t.strftime("%Y.%m.%d %H:%M:%S"))
        b.o.append(o); b.h.append(h); b.l.append(l); b.c.append(c); b.tv.append(1); b.spr_pts.append(0)
    b.n = len(rows)
    return b


def test_fill_is_next_bar_open_and_buy_pays_spread():
    b = synth([(1.1000, 1.1005, 1.0995, 1.1000), (1.1010, 1.1012, 1.1008, 1.1010), (1.1010, 1.1011, 1.1009, 1.1010)])
    t = simulate_one(b, Signal("EURUSD", 0, "BUY", 50, 50, 2), FLAT, "X")
    assert t.entry_i == 1 and abs(t.entry - (1.1010 + 0.0001)) < 1e-12  # ask = bid open of NEXT bar + 1 pip
    assert t.reason == "TIME" and t.exit_i == 2 and abs(t.pnl_pips - (-1.0)) < 1e-6


def test_same_bar_stop_and_target_assumes_stop():
    b = synth([(1.1, 1.1, 1.1, 1.1), (1.1000, 1.1030, 1.0970, 1.1000)])
    t = simulate_one(b, Signal("EURUSD", 0, "BUY", 10, 10, 4), FLAT, "X")
    assert t.reason == "STOP" and t.pnl_pips < 0


def test_sell_exits_on_ask_and_gap_through_stop():
    b = synth([(1.1, 1.1, 1.1, 1.1), (1.1000, 1.1002, 1.0998, 1.1000), (1.1050, 1.1055, 1.1045, 1.1050)])
    t = simulate_one(b, Signal("EURUSD", 0, "SELL", 10, 20, 4), FLAT, "X")
    assert t.reason == "STOP_GAP" and abs(t.exit - (1.1050 + 0.0001)) < 1e-12  # ask open after gap


def test_no_overlap_per_symbol():
    rows = [(1.1, 1.1001, 1.0999, 1.1)] * 20
    b = synth(rows)
    sigs = [Signal("EURUSD", 0, "BUY", 50, 50, 5), Signal("EURUSD", 2, "BUY", 50, 50, 5),
            Signal("EURUSD", 6, "BUY", 50, 50, 5)]
    acc, tr = accept_non_overlapping({"EURUSD": b}, sigs, FLAT, "X")
    assert [s.i for s in acc] == [0, 6]  # second overlaps first trade (exit bar 5)


def _truncate(data, cutoff):
    out = {}
    for s, b in data.items():
        nb = copy.copy(b)
        k = sum(1 for t in b.ts if t < cutoff)
        for f in ("ts", "ts_str", "o", "h", "l", "c", "tv", "spr_pts"):
            setattr(nb, f, getattr(b, f)[:k])
        nb.n = k
        out[s] = nb
    return out


STRATS = ["s001_tsmom", "s002_intraday_momentum", "s003_fix_reversal", "s005_asian_range_breakout",
          "s006_asian_reversion", "s007_aud_nzd_relative_value", "s008_xs_momentum",
          "s009_home_hours_segmentation", "s010_round_number_rejection"]


def test_no_lookahead_truncation():
    """Signals generated with data ending at a cutoff must equal full-data signals before the cutoff.

    Any dependence on bars after the signal bar would break this equality.
    """
    full = load_all()
    cutoff = datetime(2024, 6, 12, 13, 7)  # mid-week, mid-session, deliberately not on a bar boundary
    ctx_full, ctx_cut = Context(full), Context(_truncate(full, cutoff))
    last_ok = cutoff - timedelta(minutes=30)  # signal bar must be complete and have a next bar for the fill
    for m in STRATS + [x for x in os.environ.get("EXTRA_STRATS", "").split(",") if x]:
        mod = importlib.import_module(f"fxlab.strategies.{m}")
        for p in [mod.PARAMS] + mod.VARIANTS:
            a = [(g.symbol, ctx_full.data[g.symbol].ts[g.i], g.side, g.stop_pips, g.target_pips, g.max_hold)
                 for g in mod.generate(ctx_full, p) if ctx_full.data[g.symbol].ts[g.i] < last_ok]
            c = [(g.symbol, ctx_cut.data[g.symbol].ts[g.i], g.side, g.stop_pips, g.target_pips, g.max_hold)
                 for g in mod.generate(ctx_cut, p) if ctx_cut.data[g.symbol].ts[g.i] < last_ok]
            assert sorted(a) == sorted(c), f"lookahead suspected in {m} {p}"
