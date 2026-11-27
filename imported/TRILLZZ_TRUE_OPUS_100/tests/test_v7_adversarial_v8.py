"""Adversarial tests of engine v7 (unchanged) and the engine v8 risk-policy layer.

PASS tests on v7 confirm properties v7 already has. strict-xfail tests on v7 are newly found v7 limitations; they must
keep failing (v7 is preserved, not edited). Each has a v8 counterpart that must pass. Hand calculations in comments.
Synthetic cost model C: spread 1.0 pip, entry slip 0.1, stop slip 0.3, commission $0.07 per 0.01 lot, no rollover
multiplier, no recorded spreads unless stated.
"""
import os
import random
import sys
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from fxlab.data import Bars
from fxlab.engine import Signal, CostModel
from fxlab import engine_v4 as E4, engine_v7 as E7, engine_v8 as E8
from fxlab.engine_v7 import Intent, RiskPolicy, run_portfolio, equity_curve

SYMS = {"AUDUSD": 0.65000, "EURUSD": 1.10000, "GBPUSD": 1.27000, "NZDUSD": 0.60000}
C = CostModel("T", {s: 1.0 for s in SYMS}, rollover_mult=1.0, use_recorded_max=False, entry_slip_pips=0.1,
              stop_slip_pips=0.3, commission_usd_rt=0.07)
CR = CostModel("TR", {s: 1.0 for s in SYMS}, rollover_mult=1.0, use_recorded_max=True, entry_slip_pips=0.1,
               stop_slip_pips=0.3, commission_usd_rt=0.07)
Z = CostModel("Z", {s: 0.0 for s in SYMS}, rollover_mult=1.0, use_recorded_max=False, entry_slip_pips=0.0,
              stop_slip_pips=0.0, commission_usd_rt=0.0)
T0 = datetime(2024, 3, 20, 1, 0)
Q = timedelta(minutes=15)


def market(n=40, drift=None, syms=None):
    data = {}
    for s, p0 in (syms or SYMS).items():
        b = Bars(s)
        for k in range(n):
            p = p0 + (drift or {}).get(s, 0.0) * k * 0.0001
            t = T0 + k * Q
            b.ts.append(t); b.ts_str.append(t.strftime("%Y.%m.%d %H:%M:%S"))
            b.o.append(p); b.h.append(p + 0.00002); b.l.append(p - 0.00002); b.c.append(p); b.tv.append(100); b.spr_pts.append(0)
        b.n = len(b.ts)
        data[s] = b
    return E4.PreparedV4(data)


def ind(sid, sym, k, side="BUY", stop=40, tgt=80, hold=8, lots=0.01):
    return Intent(sid, f"{sym}@{k}", "INDEPENDENT", Signal(sym, k, side, stop, tgt, hold), lots, None)


def bsk(sid, bid, syms, k=0, stop=40, hold=8, stops=None):
    return [Intent(sid, bid, "ALL_OR_NONE", Signal(s, k, "BUY", (stops or {}).get(s, stop), 80, hold), 0.01, None) for s in syms]


def pol7(cap):
    p = RiskPolicy(); p.notional_cap_usd = cap
    return p


def live7(outs):
    return sorted((o.intent.strategy_id, o.intent.signal.symbol, o.intent.signal.i) for o in outs
                  if o.status in ("CLOSED", "OPEN_AT_DATA_END", "UNRESOLVED_EVENT_QUOTE"))


def live8(outs):
    return sorted((o["intent"].strategy_id, o["intent"].signal.symbol, o["intent"].signal.i) for o in outs if o["status"] in E8.LIVE)


def P8(cap=1000.0, **kw):
    return E8.RiskPolicyV8("T", cap, **kw)


# ===================== engine v7: properties that hold (PASS) =====================
def test_v7_two_strategies_same_time_baskets_never_partial():
    # A: AUD+NZD basket ($650+$600=$1,250); B: AUD single ($650). Cap $1,000: total $1,900 -> reject ALL, no partial basket.
    p = market()
    ints = bsk("A", "B1", ["AUDUSD", "NZDUSD"]) + [ind("B", "AUDUSD", 0)]
    assert live7(run_portfolio(p, ints, C, pol7(1000))) == []
    # Cap $2,000: everything fits together -> all three legs admitted.
    assert len(live7(run_portfolio(p, ints, C, pol7(2000)))) == 3


