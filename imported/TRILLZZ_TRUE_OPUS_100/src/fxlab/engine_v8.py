"""Engine v8: risk-policy scenario layer (P0/P1/P2). Engines v1-v7 are preserved unchanged.

Trade paths come from engine v6 `simulate_one` (unchanged clock exits, causal fills, fail-closed entries, realised /
unrealised separation). v8 is a portfolio layer that adds, relative to v7 (see outputs/ENGINE_V7_ADVERSARIAL_TESTS.md):

  Q1  Scenario notional ceiling (P0 $1,000 / P1 $5,000 / P2 $10,000), all other protections identical.
  Q2  CAUSAL cash stop-risk at admission. v7 used the fill bar's recorded spread (bar i+1), which is not known at the
      decision (close of bar i). v8 uses the assumed spread for the scheduled fill slot (incl. rollover multiplier)
      and, when the cost model uses recorded spreads, the signal bar's recorded spread:
        risk = m x [$0.10 x (stop + spread_est + entry_slip + stop_slip + gap_allowance) + commission]   (m = lots/0.01)
  Q3  Lot scaling. v7 always booked 0.01-lot P&L whatever the intent's lot size. v8 scales every path by m.
  Q4  Aggregate simultaneous stop-risk cap ($25): sum of admitted positions' admission risk (no diversification credit,
      i.e. all positions treated as perfectly correlated; risk is not released as trades move into profit).
      Also capped by remaining daily-stop and overall-stop headroom (open risk + new risk <= remaining headroom), so
      under the registered policy a floating breach of a loss stop can only come from gaps or slippage beyond the
      modelled allowance. (headroom_check=False exists only so tests can exercise the liquidation mechanism.)
  Q5  Internal loss stops enforced on FLOATING equity, marked at every 15-minute bar both at the close and at the
      bar's adverse extreme (BUY: bid low; SELL: ask high). Daily stop $50 from the broker-day start equity:
      liquidate everything at the adverse extreme less stop slippage, no new entries until the next broker day.
      Overall stop $150 below the starting balance (static): liquidate everything, no new entries ever.
      Liquidation at the bar extreme is deliberately pessimistic, and the loss can exceed the stop: a stop is not a
      loss guarantee (gaps, slippage).
  Q6  Margin = notional / leverage (provisional 1:100; 1:30 sensitivity reported elsewhere). Admission also requires
      total margin <= margin_util_limit x equity (20%, FundedNext's published guidance, not a firm rule).
  Q7  Allocation (order- and label-invariant): units are grouped by decision time. (a) Per-leg checks (lot rules,
      per-trade cash risk, fillability); a failing leg rejects its whole ALL_OR_NONE basket. (b) Each surviving unit
      is checked ALONE against the current book; a unit that cannot fit even alone is rejected for its own reason.
      (c) If all remaining units fit together they are all admitted; otherwise all of them are rejected
      (REJECT_ALL_ON_CONFLICT). No ranking, no alphabetical tie-break.
  Q8  Capacity is released at the close of a position's exit bar (known at the decision taken at that close).
      v7 held it one extra slot; v8 is causal and exact.
  Q9  Sizing: FIXED_MIN (0.01 lot, the frozen research size) or RISK_BUDGET (largest multiple m of 0.01 with every
      leg's risk <= $12.50; the same m for all legs of a basket, preserving the registered equal weights).
"""
import math
from collections import defaultdict
from datetime import timedelta

from .data import PIP
from . import engine_v4 as E4, engine_v6 as E6
from .engine_v7 import Intent  # noqa: F401  (re-exported for callers)

ENGINE_VERSION = "v8.0"
SLOT = timedelta(minutes=15)
START_BALANCE = 5000.0
LIVE = ("CLOSED", "OPEN_AT_DATA_END", "UNRESOLVED_EVENT_QUOTE", "LIQUIDATED_DAILY_STOP", "LIQUIDATED_OVERALL_STOP")


class RiskPolicyV8:
    def __init__(self, name="P0", notional_cap_usd=1000.0, risk_budget_usd=12.50, agg_stop_risk_cap_usd=25.0,
                 daily_loss_stop_usd=50.0, overall_dd_stop_usd=150.0, min_lot=0.01, lot_step=0.01, max_lot=100.0,
                 gap_allowance_pips=5.0, leverage=100.0, margin_util_limit=0.20, sizing="FIXED_MIN",
                 start_balance=START_BALANCE, headroom_check=True):
        self.__dict__.update(locals()); del self.__dict__["self"]


SCENARIOS = {"P0": 1000.0, "P1": 5000.0, "P2": 10000.0}


