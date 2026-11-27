"""Engine v7: portfolio integrity layer. Engines v1-v6 are preserved unchanged.

v6 defect (audited 2026-11-20): v6's AccountGuard admitted same-timestamp signals one at a time in (time, symbol)
order. A mandatory four-leg S011 basket therefore became an AUDUSD-only position (alphabetically first leg admitted,
the rest blocked by the $1,000 cap): a silent strategy mutation (+$24.05, 16 trades). v6 is invariant to input order
only because the alphabetical sort IS the allocation rule.

v7 trade paths come from engine v6 `simulate_one` (unchanged: clock exits, causal fills, fail-closed entries,
realised/unrealised separation). v7 adds, as a portfolio layer independent of strategy code:
  P1  Intents carry basket_id and policy. ALL_OR_NONE baskets are admitted, filled and rejected atomically.
      INDEPENDENT intents are judged individually.
  P2  Deterministic, pre-registered allocation (V7_PORTFOLIO_POLICY.md). Intents are grouped by decision time. In each
      group: (a) per-leg checks (lot rules, cash risk); a failing leg rejects its whole basket; (b) if all surviving
      units fit within capacity together, all are admitted; otherwise, under REJECT_ALL_ON_CONFLICT (default) every
      unit in the conflicting group is rejected. Results cannot depend on input order or symbol names.
      PRIORITY_LOWEST_RISK is implemented as a documented, order-invariant alternative for diagnostics only.
  P3  Broker contract rules: lots >= 0.01, multiple of 0.01, <= 100 (standard retail MT4/MT5 convention; assumption).
  P4  Cash stop-risk is measured at decision time and includes costs and an adverse gap allowance:
        risk = lots/0.01 x [$0.10 x (stop_pips + entry spread + entry slip + stop slip + gap_allowance_pips) + commission]
      gap_allowance_pips = 5.0 (pre-registered assumption; the largest stop-gap overshoot actually observed is reported).
      The $12.50 budget and $1,000 aggregate gross-notional cap are UNCHANGED. Only the risk measurement is more
      complete than v6's stop-only figure.
  P5  Notional and exposure use decision-time prices (signal-bar close) for admission. Actual fills are reported.
      Per-currency net exposure (USD) is tracked and reported (concentration). No additional limit is invented.
  P6  Portfolio equity is marked bar by bar (15-minute closes; BUY at bid, SELL at ask) including open unrealised P&L.
      Daily drawdown = start-of-day equity minus the lowest intraday equity (broker day). Max drawdown = largest
      peak-to-trough on intraday equity.
  P7  Order outcomes: REJECTED_* (never enters equity), NOT_FILLED_DELAYED_ENTRY (never enters equity; an ALL_OR_NONE
      basket with any unfillable leg is cancelled entirely: BASKET_FILL_INCOMPLETE), CLOSED (realised),
      OPEN_AT_DATA_END (marked to the last bar; unrealised), UNRESOLVED_EVENT_QUOTE (the account carries the position
      until its first observable post-deadline price; flagged and excluded from strategy completed-trade metrics).
"""
from collections import defaultdict, namedtuple
from datetime import timedelta

from .data import PIP
from . import engine_v4 as E4, engine_v6 as E6

ENGINE_VERSION = "v7.0"
SLOT = timedelta(minutes=15)
START_BALANCE = 5000.0


class RiskPolicy:
    risk_budget_usd = 12.50
    notional_cap_usd = 1000.0
    min_lot = 0.01
    lot_step = 0.01
    max_lot = 100.0
    gap_allowance_pips = 5.0
    allocation_rule = "REJECT_ALL_ON_CONFLICT"


Intent = namedtuple("Intent", "strategy_id basket_id policy signal lots exit_at")
Outcome = namedtuple("Outcome", "intent status reason result decision_time notional_est cash_risk_est")


def lot_ok(lots, pol):
    steps = round(lots / pol.lot_step, 9)
    return pol.min_lot - 1e-12 <= lots <= pol.max_lot + 1e-12 and abs(steps - round(steps)) < 1e-9