def test_v7_same_basket_id_in_two_strategies_is_not_merged():
    # A:"B1"={AUD,NZD} $1,250 ; B:"B1"={EUR} $1,100 ; cap $2,000 -> conflict. If merged, reason would be BASKET_NOTIONAL_CAP.
    p = market()
    ints = bsk("A", "B1", ["AUDUSD", "NZDUSD"]) + bsk("B", "B1", ["EURUSD"])
    rs = {(o.intent.strategy_id, o.intent.signal.symbol): o.reason for o in run_portfolio(p, ints, C, pol7(2000))}
    assert rs == {("A", "AUDUSD"): "REJECTED_BASKET_CAPACITY_CONFLICT", ("A", "NZDUSD"): "REJECTED_BASKET_CAPACITY_CONFLICT",
                  ("B", "EURUSD"): "REJECTED_SIMULTANEOUS_CAPACITY_CONFLICT"}


def test_v7_leg_order_cannot_create_a_new_strategy():
    # GBP leg stop 130: risk = 0.1*(130+1+0.1+0.3+5)+0.07 = $13.72 > $12.50 -> the WHOLE basket is rejected for any leg order.
    p = market()
    legs = bsk("A", "B1", sorted(SYMS), stops={"GBPUSD": 130})
    for seed in range(6):
        s = legs[:]; random.Random(seed).shuffle(s)
        outs = run_portfolio(p, s, C, pol7(100000))
        assert live7(outs) == [] and {o.reason for o in outs} == {"REJECTED_BASKET_CASH_RISK"}


def test_v7_costs_alone_can_push_a_trade_over_budget():
    # stop 119: stop-only $11.90 (v6 view, passes); v7 full = 0.1*(119+1+0.1+0.3+5)+0.07 = $12.61 > $12.50 -> rejected.
    # zero-cost model: 0.1*(119+5) = $12.40 -> admitted. So spread/slippage/commission are inside the admission test.
    p = market()
    assert run_portfolio(p, [ind("A", "AUDUSD", 0, stop=119)], C, pol7(100000))[0].reason == "REJECTED_CASH_RISK"
    assert run_portfolio(p, [ind("A", "AUDUSD", 0, stop=119)], Z, pol7(100000))[0].status in ("CLOSED", "OPEN_AT_DATA_END")


def test_v7_open_at_data_end_stays_unrealised_and_keeps_capacity():
    # AUD BUY held past data end occupies $650; a second AUD at k=10 ($650) would make $1,300 > $1,000 -> rejected.
    p = market(n=20, drift={"AUDUSD": 1.0})
    outs = run_portfolio(p, [ind("A", "AUDUSD", 0, stop=40, tgt=400, hold=100), ind("A", "AUDUSD", 10, hold=100)], C, pol7(1000))
    assert [o.status for o in outs] == ["OPEN_AT_DATA_END", "REJECTED"] and outs[1].reason == "REJECTED_NOTIONAL_CAP"
    curve, s = equity_curve(p, outs, C)
    assert s["realised_usd"] == 0.0 and s["unrealised_usd"] > 0


def test_v7_concurrent_strategies_share_one_book():
    # A: AUD at k=0 (hold 20) uses $650; B: NZD at k=3 needs $600 -> $1,250 > $1,000 -> B rejected.
    p = market()
    outs = run_portfolio(p, [ind("A", "AUDUSD", 0, hold=20), ind("B", "NZDUSD", 3)], C, pol7(1000))
    assert outs[1].status == "REJECTED" and outs[1].reason == "REJECTED_NOTIONAL_CAP"


def test_stop_is_not_a_loss_guarantee_gap_through_stop():
    # BUY AUD stop 10. Entry ask = 0.65000+1.0+0.1 pips = 0.65011. Bar 3 gaps to 0.64800 (21.1 pips below entry).
    # Admission risk = 0.1*(10+1+0.1+0.3+5)+0.07 = $1.71 ; actual loss ~ 21.1+ pips = $2.1+ > $1.71.
    p = market()
    b = p.data["AUDUSD"]
    for k in range(3, b.n):
        b.o[k] = b.c[k] = 0.64800; b.h[k] = 0.64802; b.l[k] = 0.64798
    o7 = run_portfolio(p, [ind("A", "AUDUSD", 0, stop=10, hold=20)], C, pol7(1000))[0]
    assert o7.status == "CLOSED" and -o7.result.realised_usd > o7.cash_risk_est
    o8, acct = E8.run(p, [ind("A", "AUDUSD", 0, stop=10, hold=20)], C, P8())
    assert -o8[0]["realised_usd"] > o8[0]["risk_usd"]