def lot_ok(lots, pol):
    steps = round(lots / pol.lot_step, 9)
    return pol.min_lot - 1e-12 <= lots <= pol.max_lot + 1e-12 and abs(steps - round(steps)) < 1e-9


def causal_spread_pips(cost, b, i):
    """Spread estimate known at the close of signal bar i (Q2)."""
    s = cost.spread_pips[b.symbol]
    if (b.ts[i] + SLOT).hour in (23, 0):
        s *= cost.rollover_mult
    if cost.use_recorded_max:
        s = max(s, b.spr_pts[i] / 10.0)
    return s


def risk_per_001(sig, prep, cost, pol):
    b = prep.data[sig.symbol]
    return 0.10 * (sig.stop_pips + causal_spread_pips(cost, b, sig.i) + cost.entry_slip_pips + cost.stop_slip_pips
                   + pol.gap_allowance_pips) + cost.commission_usd_rt


def notional_per_001(sig, prep):
    return 1000.0 * prep.data[sig.symbol].c[sig.i]   # XXXUSD: units x decision-time close


def _mark(b, k, r, cost, m, extreme):
    if r.side == "BUY":
        px = b.l[k] if extreme else b.c[k]
        pips = (px - r.entry) / PIP
    else:
        px = (b.h[k] if extreme else b.c[k]) + cost.spread(b, k)
        pips = (r.entry - px) / PIP
    return pips * E4.USD_PER_PIP * m - cost.commission_usd_rt * m


def run(prep, intents, cost, pol, swap_pips_per_night=0.0):
    """Returns (outcomes, account). outcomes: list of dicts, one per intent."""
    paths = {id(it): E6.simulate_one(prep, it.signal, cost, it.strategy_id, it.exit_at, "FAIL_CLOSED", swap_pips_per_night)
             for it in intents}
    groups = defaultdict(list)
    for it in intents:
        groups[prep.data[it.signal.symbol].ts[it.signal.i]].append(it)
    out = {}
    if not intents:
        return [], _empty_account(pol)
    t_first = min(groups)
    timeline = sorted({t for b in prep.data.values() for t in b.ts if t >= t_first})
    idx = prep.idx
    start = pol.start_balance
    realised = 0.0
    open_pos = []      # dicts: it, r, m, end_i, final, risk, notional, margin, last_close, last_ext
    peak_c = peak_x = start; mdd_c = mdd_x = 0.0
    day, day_start, day_min_c, day_min_x = None, start, start, start
    max_daily_c = max_daily_x = 0.0
    daily_halt = overall_halt = False
    halts = []
    eq_c = start
    for t in timeline:
        # ---- new broker day ----
        if t.date() != day:
            if day is not None:
                max_daily_c = max(max_daily_c, day_start - day_min_c); max_daily_x = max(max_daily_x, day_start - day_min_x)
            day, day_start = t.date(), eq_c
            day_min_c = day_min_x = eq_c
            daily_halt = False
        # ---- marks and path exits at bar t ----
        still = []
        for p in open_pos:
            b = prep.data[p["r"].symbol]
            k = idx[p["r"].symbol].get(t)
            if k is None or k < p["r"].entry_i:
                still.append(p); continue
            if p["end_i"] is not None and k >= p["end_i"]:
                realised += p["final"]
                out[id(p["it"])]["realised_usd"] = p["final"]
                continue
            p["last_close"] = _mark(b, k, p["r"], cost, p["m"], False)
            p["last_ext"] = _mark(b, k, p["r"], cost, p["m"], True)
            p["last_k"] = k
            still.append(p)
        open_pos = still
        eq_c = start + realised + sum(p.get("last_close", 0.0) for p in open_pos)
        eq_x = start + realised + sum(p.get("last_ext", 0.0) for p in open_pos)
        # ---- internal stops on floating equity (adverse-extreme marked) ----
        trig = None
        if open_pos and not overall_halt and eq_x <= start - pol.overall_dd_stop_usd + 1e-9:
            trig = "LIQUIDATED_OVERALL_STOP"
        elif open_pos and not daily_halt and eq_x <= day_start - pol.daily_loss_stop_usd + 1e-9:
            trig = "LIQUIDATED_DAILY_STOP"
        if trig:
            loss_now = 0.0
            for p in open_pos:
                if "last_k" in p:
                    b = prep.data[p["r"].symbol]
                    v = p["last_ext"] - cost.stop_slip_pips * E4.USD_PER_PIP * p["m"]
                else:  # entered but no bar yet observed (cannot happen after entry bar); flat
                    v = 0.0
                realised += v; loss_now += v
                o = out[id(p["it"])]
                o.update(status=trig, realised_usd=v, unrealised_usd=None, liquidated_at=t.isoformat())
            halts.append({"time": t.isoformat(), "type": trig, "positions": len(open_pos), "liquidation_pnl_usd": loss_now,
                          "equity_after": start + realised, "day_start_equity": day_start})
            open_pos = []
            eq_c = eq_x = start + realised
            daily_halt = True
            if trig == "LIQUIDATED_OVERALL_STOP":
                overall_halt = True
        # realised losses (e.g. a stop gapped through) can breach a stop with nothing left open: halt new entries
        if not overall_halt and eq_x <= start - pol.overall_dd_stop_usd + 1e-9:
            overall_halt = daily_halt = True
            halts.append({"time": t.isoformat(), "type": "HALT_OVERALL_STOP_NO_OPEN_POSITIONS", "positions": 0,
                          "liquidation_pnl_usd": 0.0, "equity_after": eq_x, "day_start_equity": day_start})
        elif not daily_halt and eq_x <= day_start - pol.daily_loss_stop_usd + 1e-9:
            daily_halt = True
            halts.append({"time": t.isoformat(), "type": "HALT_DAILY_STOP_NO_OPEN_POSITIONS", "positions": 0,
                          "liquidation_pnl_usd": 0.0, "equity_after": eq_x, "day_start_equity": day_start})
        peak_c = max(peak_c, eq_c); peak_x = max(peak_x, eq_c)
        mdd_c = max(mdd_c, peak_c - eq_c); mdd_x = max(mdd_x, peak_x - eq_x)
        day_min_c = min(day_min_c, eq_c); day_min_x = min(day_min_x, eq_x)
        # ---- decisions at the close of bar t ----
        if t in groups:
            _decide(prep, groups[t], paths, cost, pol, t, open_pos, out, eq_c, day_start, start, daily_halt, overall_halt)
    max_daily_c = max(max_daily_c, day_start - day_min_c); max_daily_x = max(max_daily_x, day_start - day_min_x)
    unreal = 0.0
    for p in open_pos:
        o = out[id(p["it"])]
        if o["status"] == "OPEN_AT_DATA_END":
            o["unrealised_usd"] = p.get("last_close", 0.0); unreal += o["unrealised_usd"]
        else:  # carried path that ends after the last observed bar (should not happen) -> treat as open
            o["unrealised_usd"] = p.get("last_close", 0.0); unreal += o["unrealised_usd"]
    acct = {"final_equity_marked": start + realised + unreal, "realised_usd": realised, "unrealised_usd": unreal,
            "max_dd_close_usd": mdd_c, "max_dd_extreme_usd": mdd_x, "max_daily_loss_close_usd": max_daily_c,
            "max_daily_loss_extreme_usd": max_daily_x, "halts": halts}
    return [out[id(it)] for it in intents], acct


