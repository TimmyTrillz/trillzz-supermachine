"""Rerun every frozen primary signal file under engine v6 and publish every changed metric vs engine v4.

Writes outputs/v6/: V6_METRICS_BY_STRATEGY.csv, V6_CHANGED_TRADES.csv, V6_GUARD_REJECTIONS.csv, v6_numbers.json.
Nothing earlier is modified. Signals and parameters are the frozen files.
"""
import csv
import json
import os
import sys
from collections import defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, SYMBOLS
from fxlab.engine import Signal, BASE, STRESS
from fxlab import engine_v4 as E4, engine_v6 as E6
from fxlab.engine_v5 import SWAP_MODELS
from fxlab.strategies.common import Context
from fxlab.strategies import s011_fomc_short_usd as S011

OUT = os.path.join(ROOT, "outputs", "v6")
IDS = ["S001", "S002", "S003", "S005", "S006", "S007", "S008", "S009", "S010", "S011", "S012", "S013"]


def load(ctx, sid):
    idx = {s: {t: i for i, t in enumerate(ctx.data[s].ts_str)} for s in SYMBOLS}
    return [Signal(r["symbol"], idx[r["symbol"]][r["signal_bar_open"]], r["side"], int(r["stop_pips"]), int(r["target_pips"]),
                   int(r["max_hold_bars"])) for r in csv.DictReader(open(os.path.join(ROOT, "outputs", "signals", f"{sid}.csv")))]


def v4_metrics(tr):
    u = [t.pnl_usd for t in tr]
    gw = sum(x for x in u if x > 0); gl = -sum(x for x in u if x < 0)
    return {"trades_scored": len(u), "total_usd": sum(u), "win_rate_pct": 100 * sum(1 for x in u if x > 0) / len(u) if u else None,
            "expectancy_usd": sum(u) / len(u) if u else None, "profit_factor": gw / gl if gl > 0 else None,
            "unresolved_scored_as_realised": sum(1 for t in tr if t.reason == "UNRESOLVED_END_OF_DATA"),
            "unresolved_usd": sum(t.pnl_usd for t in tr if t.reason == "UNRESOLVED_END_OF_DATA")}


