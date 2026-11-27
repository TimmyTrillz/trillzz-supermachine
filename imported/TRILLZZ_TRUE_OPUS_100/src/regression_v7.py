"""Rerun all frozen primaries through the v7 portfolio layer (policy: outputs/v7/V7_PORTFOLIO_POLICY.md).

Writes outputs/V6_GUARDED_RESULTS.csv (name as requested by the referee), outputs/v7/V7_OUTCOMES_<ID>.csv (every
intent and its outcome), outputs/v7/v7_numbers.json.
"""
import csv
import json
import math
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, SYMBOLS, PIP
from fxlab.engine import Signal, BASE
from fxlab import engine_v4 as E4, engine_v6 as E6, engine_v7 as E7
from fxlab.engine_v5 import SWAP_MODELS
from fxlab.portfolio_policy_v7 import build_intents, BASKET_STRATEGIES
from fxlab.strategies.common import Context
from fxlab.strategies import s011_fomc_short_usd as S011

OUT = os.path.join(ROOT, "outputs")
IDS = ["S001", "S002", "S003", "S005", "S006", "S007", "S008", "S009", "S010", "S011", "S012", "S013"]
YEARS = 2.0  # 2023-2024 evaluation window
TARGET = 400.0  # 8% of $5,000 (Phase-1-style target; illustrative)


def load(ctx, sid):
    idx = {s: {t: i for i, t in enumerate(ctx.data[s].ts_str)} for s in SYMBOLS}
    return [Signal(r["symbol"], idx[r["symbol"]][r["signal_bar_open"]], r["side"], int(r["stop_pips"]), int(r["target_pips"]),
                   int(r["max_hold_bars"])) for r in csv.DictReader(open(os.path.join(OUT, "signals", f"{sid}.csv")))]


def tstat(v):
    n = len(v)
    if n < 2:
        return None
    m = sum(v) / n; sd = (sum((x - m) ** 2 for x in v) / (n - 1)) ** 0.5
    return m / (sd / math.sqrt(n)) if sd > 0 else None


def key(outs):
    return sorted((o.intent.signal.symbol, o.intent.signal.i, o.status, o.reason or "") for o in outs)


