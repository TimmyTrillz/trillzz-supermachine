"""Regression: every frozen primary signal file re-simulated under engines v1, v2, v3 and v4 (clock exits).

Old results are not modified; v1/v2 numbers are recomputed from the unchanged frozen engines and cross-checked against
the recorded batch JSONs. Outputs (outputs/v4/):
  REGRESSION_SUMMARY.csv        per strategy x engine x cost: trades, 2023, 2024, total, gross/net pips
  REGRESSION_CHANGED_TRADES.csv every trade whose exit time, reason or P&L differs between v3 and v4 (all cost models),
                                plus v1/v2 values
  signals/S###.csv              the same frozen signals with an added exit_deadline_broker column (v4 clock semantics)
  regression_numbers.json
"""
import csv
import json
import os
import sys
from collections import defaultdict
from datetime import timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, SYMBOLS
from fxlab.engine import Signal, BASE, STRESS, ZERO, simulate_fixed as sim1
from fxlab import engine_v2 as E2, engine_v3 as E3, engine_v4 as E4
from fxlab.strategies.common import Context
from fxlab.strategies import s011_fomc_short_usd as S011

OUT = os.path.join(ROOT, "outputs")
V4 = os.path.join(OUT, "v4")
IDS = ["S001", "S002", "S003", "S005", "S006", "S007", "S008", "S009", "S010", "S011", "S012", "S013"]
Q = timedelta(minutes=15)


def load(ctx, sid):
    idx = {s: {t: i for i, t in enumerate(ctx.data[s].ts_str)} for s in SYMBOLS}
    return [Signal(r["symbol"], idx[r["symbol"]][r["signal_bar_open"]], r["side"], int(r["stop_pips"]),
                   int(r["target_pips"]), int(r["max_hold_bars"]))
            for r in csv.DictReader(open(os.path.join(OUT, "signals", f"{sid}.csv")))]


def s011_deadlines(ctx, sigs):
    """Explicit FOMC statement deadlines from the public calendar (frozen S011 module function, unchanged)."""
    out = {}
    for g in sigs:
        d = ctx.data[g.symbol].ts[g.i].date()
        assert d in S011.FOMC_DAYS
        out[(g.symbol, g.i)] = S011._broker_from_ny(d, 14, 0)
    return out


def agg(ctx, tr):
    y = lambda t: ctx.data[t.symbol].ts[t.entry_i].year
    g = [getattr(t, "gross_pips", None) for t in tr]
    return {"n": len(tr), "net_2023": sum(t.pnl_usd for t in tr if y(t) == 2023),
            "net_2024": sum(t.pnl_usd for t in tr if y(t) == 2024), "net": sum(t.pnl_usd for t in tr),
            "gross_pips_mean": (sum(g) / len(g)) if tr and g[0] is not None else None,
            "net_pips_incl_comm_mean": sum(t.pnl_pips - t_comm(t) for t in tr) / len(tr) if tr else None}


def t_comm(t):
    return getattr(t, "commission_usd", 0.07 if True else 0) / 0.10 if hasattr(t, "commission_usd") else 0.7