# ===================== engine v7: newly found limitations (strict xfail; v7 preserved) =====================
def _spread_case(cost_model, runner):
    out = []
    for fill_spread_pts in (0, 800):  # recorded spread on the FILL bar (k=1): 0 or 80 pips; unknown at the decision
        p = market()
        p.data["AUDUSD"].spr_pts[1] = fill_spread_pts
        out.append(runner(p))
    return out


@pytest.mark.xfail(strict=True, reason="v7 LIMITATION: admission cash-risk uses the fill bar's recorded spread (look-ahead)")
def test_v7_admission_does_not_depend_on_unseen_fill_bar_spread():
    # stop 40: causal risk 0.1*(40+1+0.4+5)+0.07 = $4.71 ; with the fill bar's 80-pip spread v7 computes $12.61 -> rejects.
    st = _spread_case(CR, lambda p: run_portfolio(p, [ind("A", "AUDUSD", 0, stop=40)], CR, pol7(1000))[0].status == "REJECTED")
    assert st[0] == st[1]


def test_v8_admission_is_causal():
    st = _spread_case(CR, lambda p: E8.run(p, [ind("A", "AUDUSD", 0, stop=40)], CR, P8())[0][0]["status"] == "REJECTED")
    assert st == [False, False]


@pytest.mark.xfail(strict=True, reason="v7 LIMITATION: P&L is booked at 0.01 lot whatever the intent's lot size")
def test_v7_lot_size_scales_pnl():
    p = market(drift={"AUDUSD": 1.0})
    r1 = run_portfolio(p, [ind("A", "AUDUSD", 0, lots=0.01)], C, pol7(5000))[0].result.realised_usd
    r2 = run_portfolio(p, [ind("A", "AUDUSD", 0, lots=0.02)], C, pol7(5000))[0].result.realised_usd
    assert abs(r2 - 2 * r1) < 1e-9


def test_v8_lot_size_scales_pnl():
    # AUD +1 pip/bar, BUY, time exit after 8 slots. 0.02 lot P&L must be exactly 2x the 0.01-lot P&L (commission too).
    p = market(drift={"AUDUSD": 1.0})
    r1 = E8.run(p, [ind("A", "AUDUSD", 0, lots=0.01)], C, P8(5000))[0][0]["realised_usd"]
    r2 = E8.run(p, [ind("A", "AUDUSD", 0, lots=0.02)], C, P8(5000))[0][0]["realised_usd"]
    assert r1 > 0 and abs(r2 - 2 * r1) < 1e-9


def _dip_market():
    # AUD flat at 0.65000 except bar 3, whose LOW dips 60 pips and recovers to close at 0.65000.
    p = market()
    p.data["AUDUSD"].l[3] = 0.64400
    return p


@pytest.mark.xfail(strict=True, reason="v7 LIMITATION: equity is marked at bar closes only; intrabar floating loss unseen")
def test_v7_intrabar_floating_loss_is_measured():
    p = _dip_market()
    outs = run_portfolio(p, [ind("A", "AUDUSD", 0, stop=100, hold=8)], C, pol7(1000))
    assert equity_curve(p, outs, C)[1]["max_daily_loss_usd"] > 5.0   # true floating low ~ -$6.1


def test_v8_intrabar_floating_loss_is_measured():
    # entry 0.65011 ; bar-3 low 0.64400 -> -61.1 pips = -$6.11 - $0.07 = -$6.18 at the extreme.
    p = _dip_market()
    o, a = E8.run(p, [ind("A", "AUDUSD", 0, stop=100, hold=8)], C, P8())
    assert abs(a["max_daily_loss_extreme_usd"] - 6.18) < 1e-6 and a["max_daily_loss_close_usd"] < 1.0