def cash_risk(intent, prep, cost, pol):
    g = intent.signal; b = prep.data[g.symbol]
    j = min(g.i + 1, b.n - 1)
    spread_pips = cost.spread(b, j) / PIP
    per_001 = 0.10 * (g.stop_pips + spread_pips + cost.entry_slip_pips + cost.stop_slip_pips + pol.gap_allowance_pips) + cost.commission_usd_rt
    return per_001 * (intent.lots / 0.01)


def notional_est(intent, prep):
    g = intent.signal; b = prep.data[g.symbol]
    return 100000 * intent.lots * b.c[g.i]  # XXXUSD: units x price (decision-time close)


def run_portfolio(prep, intents, cost, pol=None, swap_pips_per_night=0.0):
    pol = pol or RiskPolicy()
    out = []
    # precompute paths (independent of admission)
    paths = {}
    for it in intents:
        paths[id(it)] = E6.simulate_one(prep, it.signal, cost, it.strategy_id, it.exit_at, "FAIL_CLOSED", swap_pips_per_night)
    # group by decision time (signal bar open time)
    groups = defaultdict(list)
    for it in intents:
        groups[prep.data[it.signal.symbol].ts[it.signal.i]].append(it)
    open_pos = []  # (release_time or None, notional_est)
    for t in sorted(groups):
        grp = groups[t]
        open_pos = [(rt, n) for rt, n in open_pos if rt is None or rt > t]
        units = defaultdict(list)
        for it in grp:
            key = (it.strategy_id, it.basket_id) if it.policy == "ALL_OR_NONE" else (it.strategy_id, "IND", it.signal.symbol, it.signal.i)
            units[key].append(it)
        survivors = {}
        for key, legs in units.items():
            bad = None
            for it in legs:
                r = paths[id(it)]
                if not lot_ok(it.lots, pol):
                    bad = "REJECTED_LOT_CONSTRAINT"
                elif cash_risk(it, prep, cost, pol) > pol.risk_budget_usd + 1e-9:
                    bad = bad or "REJECTED_CASH_RISK"
                elif r is None or r.status == "NOT_FILLED_DELAYED_ENTRY":
                    bad = bad or ("BASKET_FILL_INCOMPLETE" if len(legs) > 1 else "NOT_FILLED_DELAYED_ENTRY")
            if bad:
                for it in legs:
                    reason = bad
                    if len(legs) > 1 and bad in ("REJECTED_LOT_CONSTRAINT", "REJECTED_CASH_RISK"):
                        reason = "REJECTED_BASKET_" + bad.split("REJECTED_")[1]
                    out.append(Outcome(it, "REJECTED" if bad != "NOT_FILLED_DELAYED_ENTRY" else "NOT_FILLED", reason,
                                       paths[id(it)], t, notional_est(it, prep), cash_risk(it, prep, cost, pol)))
            else:
                survivors[key] = legs
        cap_left = pol.notional_cap_usd - sum(n for _, n in open_pos)
        need = {k: sum(notional_est(it, prep) for it in legs) for k, legs in survivors.items()}
        admitted = []
        if sum(need.values()) <= cap_left + 1e-9:
            admitted = list(survivors)
        elif pol.allocation_rule == "PRIORITY_LOWEST_RISK":
            order = sorted(survivors, key=lambda k: (sum(cash_risk(it, prep, cost, pol) for it in survivors[k]), need[k], str(k)))
            for k in order:
                if need[k] <= cap_left + 1e-9:
                    admitted.append(k); cap_left -= need[k]
        for k, legs in survivors.items():
            single = len(survivors) == 1
            for it in legs:
                if k in admitted:
                    r = paths[id(it)]
                    out.append(Outcome(it, r.status, None, r, t, notional_est(it, prep), cash_risk(it, prep, cost, pol)))
                    b = prep.data[it.signal.symbol]
                    rel = None
                    if r.status == "CLOSED":
                        rel = b.ts[r.exit_i] + SLOT
                    elif r.status == "UNRESOLVED_EVENT_QUOTE":
                        rel = r.exit_deadline + SLOT
                    open_pos.append((rel, notional_est(it, prep)))
                else:
                    reason = ("REJECTED_NOTIONAL_CAP" if single else "REJECTED_SIMULTANEOUS_CAPACITY_CONFLICT")
                    if len(legs) > 1:
                        reason = "REJECTED_BASKET_NOTIONAL_CAP" if single else "REJECTED_BASKET_CAPACITY_CONFLICT"
                    out.append(Outcome(it, "REJECTED", reason, paths[id(it)], t, notional_est(it, prep), cash_risk(it, prep, cost, pol)))
    return out