def _empty_account(pol):
    return {"final_equity_marked": pol.start_balance, "realised_usd": 0.0, "unrealised_usd": 0.0, "max_dd_close_usd": 0.0,
            "max_dd_extreme_usd": 0.0, "max_daily_loss_close_usd": 0.0, "max_daily_loss_extreme_usd": 0.0, "halts": []}


def _record(it, t, status, reason, m, risk, notional, margin, r=None):
    return {"intent": it, "decision_time": t, "status": status, "reason": reason, "m": m, "lots": round(0.01 * m, 2),
            "risk_usd": risk, "notional_usd": notional, "margin_usd": margin, "realised_usd": None, "unrealised_usd": None,
            "path": r, "liquidated_at": None}


def _decide(prep, grp, paths, cost, pol, t, open_pos, out, equity, day_start, start, daily_halt, overall_halt):
    units = defaultdict(list)
    for it in grp:
        key = (it.strategy_id, it.basket_id) if it.policy == "ALL_OR_NONE" else (it.strategy_id, "IND", it.signal.symbol, it.signal.i)
        units[key].append(it)
    pre = lambda u: "BASKET_" if len(u) > 1 else ""
    survivors = {}
    for key, legs in units.items():
        r1 = {id(it): risk_per_001(it.signal, prep, cost, pol) for it in legs}
        n1 = {id(it): notional_per_001(it.signal, prep) for it in legs}
        if pol.sizing == "RISK_BUDGET":
            m = int(math.floor(min(pol.risk_budget_usd / r1[id(it)] for it in legs) + 1e-9))
            m = max(m, 1)  # if even 0.01 exceeds the budget, the risk check below rejects it
            m = min(m, int(round(pol.max_lot / 0.01)))
        else:
            m = int(round(legs[0].lots / 0.01))
        bad = None
        if overall_halt:
            bad = "REJECTED_OVERALL_STOP_HALT"
        elif daily_halt:
            bad = "REJECTED_DAILY_STOP_HALT"
        else:
            for it in legs:
                r = paths[id(it)]
                lots = 0.01 * m if pol.sizing == "RISK_BUDGET" else it.lots
                if not lot_ok(lots, pol):
                    bad = bad or "REJECTED_LOT_CONSTRAINT"
                elif r1[id(it)] * m > pol.risk_budget_usd + 1e-9:
                    bad = bad or "REJECTED_CASH_RISK"
                elif r is None or r.status == "NOT_FILLED_DELAYED_ENTRY":
                    bad = bad or "NOT_FILLED_DELAYED_ENTRY"
        if bad:
            for it in legs:
                reason = bad
                if len(legs) > 1 and bad.startswith("REJECTED_") and "HALT" not in bad:
                    reason = "REJECTED_BASKET_" + bad[len("REJECTED_"):]
                if len(legs) > 1 and bad == "NOT_FILLED_DELAYED_ENTRY":
                    reason = "BASKET_FILL_INCOMPLETE"
                st = "NOT_FILLED" if bad == "NOT_FILLED_DELAYED_ENTRY" and len(legs) == 1 else "REJECTED"
                out[id(it)] = _record(it, t, st, reason, m, r1[id(it)] * m, n1[id(it)] * m, n1[id(it)] * m / pol.leverage, paths[id(it)])
            continue
        survivors[key] = (legs, m, r1, n1)
    book_n = sum(p["notional"] for p in open_pos); book_r = sum(p["risk"] for p in open_pos); book_m = sum(p["margin"] for p in open_pos)
    risk_cap = (min(pol.agg_stop_risk_cap_usd, pol.daily_loss_stop_usd - (day_start - equity),
                    pol.overall_dd_stop_usd - (start - equity)) if pol.headroom_check else float("inf"))
    need = {}
    for key, (legs, m, r1, n1) in survivors.items():
        need[key] = (sum(n1[id(it)] for it in legs) * m, sum(r1[id(it)] for it in legs) * m, sum(n1[id(it)] for it in legs) * m / pol.leverage)

    def first_fail(n, r, mg):
        if book_n + n > pol.notional_cap_usd + 1e-9:
            return "NOTIONAL_CAP"
        if book_r + r > pol.agg_stop_risk_cap_usd + 1e-9:
            return "AGG_STOP_RISK_CAP"
        if book_r + r > risk_cap + 1e-9:
            return "LOSS_STOP_HEADROOM"
        if book_m + mg > pol.margin_util_limit * equity + 1e-9:
            return "MARGIN_LIMIT"
        return None

    alone_ok = {}
    for key, (legs, m, r1, n1) in survivors.items():
        f = first_fail(*need[key])
        if f:
            for it in legs:
                out[id(it)] = _record(it, t, "REJECTED", "REJECTED_" + pre(legs) + f, m, r1[id(it)] * m, n1[id(it)] * m,
                                      n1[id(it)] * m / pol.leverage, paths[id(it)])
        else:
            alone_ok[key] = survivors[key]
    tot = [sum(need[k][j] for k in alone_ok) for j in range(3)]
    joint = first_fail(*tot) if alone_ok else None
    for key, (legs, m, r1, n1) in alone_ok.items():
        for it in legs:
            rec = _record(it, t, None, None, m, r1[id(it)] * m, n1[id(it)] * m, n1[id(it)] * m / pol.leverage, paths[id(it)])
            if joint:
                rec.update(status="REJECTED", reason="REJECTED_" + pre(legs) + joint + "_CAPACITY_CONFLICT")
                out[id(it)] = rec; continue
            r = paths[id(it)]
            b = prep.data[it.signal.symbol]
            rec["status"] = r.status
            if r.status == "CLOSED":
                end_i, final = r.exit_i, r.realised_usd * m
            elif r.status == "UNRESOLVED_EVENT_QUOTE":
                end_i = next((k for k in range(r.entry_i, b.n) if b.ts[k] >= r.exit_deadline), b.n - 1)
                final = r.unrealised_usd * m
            else:
                end_i, final = None, None
            out[id(it)] = rec
            open_pos.append({"it": it, "r": r, "m": m, "end_i": end_i, "final": final, "risk": rec["risk_usd"],
                             "notional": rec["notional_usd"], "margin": rec["margin_usd"]})