# ===================== engine v8: risk-policy layer =====================
def test_v8_daily_stop_on_floating_equity_liquidates_and_halts_until_next_day():
    # 1.00 lot ($10/pip) AUD BUY into a -1 pip/bar fall, stop 500 (not hit). Relaxed per-trade/agg caps so the DAILY stop is
    # the only active control. Extreme mark at bar k ~ (0.7-k) pips*$10 - $7 -> crosses -$50 around k=5 -> liquidation.
    # Same-day signal at k=20 rejected (halt); next broker day (k>=92 is 2024-03-21) admitted.
    p = market(n=110, drift={"AUDUSD": -1.0})
    pol = P8(1e7, risk_budget_usd=1e6, agg_stop_risk_cap_usd=1e6, overall_dd_stop_usd=1e6, margin_util_limit=10.0,
             headroom_check=False)   # mechanism test: admission headroom off so a floating breach can occur
    ints = [ind("A", "AUDUSD", 0, stop=500, tgt=500, hold=300, lots=1.0), ind("A", "NZDUSD", 20, hold=4), ind("A", "NZDUSD", 94, hold=4)]
    o, a = E8.run(p, ints, C, pol)
    assert o[0]["status"] == "LIQUIDATED_DAILY_STOP" and o[0]["realised_usd"] <= -50.0
    assert o[1]["reason"] == "REJECTED_DAILY_STOP_HALT" and o[2]["status"] == "CLOSED"
    assert len(a["halts"]) == 1 and a["halts"][0]["liquidation_pnl_usd"] < -50.0   # overshoot: the stop is not a guarantee


def test_v8_overall_stop_is_permanent():
    p = market(n=110, drift={"AUDUSD": -1.0})
    pol = P8(1e7, risk_budget_usd=1e6, agg_stop_risk_cap_usd=1e6, daily_loss_stop_usd=1e6, overall_dd_stop_usd=150.0,
             margin_util_limit=10.0, headroom_check=False)
    ints = [ind("A", "AUDUSD", 0, stop=900, tgt=900, hold=300, lots=1.0), ind("A", "NZDUSD", 94, hold=4)]
    o, a = E8.run(p, ints, C, pol)
    assert o[0]["status"] == "LIQUIDATED_OVERALL_STOP" and o[1]["reason"] == "REJECTED_OVERALL_STOP_HALT"
    assert a["final_equity_marked"] <= 5000 - 150


def test_v8_aggregate_stop_risk_cap():
    # each: 0.1*(80+1+0.1+0.3+5)+0.07 = $8.71 ; two open = $17.42 <= $25 ; third -> $26.13 > $25 -> rejected.
    p = market()
    o, _ = E8.run(p, [ind("A", "AUDUSD", 0, stop=80, hold=30), ind("A", "NZDUSD", 1, stop=80, hold=30),
                      ind("A", "EURUSD", 2, stop=80, hold=30)], C, P8(100000))
    assert [x["status"] for x in o[:2]] == ["CLOSED", "CLOSED"] and o[2]["reason"] == "REJECTED_AGG_STOP_RISK_CAP"


def test_v8_four_leg_basket_all_or_none_order_and_label_invariant():
    # notional $650+$1,100+$1,270+$600 = $3,620 ; risk 4 x $4.71 = $18.84 <= $25. P0 -> whole basket rejected; P1 -> all 4.
    p = market()
    legs = bsk("A", "B1", sorted(SYMS))
    assert live8(E8.run(p, legs, C, P8(1000))[0]) == []
    ref = live8(E8.run(p, legs, C, P8(5000))[0])
    assert len(ref) == 4
    for seed in range(5):
        s = legs[:]; random.Random(seed).shuffle(s)
        assert live8(E8.run(p, s, C, P8(5000))[0]) == ref
    swapped = {"AUDUSD": 0.60000, "EURUSD": 1.10000, "GBPUSD": 1.27000, "NZDUSD": 0.65000}
    p2 = market(syms=swapped)
    assert len(live8(E8.run(p2, bsk("A", "B1", sorted(SYMS)), C, P8(5000))[0])) == 4
    assert live8(E8.run(p2, bsk("A", "B1", sorted(SYMS)), C, P8(1000))[0]) == []


def test_v8_infeasible_unit_does_not_block_feasible_co_timed_unit():
    # P0: basket AUD+NZD ($1,250) cannot fit even alone -> rejected for its own reason; the $650 single is then admitted.
    p = market()
    o, _ = E8.run(p, bsk("A", "B1", ["AUDUSD", "NZDUSD"]) + [ind("B", "AUDUSD", 0)], C, P8(1000))
    assert [x["reason"] for x in o[:2]] == ["REJECTED_BASKET_NOTIONAL_CAP"] * 2 and o[2]["status"] == "CLOSED"


