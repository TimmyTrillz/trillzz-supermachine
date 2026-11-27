"""Engine v6: realised/unrealised accounting separation, fail-closed timing policies, independent account guard.

v1-v5 are preserved unchanged. ("v5" is the batch-3 swap engine, hashed in BATCH3_FROZEN_REGISTER.md. This
accounting repair therefore takes the next free version number, v6.) Price-path, cost, stop/target and clock-exit
mechanics are inherited unchanged from engine v4 (clock deadlines, causal fills). Swap is optional, via the v5 model.

Defect fixed (confirmed by the independent referee, reproduced 2026-11-20):
  v4 closed any trade still open at the end of the data at the last historical close (UNRESOLVED_END_OF_DATA) and
  scored that mark as realised P&L. S001 (4 trades, +$16.32) and S008 (1 trade, +$6.99) were affected; all five
  have clock deadlines in January 2025, inside the protected holdout.

v6 rules
  A1  Every result has a STATUS:
        CLOSED                  exit filled at an observable price (stop, target, gap fill, clock deadline, or
                                first observable open after a missing generic-clock deadline bar)
        OPEN_AT_DATA_END        deadline (or stop/target) not reached before the data end. NO exit is fabricated:
                                exit fields are None and realised P&L is None. A separate UNREALISED mark
                                (last bid close for BUY, last ask for SELL, net of commission) is reported as
                                exposure only
        UNRESOLVED_EVENT_QUOTE  an explicit event deadline (exit_at) whose bar ending at the deadline is missing.
                                The pre-event price is unobservable and any later price is post-event, so the trade
                                is fail-closed: excluded from completed metrics and flagged for review. Its
                                first-observable post-deadline mark is reported as unrealised exposure only
        NOT_FILLED_DELAYED_ENTRY the scheduled entry slot (first market slot after the signal bar) has no printed
                                bar. Under the default FAIL_CLOSED entry policy no position is opened (v4 filled
                                late). The FIRST_AVAILABLE policy reproduces v4 for comparison
  A2  Completed-trade metrics (count, win rate, expectancy, profit factor, realised P&L) use CLOSED trades only.
      Open and unresolved trades are reported in separate exposure fields.
  A3  The AccountGuard is a portfolio layer, independent of strategy code. It sees accepted signals in time order
      and rejects a new position if (a) cash risk = stop_pips x $10 x lots > $12.50, or (b) aggregate gross notional
      of open positions plus the new one (units x entry price in USD; XXXUSD pairs) > $1,000. Limits are
      constants of the guard, not strategy parameters. The guard is INTERNAL PROJECT ENFORCEMENT.
  A4  Funded-account rules (e.g. FundedNext daily-loss / max-loss) are NOT enforced here. They are produced only as
      SIMULATED_RISK_REPORT fields, explicitly labelled as reporting.
"""
from collections import namedtuple
from datetime import timedelta

from .data import PIP
from .engine import Signal, BASE, STRESS, ZERO
from . import engine_v4 as E4
from .engine_v5 import swap_nights

ENGINE_VERSION = "v6.0"
SLOT = timedelta(minutes=15)
RISK_BUDGET_USD = 12.50
NOTIONAL_CAP_USD = 1000.0
LOT = 0.01
UNITS = 1000

ResultV6 = namedtuple("ResultV6", "strategy_id symbol sig_i status side stop_pips target_pips max_hold scheduled_entry "
                                  "entry_i entry exit_i exit exit_reason exit_deadline realised_usd realised_pips "
                                  "unrealised_usd swap_usd gross_pips notional_usd cash_risk_usd")


def scheduled_entry_slot(t_signal_open):
    """First regular market slot strictly after the signal bar's open (weekend skipped)."""
    return E4.add_market_slots(t_signal_open, 1)


def simulate_one(prep, sig, cost, strategy_id, exit_at=None, entry_policy="FAIL_CLOSED", swap_pips_per_night=0.0):
    b = prep.data[sig.symbol]
    i = sig.i
    if i + 1 >= b.n or E4.stale(b, i):
        return None
    sched = scheduled_entry_slot(b.ts[i])
    j = i + 1
    base = dict(strategy_id=strategy_id, symbol=sig.symbol, sig_i=i, side=sig.side, stop_pips=sig.stop_pips,
                target_pips=sig.target_pips, max_hold=sig.max_hold, scheduled_entry=sched,
                notional_usd=None, cash_risk_usd=sig.stop_pips * 10.0 * LOT)
    if b.ts[j] != sched and entry_policy == "FAIL_CLOSED":
        return ResultV6(status="NOT_FILLED_DELAYED_ENTRY", entry_i=None, entry=None, exit_i=None, exit=None,
                        exit_reason=None, exit_deadline=None, realised_usd=None, realised_pips=None, unrealised_usd=None,
                        swap_usd=None, gross_pips=None, **base)
    # v4 computes the deadline from signal_open + 15 min; v6 schedules from the first MARKET slot (identical except
    # for a Friday-last-bar signal, where v6 starts the clock at Monday 00:00 instead of Saturday 00:00)
    D = exit_at if exit_at is not None else E4.add_market_slots(sched, sig.max_hold)
    t4 = E4.simulate_one(prep, sig, cost, strategy_id, D)
    if t4 is None:
        return None
    base["notional_usd"] = UNITS * t4.entry
    common = dict(entry_i=t4.entry_i, entry=t4.entry, exit_deadline=D, gross_pips=t4.gross_pips)
    # --- open at data end: no fabricated exit ---
    if t4.reason == "UNRESOLVED_END_OF_DATA":
        k = b.n - 1
        mark = (b.c[k] - t4.entry) / PIP if sig.side == "BUY" else (t4.entry - (b.c[k] + cost.spread(b, k))) / PIP
        return ResultV6(status="OPEN_AT_DATA_END", exit_i=None, exit=None, exit_reason=None, realised_usd=None,
                        realised_pips=None, unrealised_usd=mark * E4.USD_PER_PIP - cost.commission_usd_rt, swap_usd=None,
                        **common, **base)
    # --- explicit event deadline with its quote missing: fail closed ---
    if exit_at is not None and t4.reason == "TIME_LATE_MISSING_BAR":
        return ResultV6(status="UNRESOLVED_EVENT_QUOTE", exit_i=None, exit=None, exit_reason="DEADLINE_QUOTE_MISSING",
                        realised_usd=None, realised_pips=None, unrealised_usd=t4.pnl_usd, swap_usd=None, **common, **base)
    nights, _ = swap_nights(b.ts[t4.entry_i], t4.exit_fill_time)
    sw = nights * swap_pips_per_night * E4.USD_PER_PIP
    return ResultV6(status="CLOSED", exit_i=t4.exit_i, exit=t4.exit, exit_reason=t4.reason, realised_usd=t4.pnl_usd - sw,
                    realised_pips=t4.pnl_pips, unrealised_usd=None, swap_usd=sw, **common, **base)