def main():
    os.makedirs(os.path.join(V4, "signals"), exist_ok=True)
    ctx = Context()
    p2 = E2.Prepared(ctx.data)
    p4 = E4.PreparedV4(ctx.data)
    summary, changed, nums = [], [], {"strategies": {}}
    rec1 = json.load(open(os.path.join(OUT, "batches", "batch1_results.json")))["results"]
    rec2 = json.load(open(os.path.join(OUT, "batches", "batch2_results.json")))["results"]
    for sid in IDS:
        sigs = load(ctx, sid)
        ea = s011_deadlines(ctx, sigs) if sid == "S011" else None
        if ea:  # assert the clock rule reproduces the calendar deadline for every S011 signal
            for g in sigs:
                d = E4.add_market_slots(ctx.data[g.symbol].ts[g.i] + Q, g.max_hold)
                assert d == ea[(g.symbol, g.i)], (sid, g, d, ea[(g.symbol, g.i)])
        # v4 signal file with explicit deadline column
        with open(os.path.join(V4, "signals", f"{sid}.csv"), "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["strategy_id", "symbol", "signal_bar_open", "side", "stop_pips", "target_pips", "max_hold_bars",
                        "exit_deadline_broker"])
            for g in sigs:
                d = ea[(g.symbol, g.i)] if ea else E4.add_market_slots(ctx.data[g.symbol].ts[g.i] + Q, g.max_hold)
                w.writerow([sid, g.symbol, ctx.data[g.symbol].ts_str[g.i], g.side, g.stop_pips, g.target_pips,
                            g.max_hold, d.strftime("%Y.%m.%d %H:%M:%S")])
        st = {}
        for cost in (BASE, STRESS, ZERO):
            t1 = sim1(ctx.data, sigs, cost, sid)
            t2 = E2.simulate_fixed(p2, sigs, cost, sid)
            t3 = E3.simulate_fixed(p2, sigs, cost, sid)
            t4 = E4.simulate_fixed(p4, sigs, cost, sid, ea)
            for eng, tr in (("v1", t1), ("v2", t2), ("v3", t3), ("v4", t4)):
                a = {"n": len(tr), "net_2023": sum(t.pnl_usd for t in tr if ctx.data[t.symbol].ts[t.entry_i].year == 2023),
                     "net_2024": sum(t.pnl_usd for t in tr if ctx.data[t.symbol].ts[t.entry_i].year == 2024),
                     "net": sum(t.pnl_usd for t in tr)}
                st[(eng, cost.name)] = a
                summary.append([sid, eng, cost.name, a["n"], f"{a['net_2023']:.2f}", f"{a['net_2024']:.2f}", f"{a['net']:.2f}"])
            k1 = {(t.symbol, t.sig_i): t for t in t1}; k2 = {(t.symbol, t.sig_i): t for t in t2}
            k3 = {(t.symbol, t.sig_i): t for t in t3}; k4 = {(t.symbol, t.sig_i): t for t in t4}
            for key in sorted(set(k3) | set(k4), key=lambda z: (ctx.data[z[0]].ts[z[1]], z[0])):
                a, b_ = k3.get(key), k4.get(key)
                if a and b_ and a.exit_i == b_.exit_i and abs(a.pnl_usd - b_.pnl_usd) < 1e-9 and a.entry_i == b_.entry_i:
                    continue
                bb = ctx.data[key[0]]
                why = ("trade only in " + ("v3" if a and not b_ else "v4")) if not (a and b_) else (
                    "deadline bar missing -> late exit at first observable open" if b_.reason == "TIME_LATE_MISSING_BAR" else
                    "missing candle(s) in window: clock exit earlier than bar count" if (b_.missing_slots_in_window or 0) > 0 and b_.exit_i < a.exit_i else
                    "entry bar missing -> later observable fill" if b_.entry_late else
                    "v3 data-hole/stop path differs" )
                o = lambda t: (bb.ts_str[t.exit_i], t.reason, f"{t.pnl_usd:.4f}") if t else ("", "", "")
                changed.append([sid, cost.name, key[0], bb.ts_str[key[1]],
                                *o(k1.get(key)), *o(k2.get(key)), *o(a),
                                *(o(b_)), b_.exit_deadline.strftime("%Y.%m.%d %H:%M") if b_ else "",
                                f"{(b_.pnl_usd if b_ else 0) - (a.pnl_usd if a else 0):.4f}", why])
        # cross-check recorded numbers
        rec = rec1.get(sid) or rec2.get(sid)
        if sid in rec1:
            r_base = rec1[sid]["BASE"]["2023"]["net_usd"] + rec1[sid]["BASE"]["2024"]["net_usd"]
            assert abs(r_base - st[("v1", "BASE")]["net"]) < 0.01, (sid, r_base, st[("v1", "BASE")])
        else:
            r_base = rec2[sid]["BASE"]["ALL"]["net_usd"]
            assert abs(r_base - st[("v2", "BASE")]["net"]) < 0.01, (sid, r_base, st[("v2", "BASE")])
        nums["strategies"][sid] = {f"{e}_{c}": v for (e, c), v in st.items()}
        print(f"{sid}: BASE v1 {st[('v1','BASE')]['net']:.2f} v2 {st[('v2','BASE')]['net']:.2f} v3 {st[('v3','BASE')]['net']:.2f} "
              f"v4 {st[('v4','BASE')]['net']:.2f} | changed v3->v4 BASE trades: "
              f"{sum(1 for r in changed if r[0]==sid and r[1]=='BASE')}")
    with open(os.path.join(V4, "REGRESSION_SUMMARY.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["strategy_id", "engine", "cost_model", "trades", "net_usd_2023", "net_usd_2024", "net_usd_total"])
        w.writerows(summary)
    with open(os.path.join(V4, "REGRESSION_CHANGED_TRADES.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy_id", "cost_model", "symbol", "signal_bar_open",
                    "v1_exit_bar", "v1_reason", "v1_pnl_usd", "v2_exit_bar", "v2_reason", "v2_pnl_usd",
                    "v3_exit_bar", "v3_reason", "v3_pnl_usd", "v4_exit_bar", "v4_reason", "v4_pnl_usd",
                    "v4_exit_deadline_broker", "pnl_change_v3_to_v4", "cause"])
        w.writerows(changed)
    nums["changed_rows"] = len(changed)
    nums["changed_by_cause_BASE"] = defaultdict(int)
    for r in changed:
        if r[1] == "BASE":
            nums["changed_by_cause_BASE"][r[-1]] += 1
    json.dump(nums, open(os.path.join(V4, "regression_numbers.json"), "w"), indent=1, default=str)
    print("changed rows (all cost models):", len(changed), dict(nums["changed_by_cause_BASE"]))


if __name__ == "__main__":
    main()