def main():
    os.makedirs(os.path.join(OUT, "v7"), exist_ok=True)
    ctx = Context(); p = E4.PreparedV4(ctx.data)
    rows, nums, gaps = [], {}, []
    for sid in IDS:
        sigs = load(ctx, sid)
        ea = ({(g.symbol, g.i): S011._broker_from_ny(ctx.data[g.symbol].ts[g.i].date(), 14, 0) for g in sigs} if sid == "S011" else None)
        # original (v6 unconstrained) and v6 guard (artifact reference)
        orig, _ = E6.run(p, sigs, BASE, sid, ea)
        mo = E6.metrics(orig)
        v6g, v6rej = E6.run(p, sigs, BASE, sid, ea, guard=E6.AccountGuard())
        mg = E6.metrics(v6g)
        for r in orig:  # observed stop-gap overshoots (for the gap-allowance assumption)
            if r.status == "CLOSED" and r.exit_reason == "STOP_GAP":
                lvl = r.entry - r.stop_pips * PIP if r.side == "BUY" else r.entry + r.stop_pips * PIP
                gaps.append((sid, r.symbol, abs(lvl - r.exit) / PIP))
        intents = build_intents(sid, sigs, p, ea)
        outs = E7.run_portfolio(p, intents, BASE)
        # order invariance check (3 random permutations of the intent list)
        inv = all(key(E7.run_portfolio(p, random.Random(s).sample(intents, len(intents)), BASE)) == key(outs) for s in (11, 22, 33))
        pol2 = E7.RiskPolicy(); pol2.allocation_rule = "PRIORITY_LOWEST_RISK"
        outs_pr = E7.run_portfolio(p, intents, BASE, pol2)
        closed = [o for o in outs if o.status == "CLOSED"]
        opn = [o for o in outs if o.status == "OPEN_AT_DATA_END"]
        unres = [o for o in outs if o.status == "UNRESOLVED_EVENT_QUOTE"]
        rej = Counter(o.reason for o in outs if o.status in ("REJECTED", "NOT_FILLED"))
        realised = sum(o.result.realised_usd for o in closed)
        y = lambda yr: sum(o.result.realised_usd for o in closed if ctx.data[o.result.symbol].ts[o.result.entry_i].year == yr)
        curve, eq = E7.equity_curve(p, outs, BASE)
        ex = E7.currency_exposure(p, outs)
        pr_real = sum(o.result.realised_usd for o in outs_pr if o.status == "CLOSED")
        sw = E7.run_portfolio(p, intents, BASE, None, SWAP_MODELS["SWAP_BASE"])
        sw_real = sum(o.result.realised_usd for o in sw if o.status == "CLOSED")
        per_year = len(closed) / YEARS
        ttt = (TARGET / (realised / YEARS)) if realised > 0 else None
        t = tstat([o.result.realised_usd for o in closed])
        rows.append([sid, "ALL_OR_NONE" if sid in BASKET_STRATEGIES else "INDEPENDENT", len(sigs),
                     mo["closed_trades"], f"{mo['realised_usd']:.2f}", mo["open_at_data_end"], f"{mo['open_unrealised_usd']:.2f}",
                     mg["closed_trades"], f"{mg['realised_usd']:.2f}",
                     len(closed), f"{realised:.2f}", f"{y(2023):.2f}", f"{y(2024):.2f}", len(opn),
                     f"{sum(o.result.unrealised_usd for o in opn):.2f}", len(unres),
                     sum(rej.values()), json.dumps(dict(rej)), rej.get("REJECTED_SIMULTANEOUS_CAPACITY_CONFLICT", 0) + rej.get("REJECTED_BASKET_CAPACITY_CONFLICT", 0),
                     f"{pr_real:.2f}", f"{sw_real:.2f}", f"{eq['max_dd_usd']:.2f}", f"{eq['max_daily_loss_usd']:.2f}",
                     f"{per_year:.1f}", f"{t:.2f}" if t is not None else "", f"{ttt:.1f}" if ttt else "never (realised <= 0)",
                     json.dumps({k: round(v, 0) for k, v in ex.items()}), inv])
        with open(os.path.join(OUT, "v7", f"V7_OUTCOMES_{sid}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["strategy_id", "basket_id", "policy", "symbol", "signal_bar_open", "side", "stop_pips", "decision_notional_usd",
                        "decision_cash_risk_usd", "status", "reason", "realised_usd", "unrealised_usd"])
            for o in sorted(outs, key=lambda o: (o.decision_time, o.intent.signal.symbol)):
                r = o.result
                w.writerow([sid, o.intent.basket_id, o.intent.policy, o.intent.signal.symbol,
                            ctx.data[o.intent.signal.symbol].ts_str[o.intent.signal.i], o.intent.signal.side, o.intent.signal.stop_pips,
                            f"{o.notional_est:.2f}", f"{o.cash_risk_est:.2f}", o.status, o.reason or "",
                            f"{r.realised_usd:.4f}" if (r is not None and o.status == "CLOSED") else "",
                            f"{r.unrealised_usd:.4f}" if (r is not None and o.status in ("OPEN_AT_DATA_END", "UNRESOLVED_EVENT_QUOTE")) else ""])
        nums[sid] = {"orig": mo, "v6_guard": mg, "v7": {"closed": len(closed), "realised": realised, "open": len(opn), "rejections": dict(rej),
                     "equity": eq, "order_invariant": inv, "priority_rule_realised": pr_real, "swap_base_realised": sw_real, "exposure": ex}}
        print(f"{sid}: original {mo['realised_usd']:.2f} ({mo['closed_trades']}) | v6-guard {mg['realised_usd']:.2f} ({mg['closed_trades']}) | "
              f"v7 {realised:.2f} ({len(closed)} closed, {len(opn)} open) rejected {sum(rej.values())} | invariant {inv}")
    hdr = ["strategy_id", "execution_policy", "frozen_signals", "ORIGINAL_closed_trades_v6", "ORIGINAL_realised_usd_v6",
           "ORIGINAL_open_at_end", "ORIGINAL_open_unrealised_usd", "V6GUARD_closed_trades (artifact ref)", "V6GUARD_realised_usd (artifact ref)",
           "V7_COMPLIANT_closed_trades", "V7_COMPLIANT_realised_usd", "V7_realised_2023", "V7_realised_2024", "V7_open_at_end",
           "V7_open_unrealised_usd", "V7_unresolved_event_quote", "V7_blocked_orders_total", "V7_blocked_by_reason",
           "V7_allocation_conflicts_rejected", "DIAG_priority_rule_realised_usd", "V7_realised_with_swap_0.5", "V7_account_max_dd_usd",
           "V7_account_max_daily_loss_usd", "V7_closed_trades_per_year", "V7_trade_t_stat", "V7_years_to_400_target_at_observed_rate",
           "V7_max_abs_net_exposure_by_ccy_usd", "V7_order_invariance_3_permutations"]
    with open(os.path.join(OUT, "V6_GUARDED_RESULTS.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
    gaps.sort(key=lambda g: -g[2])
    nums["observed_stop_gap_overshoot_pips"] = {"count": len(gaps), "max": gaps[0] if gaps else None, "top5": gaps[:5]}
    json.dump(nums, open(os.path.join(OUT, "v7", "v7_numbers.json"), "w"), indent=1, default=str)
    print("observed stop-gap overshoots:", len(gaps), "max:", gaps[:3])


if __name__ == "__main__":
    main()
