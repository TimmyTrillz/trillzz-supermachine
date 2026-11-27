"""Portfolio-integrity tests: engine v7 must pass; the same properties on engine v6 are recorded as strict xfail
(known, preserved failures: they must keep failing, which proves the v6 defect is real and still documented).
Hand-calculated expectations in comments.
"""
import os
import random
import sys
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from fxlab.data import Bars
from fxlab.engine import Signal, CostModel
from fxlab import engine_v4 as E4, engine_v6 as E6, engine_v7 as E7
from fxlab.engine_v7 import Intent, RiskPolicy, run_portfolio, equity_curve, currency_exposure, cash_risk, lot_ok

SYMS = {"AUDUSD": 0.65000, "EURUSD": 1.10000, "GBPUSD": 1.27000, "NZDUSD": 0.60000}
C = CostModel("T", {s: 1.0 for s in SYMS}, rollover_mult=1.0, use_recorded_max=False, entry_slip_pips=0.1,
              stop_slip_pips=0.3, commission_usd_rt=0.07)
T0 = datetime(2024, 3, 20, 1, 0)
Q = timedelta(minutes=15)


def market(n=40, drift=None, drop=None):
    """Four synthetic pairs, flat unless drift[sym] (pips per bar) given; drop = {sym: set(k)} missing bars."""
    data = {}
    for s, p0 in SYMS.items():
        b = Bars(s)
        for k in range(n):
            if drop and k in drop.get(s, ()):
                continue
            p = p0 + (drift or {}).get(s, 0.0) * k * 0.0001
            t = T0 + k * Q
            b.ts.append(t); b.ts_str.append(t.strftime("%Y.%m.%d %H:%M:%S"))
            b.o.append(p); b.h.append(p + 0.00002); b.l.append(p - 0.00002); b.c.append(p); b.tv.append(100); b.spr_pts.append(0)
        b.n = len(b.ts)
        data[s] = b
    return E4.PreparedV4(data)


def basket(p, k=0, hold=8, stop=40):
    return [Intent("SB", "B1", "ALL_OR_NONE", Signal(s, k, "BUY", stop, 80, hold), 0.01, None) for s in sorted(SYMS)]


def admitted(outs):
    return sorted((o.intent.signal.symbol, o.intent.signal.i) for o in outs if o.status in ("CLOSED", "OPEN_AT_DATA_END"))


# ---------- 1. basket integrity ----------
def test_v7_four_leg_basket_rejected_whole_under_1000_cap():
    # notional at decision: 650 + 1100 + 1270 + 600 = $3,620 > $1,000 -> the WHOLE basket is rejected, nothing admitted
    p = market()
    outs = run_portfolio(p, basket(p), C)
    assert admitted(outs) == [] and {o.reason for o in outs} == {"REJECTED_BASKET_NOTIONAL_CAP"}


@pytest.mark.xfail(strict=True, reason="KNOWN v6 DEFECT: four-leg basket silently becomes AUDUSD-only")
def test_v6_four_leg_basket_rejected_whole_under_1000_cap():
    p = market()
    res, rej = E6.run(p, [it.signal for it in basket(p)], C, "SB", guard=E6.AccountGuard())
    assert [r.symbol for r in res] == []   # v6 actually admits ['AUDUSD']


# ---------- 2. order invariance ----------
def _shuffled_runs(p, intents, runner):
    base = runner(intents)
    for seed in range(5):
        s = intents[:]; random.Random(seed).shuffle(s)
        if runner(s) != base:
            return False
    return True


def test_v7_allocation_invariant_to_symbol_labels():
    global SYMS
    p = market()
    a1 = sorted(round(o.result.entry, 2) for o in run_portfolio(p, basket(p), C) if o.status in ("CLOSED", "OPEN_AT_DATA_END"))
    saved = SYMS
    try:
        SYMS = {"AUDUSD": 0.60000, "EURUSD": 1.10000, "GBPUSD": 1.27000, "NZDUSD": 0.65000}
        p2 = market()
        a2 = sorted(round(o.result.entry, 2) for o in run_portfolio(p2, basket(p2), C) if o.status in ("CLOSED", "OPEN_AT_DATA_END"))
    finally:
        SYMS = saved
    assert a1 == a2 == []


def test_v7_order_invariance_basket_and_independent():
    p = market()
    ints = basket(p) + [Intent("SI", f"x{k}", "INDEPENDENT", Signal("AUDUSD", k, "SELL", 40, 40, 4), 0.01, None) for k in (10, 20)]
    assert _shuffled_runs(p, ints, lambda x: admitted(run_portfolio(p, x, C)))