def equity_curve(prep, outcomes, cost, start=START_BALANCE):
    """P6: bar-by-bar portfolio equity incl. unrealised P&L of admitted positions."""
    pos = []
    for o in outcomes:
        r = o.result
        if o.status not in ("CLOSED", "OPEN_AT_DATA_END", "UNRESOLVED_EVENT_QUOTE") or r is None:
            continue
        b = prep.data[r.symbol]
        if r.status == "CLOSED":
            end_i, final = r.exit_i, r.realised_usd
        elif r.status == "OPEN_AT_DATA_END":
            end_i, final = None, None
        else:  # unresolved event quote: carried until first observable post-deadline bar, closed at that mark (account view)
            end_i = next((k for k in range(r.entry_i, b.n) if b.ts[k] >= r.exit_deadline), b.n - 1)
            final = r.unrealised_usd
        pos.append((r, r.entry_i, end_i, final))
    if not pos:
        return [], {"final_equity": start, "max_dd_usd": 0.0, "max_daily_loss_usd": 0.0, "realised_usd": 0.0, "unrealised_usd": 0.0}
    times = sorted({prep.data[r.symbol].ts[k] for r, a, e, _ in pos for k in range(a, (e if e is not None else prep.data[r.symbol].n - 1) + 1)})
    idx = {s: {t: i for i, t in enumerate(b.ts)} for s, b in prep.data.items()}
    last_close = {}
    realised = 0.0
    done = set()
    curve = []
    peak = start; mdd = 0.0
    day_start, cur_day, day_min, max_daily = start, None, start, 0.0
    for t in times:
        if cur_day != t.date():
            if cur_day is not None:
                max_daily = max(max_daily, day_start - day_min)
                day_start = curve[-1][1]
            cur_day, day_min = t.date(), day_start
        unreal = 0.0
        for n, (r, a, e, final) in enumerate(pos):
            if n in done:
                continue
            b = prep.data[r.symbol]
            k = idx[r.symbol].get(t)
            if k is None:
                k = last_close.get(n)
                if k is None:
                    continue
            if k < a:
                continue
            last_close[n] = k
            if e is not None and k >= e:
                realised += final; done.add(n); continue
            mark = (b.c[k] - r.entry) / PIP if r.side == "BUY" else (r.entry - (b.c[k] + cost.spread(b, k))) / PIP
            unreal += mark * E4.USD_PER_PIP - cost.commission_usd_rt
        eq = start + realised + unreal
        curve.append((t, eq))
        peak = max(peak, eq); mdd = max(mdd, peak - eq); day_min = min(day_min, eq)
    max_daily = max(max_daily, day_start - day_min)
    open_unreal = curve[-1][1] - start - realised
    return curve, {"final_equity": curve[-1][1], "max_dd_usd": mdd, "max_daily_loss_usd": max_daily,
                   "realised_usd": realised, "unrealised_usd": open_unreal}


def currency_exposure(prep, outcomes):
    """P5: maximum absolute net exposure per currency (USD) across admitted positions, by decision time."""
    events = []
    for o in outcomes:
        r = o.result
        if o.status not in ("CLOSED", "OPEN_AT_DATA_END", "UNRESOLVED_EVENT_QUOTE"):
            continue
        b = prep.data[r.symbol]
        n = o.notional_est * (1 if r.side == "BUY" else -1)
        start = b.ts[r.entry_i]
        end = (b.ts[r.exit_i] + SLOT) if r.status == "CLOSED" else (r.exit_deadline + SLOT if r.status == "UNRESOLVED_EVENT_QUOTE" else None)
        events.append((start, end, r.symbol[:3], n))
    mx = defaultdict(float)
    for t, _, _, _ in events:
        net = defaultdict(float)
        for s, e, ccy, n in events:
            if s <= t and (e is None or e > t):
                net[ccy] += n; net["USD"] -= n
        for c, v in net.items():
            mx[c] = max(mx[c], abs(v))
    return dict(mx)