def test_v8_joint_conflict_rejects_all():
    # P0: two singles at the same time, $650 + $600 = $1,250 > $1,000; each fits alone -> both rejected, no tie-break.
    p = market()
    o, _ = E8.run(p, [ind("A", "AUDUSD", 0), ind("B", "NZDUSD", 0)], C, P8(1000))
    assert [x["reason"] for x in o] == ["REJECTED_NOTIONAL_CAP_CAPACITY_CONFLICT"] * 2


def test_v8_capacity_released_at_exit_bar_close():
    p = market()
    first = E8.run(p, [ind("A", "AUDUSD", 0, hold=4)], C, P8(1000))[0][0]
    k = first["path"].exit_i
    o, _ = E8.run(p, [ind("A", "AUDUSD", 0, hold=4), ind("A", "AUDUSD", k, hold=4)], C, P8(1000))
    assert o[1]["status"] == "CLOSED"
    o, _ = E8.run(p, [ind("A", "AUDUSD", 0, hold=4), ind("A", "AUDUSD", k - 1, hold=4)], C, P8(1000))
    assert o[1]["reason"] == "REJECTED_NOTIONAL_CAP"


def test_v8_margin_and_notional_reported_separately():
    p = market()
    o, _ = E8.run(p, [ind("A", "GBPUSD", 0)], C, P8(5000, leverage=100.0))
    assert abs(o[0]["notional_usd"] - 1270.0) < 1e-6 and abs(o[0]["margin_usd"] - 12.70) < 1e-6 and abs(o[0]["risk_usd"] - 4.71) < 1e-9


def test_v8_risk_budget_sizing_and_open_position_unrealised():
    # RISK_BUDGET: per-0.01 risk $4.71 -> m = floor(12.50/4.71) = 2 -> 0.02 lot ; held past data end -> unrealised only.
    p = market(n=20, drift={"AUDUSD": 1.0})
    o, a = E8.run(p, [ind("A", "AUDUSD", 0, stop=40, tgt=400, hold=100)], C, P8(5000, sizing="RISK_BUDGET"))
    assert o[0]["m"] == 2 and o[0]["status"] == "OPEN_AT_DATA_END" and o[0]["realised_usd"] is None
    assert a["realised_usd"] == 0.0 and abs(a["unrealised_usd"] - 2 * 1.62) < 1e-9


def test_v8_registered_policy_headroom_blocks_risk_above_daily_stop():
    # 1.00 lot, stop 40: risk = 100 x $4.71 = $471 > $12.50 -> per-trade rejection; with a relaxed per-trade budget the
    # $25 aggregate cap / $50 headroom still rejects it. Floating breaches then need a gap.
    p = market()
    o, _ = E8.run(p, [ind("A", "AUDUSD", 0, stop=40, lots=1.0)], C, P8(1e7, margin_util_limit=10.0))
    assert o[0]["reason"] == "REJECTED_CASH_RISK"
    o, _ = E8.run(p, [ind("A", "AUDUSD", 0, stop=40, lots=1.0)], C, P8(1e7, risk_budget_usd=1e6, margin_util_limit=10.0))
    assert o[0]["reason"] == "REJECTED_AGG_STOP_RISK_CAP"


def test_v8_realised_gap_loss_halts_the_day_with_default_policy():
    # 0.05 lot ($0.50/pip), stop 15: risk = 5 x (0.1*(15+6.4)+0.07) = $11.05 (<= $12.50, $25, $50 headroom) -> admitted.
    # Bar 3 gaps 110 pips below: realised ~ -$55.9 although admitted risk was $11.05. Day halted; later same-day signal rejected.
    p = market(n=60)
    b = p.data["AUDUSD"]
    for k in range(3, b.n):
        b.o[k] = b.c[k] = 0.63900; b.h[k] = 0.63902; b.l[k] = 0.63898
    o, a = E8.run(p, [ind("A", "AUDUSD", 0, stop=15, hold=20, lots=0.05), ind("B", "NZDUSD", 10)], C, P8(5000))
    assert o[0]["status"] == "CLOSED" and o[0]["realised_usd"] < -50 and abs(o[0]["risk_usd"] - 11.05) < 1e-9
    assert o[1]["reason"] == "REJECTED_DAILY_STOP_HALT" and a["halts"][0]["type"] == "HALT_DAILY_STOP_NO_OPEN_POSITIONS"