@pytest.mark.xfail(strict=True, reason="KNOWN v6 DEFECT: allocation depends on symbol names (alphabetical tie-break)")
def test_v6_allocation_invariant_to_symbol_labels():
    # Relabel the pairs so NZDUSD would sort first: an order-invariant, label-free rule would give the same COUNT and
    # same economic exposure. v6 admits whichever leg sorts first, so the admitted currency changes with labels.
    global SYMS
    p = market()
    res, _ = E6.run(p, [it.signal for it in basket(p)], C, "SB", guard=E6.AccountGuard())
    price_admitted = sorted(round(r.entry, 2) for r in res)          # v6: the 0.65-priced pair (named AUDUSD)
    saved = SYMS
    try:  # swap labels: the 0.60-priced pair is now called AUDUSD and the 0.65-priced pair NZDUSD
        SYMS = {"AUDUSD": 0.60000, "EURUSD": 1.10000, "GBPUSD": 1.27000, "NZDUSD": 0.65000}
        p2 = market()
        res2, _ = E6.run(p2, [it.signal for it in basket(p2)], C, "SB", guard=E6.AccountGuard())
        price_admitted2 = sorted(round(r.entry, 2) for r in res2)
    finally:
        SYMS = saved
    assert price_admitted == price_admitted2   # fails on v6: [0.65] vs [0.6] -> economic position depends on labels


# ---------- 3. independent signals ----------
def test_v7_independent_signals_execute_independently():
    # two AUDUSD-like trades at different times, each $650 < $1,000 and risk (40+1+0.1+0.3+5)x$0.10+$0.07 = $4.71 -> both admitted
    p = market()
    ints = [Intent("SI", "a", "INDEPENDENT", Signal("AUDUSD", 0, "BUY", 40, 40, 4), 0.01, None),
            Intent("SI", "b", "INDEPENDENT", Signal("AUDUSD", 10, "BUY", 40, 40, 4), 0.01, None)]
    assert admitted(run_portfolio(p, ints, C)) == [("AUDUSD", 0), ("AUDUSD", 10)]


def test_v7_simultaneous_conflict_rejects_all_deterministically():
    # AUD $650 + NZD $600 at the same decision time = $1,250 > $1,000; under REJECT_ALL_ON_CONFLICT both are rejected
    p = market()
    ints = [Intent("SI", "a", "INDEPENDENT", Signal("AUDUSD", 0, "BUY", 40, 40, 4), 0.01, None),
            Intent("SI", "n", "INDEPENDENT", Signal("NZDUSD", 0, "BUY", 40, 40, 4), 0.01, None)]
    outs = run_portfolio(p, ints, C)
    assert admitted(outs) == [] and {o.reason for o in outs} == {"REJECTED_SIMULTANEOUS_CAPACITY_CONFLICT"}
    assert admitted(run_portfolio(p, ints[::-1], C)) == []


def test_v7_priority_rule_is_order_invariant_and_documented():
    # PRIORITY_LOWEST_RISK: AUD stop 40 vs NZD stop 30 -> NZD has lower cash risk, admitted regardless of input order
    p = market()
    pol = RiskPolicy(); pol.allocation_rule = "PRIORITY_LOWEST_RISK"
    ints = [Intent("SI", "a", "INDEPENDENT", Signal("AUDUSD", 0, "BUY", 40, 40, 4), 0.01, None),
            Intent("SI", "n", "INDEPENDENT", Signal("NZDUSD", 0, "BUY", 30, 40, 4), 0.01, None)]
    assert admitted(run_portfolio(p, ints, C, pol)) == admitted(run_portfolio(p, ints[::-1], C, pol)) == [("NZDUSD", 0)]


# ---------- 4. lots and broker constraints ----------
def test_lot_constraints():
    pol = RiskPolicy()
    assert lot_ok(0.01, pol) and lot_ok(0.02, pol) and not lot_ok(0.005, pol) and not lot_ok(0.015, pol) and not lot_ok(101, pol)
    p = market()
    outs = run_portfolio(p, [Intent("SI", "a", "INDEPENDENT", Signal("AUDUSD", 0, "BUY", 40, 40, 4), 0.005, None)], C)
    assert outs[0].reason == "REJECTED_LOT_CONSTRAINT"


# ---------- 5. cash risk incl. costs and gaps ----------
def test_cash_risk_includes_costs_and_gap_allowance():
    p = market()
    pol = RiskPolicy()
    # stop 110: (110 + 1.0 spread + 0.1 + 0.3 + 5.0 gap) x $0.10 + $0.07 = $11.71 -> admitted (v6 stop-only: $11.00)
    ok = Intent("SI", "a", "INDEPENDENT", Signal("AUDUSD", 0, "BUY", 110, 40, 4), 0.01, None)
    assert abs(cash_risk(ok, p, C, pol) - 11.71) < 1e-9
    # stop 118: (118 + 6.4) x 0.10 + 0.07 = $12.51 > $12.50 -> rejected, although v6's stop-only $11.80 would admit it
    bad = Intent("SI", "b", "INDEPENDENT", Signal("AUDUSD", 0, "BUY", 118, 40, 4), 0.01, None)
    assert abs(cash_risk(bad, p, C, pol) - 12.51) < 1e-9
    assert run_portfolio(p, [bad], C)[0].reason == "REJECTED_CASH_RISK"
    res, rej = E6.run(p, [bad.signal], C, "SI", guard=E6.AccountGuard())
    assert len(res) == 1 and not rej          # v6 under-measured cash risk (documented difference)