def main():
    os.makedirs(OUT, exist_ok=True)
    ctx = Context(); p = E4.PreparedV4(ctx.data)
    rows, changed, guard_rows, nums = [], [], [], {}
    fmt = lambda x: "" if x is None else (f"{x:.4f}" if isinstance(x, float) else str(x))
    for sid in IDS:
        sigs = load(ctx, sid)
        ea = ({(g.symbol, g.i): S011._broker_from_ny(ctx.data[g.symbol].ts[g.i].date(), 14, 0) for g in sigs}
              if sid == "S011" else None)
        t4 = E4.simulate_fixed(p, sigs, BASE, sid, ea)
        m4 = v4_metrics(t4)
        variants = {
            "v6_BASE_failclosed": dict(cost=BASE, entry_policy="FAIL_CLOSED", guard=False, swap=0.0),
            "v6_BASE_firstavailable": dict(cost=BASE, entry_policy="FIRST_AVAILABLE", guard=False, swap=0.0),
            "v6_BASE_failclosed_GUARD": dict(cost=BASE, entry_policy="FAIL_CLOSED", guard=True, swap=0.0),
            "v6_BASE_failclosed_SWAP0.5": dict(cost=BASE, entry_policy="FAIL_CLOSED", guard=False, swap=SWAP_MODELS["SWAP_BASE"]),
            "v6_STRESS_failclosed": dict(cost=STRESS, entry_policy="FAIL_CLOSED", guard=False, swap=0.0),
        }
        res_store = {}
        rows.append([sid, "v4_BASE (as published)", m4["trades_scored"], fmt(m4["total_usd"]), fmt(m4["win_rate_pct"]),
                     fmt(m4["expectancy_usd"]), fmt(m4["profit_factor"]), m4["unresolved_scored_as_realised"], fmt(m4["unresolved_usd"]),
                     "", "", "", "", "", "includes unresolved marks as realised (defect)"])
        for name, v in variants.items():
            guard = E6.AccountGuard() if v["guard"] else None
            res, rej = E6.run(p, sigs, v["cost"], sid, ea, v["entry_policy"], guard, v["swap"])
            m = E6.metrics(res)
            res_store[name] = res
            y = lambda yr: sum(r.realised_usd for r in res if r.status == "CLOSED" and ctx.data[r.symbol].ts[r.entry_i].year == yr)
            rows.append([sid, name, m["closed_trades"], fmt(m["realised_usd"]), fmt(m["win_rate_pct"]), fmt(m["expectancy_usd"]),
                         fmt(m["profit_factor"]), m["open_at_data_end"], fmt(m["open_unrealised_usd"]), m["unresolved_event_quote"],
                         fmt(m["unresolved_event_unrealised_usd"]), m["not_filled_delayed_entry"], len(rej),
                         f"{y(2023):.2f} / {y(2024):.2f}",
                         "guard rejections: " + json.dumps(dict(defaultdict(int, {w: sum(1 for _, x in rej if x == w) for w in {x for _, x in rej}})))
                         if v["guard"] else ""])
            if v["guard"]:
                for g, why in rej:
                    b = ctx.data[g.symbol]
                    guard_rows.append([sid, g.symbol, b.ts_str[g.i], g.side, g.stop_pips, why])
            nums[f"{sid}|{name}"] = m
        nums[f"{sid}|v4"] = m4
        # every trade whose status / realised value differs between v4 and v6 (BASE, fail-closed)
        k4 = {(t.symbol, t.sig_i): t for t in t4}
        for r in res_store["v6_BASE_failclosed"]:
            t = k4.get((r.symbol, r.sig_i))
            v4_val = t.pnl_usd if t else None
            v6_val = r.realised_usd
            if t is None or r.status != "CLOSED" or abs((v4_val or 0) - (v6_val or 0)) > 1e-9:
                b = ctx.data[r.symbol]
                changed.append([sid, r.symbol, b.ts_str[r.sig_i], r.side, t.reason if t else "(not in v4)", fmt(v4_val),
                                r.status, fmt(v6_val), fmt(r.unrealised_usd), r.exit_deadline.strftime("%Y-%m-%d %H:%M") if r.exit_deadline else "",
                                "realised excluded; held open beyond data end (deadline in protected 2025 period)" if r.status == "OPEN_AT_DATA_END"
                                else ("fail-closed: scheduled entry slot missing" if r.status == "NOT_FILLED_DELAYED_ENTRY"
                                      else ("fail-closed: event deadline quote missing" if r.status == "UNRESOLVED_EVENT_QUOTE" else "value change"))])
        print(sid, "v4 %.2f -> v6 closed-only %.2f | open %d | not-filled %d | guard-enforced %s" % (
            m4["total_usd"], nums[f"{sid}|v6_BASE_failclosed"]["realised_usd"], nums[f"{sid}|v6_BASE_failclosed"]["open_at_data_end"],
            nums[f"{sid}|v6_BASE_failclosed"]["not_filled_delayed_entry"],
            f"{nums[f'{sid}|v6_BASE_failclosed_GUARD']['realised_usd']:.2f} on {nums[f'{sid}|v6_BASE_failclosed_GUARD']['closed_trades']} trades"))
    with open(os.path.join(OUT, "V6_METRICS_BY_STRATEGY.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy_id", "engine_variant", "closed_trades_scored", "realised_usd", "win_rate_pct", "expectancy_usd",
                    "profit_factor", "open_at_data_end (v4: unresolved scored)", "open_unrealised_usd (v4: unresolved usd)",
                    "unresolved_event_quote", "unresolved_event_unrealised_usd", "not_filled_delayed_entry", "guard_rejections",
                    "realised_2023 / 2024", "note"])
        w.writerows(rows)
    with open(os.path.join(OUT, "V6_CHANGED_TRADES.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy_id", "symbol", "signal_bar_open", "side", "v4_reason", "v4_scored_usd", "v6_status", "v6_realised_usd",
                    "v6_unrealised_usd", "v6_exit_deadline_broker", "explanation"])
        w.writerows(changed)
    with open(os.path.join(OUT, "V6_GUARD_REJECTIONS.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["strategy_id", "symbol", "signal_bar_open", "side", "stop_pips", "rejection"]); w.writerows(guard_rows)
    json.dump(nums, open(os.path.join(OUT, "v6_numbers.json"), "w"), indent=1, default=str)
    print("changed trades:", len(changed), "| guard rejections:", len(guard_rows))


if __name__ == "__main__":
    main()