class AccountGuard:
    """Internal project enforcement, independent of strategy code (A3)."""

    def __init__(self, risk_budget=RISK_BUDGET_USD, notional_cap=NOTIONAL_CAP_USD):
        self.risk_budget, self.notional_cap = risk_budget, notional_cap
        self.open = []  # (exit_time_or_None, notional)
        self.rejections = {"RISK_BUDGET": 0, "NOTIONAL_CAP": 0}

    def admit(self, entry_time, notional, cash_risk, exit_time):
        self.open = [(x, n) for x, n in self.open if x is None or x > entry_time]
        if cash_risk > self.risk_budget + 1e-9:
            self.rejections["RISK_BUDGET"] += 1
            return False, "RISK_BUDGET"
        if sum(n for _, n in self.open) + notional > self.notional_cap + 1e-9:
            self.rejections["NOTIONAL_CAP"] += 1
            return False, "NOTIONAL_CAP"
        self.open.append((exit_time, notional))
        return True, None


def run(prep, signals, cost, strategy_id, exit_at=None, entry_policy="FAIL_CLOSED", guard=None, swap_pips_per_night=0.0):
    """Simulate frozen signal files in time order (they were already de-overlapped when frozen; nothing is re-selected),
    with an optional AccountGuard. Returns (results, guard_rejections_list)."""
    out, rej = [], []
    for g in sorted(signals, key=lambda s: (prep.data[s.symbol].ts[s.i], s.symbol)):
        b = prep.data[g.symbol]
        r = simulate_one(prep, g, cost, strategy_id, (exit_at or {}).get((g.symbol, g.i)), entry_policy, swap_pips_per_night)
        if r is None:
            continue
        if r.status == "NOT_FILLED_DELAYED_ENTRY":
            out.append(r); continue
        exit_time = (b.ts[r.exit_i] + SLOT) if r.status == "CLOSED" else None
        if guard is not None:
            ok, why = guard.admit(b.ts[r.entry_i], r.notional_usd, r.cash_risk_usd, exit_time)
            if not ok:
                rej.append((g, why)); continue
        out.append(r)
    return out, rej


def metrics(results):
    """A2: completed-trade metrics from CLOSED only; exposure reported separately."""
    closed = [r for r in results if r.status == "CLOSED"]
    u = [r.realised_usd for r in closed]
    gw = sum(x for x in u if x > 0); gl = -sum(x for x in u if x < 0)
    return {"closed_trades": len(closed), "realised_usd": sum(u), "win_rate_pct": (100 * sum(1 for x in u if x > 0) / len(u)) if u else None,
            "expectancy_usd": (sum(u) / len(u)) if u else None, "profit_factor": (gw / gl) if gl > 0 else None,
            "open_at_data_end": sum(1 for r in results if r.status == "OPEN_AT_DATA_END"),
            "open_unrealised_usd": sum(r.unrealised_usd for r in results if r.status == "OPEN_AT_DATA_END"),
            "unresolved_event_quote": sum(1 for r in results if r.status == "UNRESOLVED_EVENT_QUOTE"),
            "unresolved_event_unrealised_usd": sum(r.unrealised_usd for r in results if r.status == "UNRESOLVED_EVENT_QUOTE"),
            "not_filled_delayed_entry": sum(1 for r in results if r.status == "NOT_FILLED_DELAYED_ENTRY")}


def simulated_risk_report(results, prep):
    """A4: REPORTING ONLY, not funded-account enforcement. Max realised drawdown from the closed-trade sequence."""
    closed = sorted([r for r in results if r.status == "CLOSED"], key=lambda r: prep.data[r.symbol].ts[r.exit_i])
    eq = peak = mdd = 0.0
    for r in closed:
        eq += r.realised_usd; peak = max(peak, eq); mdd = max(mdd, peak - eq)
    return {"label": "SIMULATED_RISK_REPORT (not funded-account rule enforcement)", "max_realised_dd_usd": mdd,
            "hyp_daily_loss_4pct_of_5000": 200.0, "hyp_max_loss_8pct_of_5000": 400.0,
            "would_exceed_max_loss_on_realised_path": mdd > 400.0}