def test_basket_leg_risk_failure_rejects_whole_basket():
    p = market()
    legs = [Intent("SB", "B", "ALL_OR_NONE", Signal("AUDUSD", 0, "BUY", 40, 40, 4), 0.01, None),
            Intent("SB", "B", "ALL_OR_NONE", Signal("NZDUSD", 0, "SELL", 130, 40, 4), 0.01, None)]  # NZD leg risk $13.71
    outs = run_portfolio(p, legs, C)
    assert admitted(outs) == [] and {o.reason for o in outs} == {"REJECTED_BASKET_CASH_RISK"}


# ---------- 6. unfilled / skipped / unresolved ----------
def test_basket_with_unfillable_leg_is_cancelled_entirely():
    # NZD bar k=1 (scheduled fill) missing -> NZD leg cannot fill (fail-closed) -> the 2-leg basket is cancelled
    p = market(drop={"NZDUSD": {1}})
    legs = [Intent("SB", "B", "ALL_OR_NONE", Signal("AUDUSD", 0, "BUY", 40, 40, 4), 0.01, None),
            Intent("SB", "B", "ALL_OR_NONE", Signal("NZDUSD", 0, "SELL", 40, 40, 4), 0.01, None)]
    p2 = market(drop={"NZDUSD": {1}})
    # notional 650 + 600 > 1000 would also block, so use a policy cap that fits both to isolate the fill rule
    pol = RiskPolicy(); pol.notional_cap_usd = 2000.0
    outs = run_portfolio(p2, legs, C, pol)
    assert admitted(outs) == [] and {o.reason for o in outs} == {"BASKET_FILL_INCOMPLETE"}


def test_rejected_orders_never_enter_equity_and_open_positions_do():
    # AUD BUY admitted at k=0, rising 1 pip/bar, held past data end (hold 100) -> OPEN_AT_DATA_END with unrealised P&L
    p = market(n=20, drift={"AUDUSD": 1.0})
    ints = [Intent("SI", "a", "INDEPENDENT", Signal("AUDUSD", 0, "BUY", 40, 400, 100), 0.01, None),
            Intent("SI", "e", "INDEPENDENT", Signal("EURUSD", 5, "BUY", 40, 40, 4), 0.01, None)]   # $1,100 -> rejected
    outs = run_portfolio(p, ints, C)
    st = {o.intent.signal.symbol: o.status for o in outs}
    assert st == {"AUDUSD": "OPEN_AT_DATA_END", "EURUSD": "REJECTED"}
    curve, s = equity_curve(p, outs, C)
    # entry ask = 0.65010 (k=1 open) + 1.0 spread + 0.1 slip = 0.65021; last close k=19 = 0.65190 -> +16.9 pips = $1.69 - $0.07
    assert abs(s["unrealised_usd"] - 1.62) < 1e-9 and s["realised_usd"] == 0.0 and abs(s["final_equity"] - 5001.62) < 1e-9


# ---------- 7. equity and drawdowns ----------
def test_equity_daily_and_max_drawdown_hand_calc():
    # SELL AUDUSD into a +1 pip/bar rise for 6 bars (k=1..6), time exit; day boundary not crossed.
    # entry bid 0.65010 - 0.1 slip = 0.65009 ; marks at ask (bid + 1.0 pip): bar k close = 0.65000 + k pips
    # mark_k = (0.65009 - (0.65000 + k*0.0001 + 0.0001)) / pip = -(k + 0.1) pips... minus $0.07 commission
    # final exit at close of bar 6 ask = 0.65070 -> pnl = -6.1 pips = -$0.61 - $0.07 = -$0.68 ; max DD = $0.68
    p = market(n=12, drift={"AUDUSD": 1.0})
    outs = run_portfolio(p, [Intent("SI", "a", "INDEPENDENT", Signal("AUDUSD", 0, "SELL", 100, 100, 6), 0.01, None)], C)
    curve, s = equity_curve(p, outs, C)
    assert abs(s["realised_usd"] + 0.68) < 1e-9 and abs(s["max_dd_usd"] - 0.68) < 1e-9 and abs(s["max_daily_loss_usd"] - 0.68) < 1e-9


def test_currency_concentration_report():
    # one AUD BUY (+$650 AUD, -$650 USD) -> max |net| AUD 650.0, USD 650.0
    p = market()
    outs = run_portfolio(p, [Intent("SI", "a", "INDEPENDENT", Signal("AUDUSD", 0, "BUY", 40, 40, 4), 0.01, None)], C)
    ex = currency_exposure(p, outs)
    assert abs(ex["AUD"] - 650.0) < 1e-6 and abs(ex["USD"] - 650.0) < 1e-6
