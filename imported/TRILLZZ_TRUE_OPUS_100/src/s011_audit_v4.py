"""S011 corrected audit on engine v4 (clock exits). Earlier audit outputs (v2/v3) are preserved unchanged.

Writes outputs/v4/: S011_CORRECTED_EVENT_LEDGER_V4.csv, S011_ROBUSTNESS_RESULTS_V4.csv, s011_audit_v4_numbers.json
"""
import csv
import itertools
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, SYMBOLS, PIP
from fxlab.engine import Signal, BASE, STRESS, ZERO
from fxlab import engine_v2 as E2, engine_v4 as E4, tz
from fxlab.strategies.common import Context
from fxlab.strategies import s011_fomc_short_usd as S011
from s011_audit import load_frozen, day_stats, tcdf, DOUBLE, NOTIONAL_CAP, RISK_BUDGET

V4 = os.path.join(ROOT, "outputs", "v4")
Q = timedelta(minutes=15)
NEWS_WINDOW = timedelta(minutes=5)


def deadlines(ctx, sigs):
    return {(g.symbol, g.i): S011._broker_from_ny(ctx.data[g.symbol].ts[g.i].date(), 14, 0) for g in sigs}


def run(ctx, p4, sigs, ea, cost, exclude=()):
    tr = [t for t in E4.simulate_fixed(p4, sigs, cost, "S011", ea)
          if ctx.data[t.symbol].ts[t.entry_i].date() not in set(exclude)]
    days = defaultdict(list)
    for t in tr:
        days[ctx.data[t.symbol].ts[t.entry_i].date()].append(t)
    days = dict(sorted(days.items()))
    dv = [sum(t.pnl_usd for t in v) for v in days.values()]
    n, m, sd, tt = day_stats(dv)
    return tr, days, dv, {"trades": len(tr), "days": len(days), "net_usd": sum(dv),
                          "net_2023": sum(v for d, v in zip(days, dv) if d.year == 2023),
                          "net_2024": sum(v for d, v in zip(days, dv) if d.year == 2024),
                          "day_mean": m, "day_sd": sd, "day_t": tt, "pos_days": sum(1 for v in dv if v > 0),
                          "gross_pips_mean": sum(t.gross_pips for t in tr) / len(tr),
                          "net_pips_mean": sum(t.net_pips_incl_comm for t in tr) / len(tr)}


def combined_floating(ctx, trs):
    times = sorted({ctx.data[t.symbol].ts[k] for t in trs for k in range(t.entry_i, t.exit_i + 1)})
    idx = {s: {x: i for i, x in enumerate(ctx.data[s].ts)} for s in {t.symbol for t in trs}}
    wc = wl = 0.0
    for ts in times:
        fc = fl = 0.0
        for t in trs:
            b = ctx.data[t.symbol]; k = idx[t.symbol].get(ts)
            if k is None or not (t.entry_i <= k <= t.exit_i):
                continue
            if k == t.exit_i:
                fc += t.pnl_usd; fl += t.pnl_usd
            else:
                fc += (b.c[k] - t.entry) / PIP * 0.10 - t.commission_usd
                fl += (b.l[k] - t.entry) / PIP * 0.10 - t.commission_usd
        wc, wl = min(wc, fc), min(wl, fl)
    return wc, wl


def main():
    os.makedirs(V4, exist_ok=True)
    ctx = Context(); p4 = E4.PreparedV4(ctx.data); p2 = E2.Prepared(ctx.data)
    sigs = load_frozen(ctx)
    ea = deadlines(ctx, sigs)
    tr, days, dv, base = run(ctx, p4, sigs, ea, BASE)
    zero = {(t.symbol, t.sig_i): t for t in E4.simulate_fixed(p4, sigs, ZERO, "S011", ea)}
    orig = {(t.symbol, t.sig_i): t for t in E2.simulate_fixed(p2, sigs, BASE, "S011")}  # frozen record engine
    nums = {"engine": E4.ENGINE_VERSION}
    # ---------------- corrected ledger ----------------
    rows, fl = [], {}
    for d, trs in days.items():
        fl[d] = combined_floating(ctx, trs)
    for t in tr:
        b = ctx.data[t.symbol]; d = b.ts[t.entry_i].date()
        ev = ea[(t.symbol, t.sig_i)]
        o = orig[(t.symbol, t.sig_i)]
        o_exit_close = b.ts[o.exit_i] + Q
        ue, ux, uev = tz.to_utc(b.ts[t.entry_i]), tz.to_utc(t.exit_fill_time), tz.to_utc(ev)
        in_win_v4 = abs(t.exit_fill_time - ev) <= NEWS_WINDOW or abs(b.ts[t.entry_i] - ev) <= NEWS_WINDOW
        in_win_v2 = abs(o_exit_close - ev) <= NEWS_WINDOW
        rows.append([d.isoformat(), t.symbol, t.side, 1000, b.ts_str[t.sig_i], ev.strftime("%Y-%m-%d %H:%M"),
                     tz.new_york(uev).strftime("%H:%M"),
                     b.ts[t.entry_i].strftime("%Y-%m-%d %H:%M"), ue.strftime("%Y-%m-%d %H:%M"),
                     tz.new_york(ue).strftime("%Y-%m-%d %H:%M"),
                     t.exit_fill_time.strftime("%Y-%m-%d %H:%M"), ux.strftime("%Y-%m-%d %H:%M"),
                     tz.new_york(ux).strftime("%Y-%m-%d %H:%M"), t.reason, t.missing_slots_in_window,
                     f"{t.entry:.5f}", f"{t.exit:.5f}", t.stop_pips, t.target_pips,
                     f"{t.gross_pips:.2f}", f"{t.gross_pips*0.10:.4f}", f"{t.spread_entry_pips:.2f}", f"{t.slip_pips:.2f}",
                     f"{t.commission_usd:.2f}", "0.00", f"{t.net_pips_incl_comm:.2f}", f"{t.pnl_usd:.4f}",
                     f"{zero[(t.symbol, t.sig_i)].pnl_usd:.4f}",
                     o_exit_close.strftime("%Y-%m-%d %H:%M"), tz.new_york(tz.to_utc(o_exit_close)).strftime("%H:%M"),
                     f"{o.pnl_usd:.4f}", f"{t.pnl_usd - o.pnl_usd:.4f}",
                     "YES" if in_win_v4 else "no", "YES" if in_win_v2 else "no",
                     f"{1000*t.entry:.2f}", f"{t.stop_pips*0.10:.2f}",
                     f"{sum(x.pnl_usd for x in days[d]):.4f}", f"{fl[d][0]:.4f}", f"{fl[d][1]:.4f}", len(days[d]),
                     f"{sum(1000*x.entry for x in days[d]):.2f}"])
    hdr = ["fomc_statement_day", "symbol", "side", "units_0.01lot", "signal_bar_open_broker", "fomc_statement_broker",
           "fomc_statement_new_york", "entry_broker", "entry_utc", "entry_new_york", "exit_fill_broker", "exit_fill_utc",
           "exit_fill_new_york", "exit_reason_v4", "missing_candles_in_window", "entry_px_ask", "exit_px_bid",
           "stop_pips", "target_pips", "gross_pips", "gross_usd", "spread_paid_pips", "slippage_pips", "commission_usd",
           "swap_usd", "net_pips_incl_comm", "net_usd_v4", "zero_cost_usd_v4", "ORIGINAL_v2_exit_fill_broker",
           "ORIGINAL_v2_exit_new_york", "ORIGINAL_v2_net_usd", "change_usd", "fundednext_news_window_v4(+-5min)",
           "fundednext_news_window_ORIGINAL", "gross_notional_usd_0.01lot", "stop_risk_usd_0.01lot", "day_net_usd_v4",
           "day_worst_combined_floating_close", "day_worst_combined_floating_low", "day_simultaneous_positions",
           "day_aggregate_notional_usd"]
    with open(os.path.join(V4, "S011_CORRECTED_EVENT_LEDGER_V4.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
    nums["exit_times_ny"] = sorted({r[12][11:] for r in rows})
    nums["late_exits"] = sum(1 for t in tr if t.reason == "TIME_LATE_MISSING_BAR")
    nums["missing_candle_trades"] = [(r[0], r[1], r[14]) for r in rows if r[14]]
    # ---------------- robustness ----------------
    R = []
    def add(name, kind, r, note=""):
        R.append([name, kind, r["trades"], r["days"], f"{r['net_usd']:.2f}", f"{r['net_2023']:.2f}", f"{r['net_2024']:.2f}",
                  f"{r['day_mean']:.3f}", f"{(r['day_t'] or 0):.3f}", f"{r['pos_days']}/{r['days']}",
                  f"{r['gross_pips_mean']:.2f}", f"{r['net_pips_mean']:.2f}", note])
    add("ORIGINAL frozen record (v2 bar-count exit) - reference", "reference",
        {"trades": 64, "days": 16, "net_usd": 127.11, "net_2023": 49.50, "net_2024": 77.61, "day_mean": 7.944,
         "day_t": 2.216, "pos_days": 11, "gross_pips_mean": 21.99, "net_pips_mean": 19.86},
        "contains the 2024-03-20 14:15 NY exit defect")
    add("Standard costs, CLOCK-CORRECTED (v4 BASE)", "cost", base)
    add("Doubled spreads and slippage (v4)", "cost", run(ctx, p4, sigs, ea, DOUBLE)[3])
    add("Pre-registered STRESS (v4)", "cost", run(ctx, p4, sigs, ea, STRESS)[3])
    add("Zero-cost diagnostic (v4)", "cost", run(ctx, p4, sigs, ea, ZERO)[3], "gross predictability only")
    R.append(["Conservative gap treatment", "gap", "", "", "", "", "", "", "", "", "", "",
              "no S011 trade spans a >60-min hole; the only missing candle (2024-03-20 05:00) is handled by the clock rule"])
    alld = list(days)
    for d in alld:
        add(f"Leave out {d}", "leave-one-out", run(ctx, p4, sigs, ea, BASE, [d])[3])
    l2 = [((a, c), run(ctx, p4, sigs, ea, BASE, [a, c])[3]) for a, c in itertools.combinations(alld, 2)]
    l2s = sorted(l2, key=lambda z: z[1]["net_usd"])
    add(f"Leave-two-out WORST pair {l2s[0][0][0]} + {l2s[0][0][1]}", "leave-two-out", l2s[0][1],
        f"{sum(1 for _, r in l2 if r['net_usd'] > 0)}/{len(l2)} pairs net positive; median "
        f"${sorted(r['net_usd'] for _, r in l2)[len(l2)//2]:.2f}; min day-t {min((r['day_t'] or 0) for _, r in l2):.3f}")
    J, N = date(2024, 6, 12), date(2024, 11, 7)
    add("Exclude 2024-06-12", "event-exclusion", run(ctx, p4, sigs, ea, BASE, [J])[3])
    add("Exclude 2024-11-07", "event-exclusion", run(ctx, p4, sigs, ea, BASE, [N])[3])
    add("Exclude both", "event-exclusion", run(ctx, p4, sigs, ea, BASE, [J, N])[3])
    add("Doubled costs AND exclude both", "combined-worst", run(ctx, p4, sigs, ea, DOUBLE, [J, N])[3])
    acct = E2.account_path(p2, tr, BASE, date(2023, 1, 2), date(2024, 12, 31))
    wc = min(v[0] for v in fl.values()); wl = min(v[1] for v in fl.values())
    R.append(["All positions as ONE $5,000 account (v4 BASE)", "one-account", base["trades"], base["days"],
              f"{acct['end_equity']-5000:.2f}", f"{base['net_2023']:.2f}", f"{base['net_2024']:.2f}",
              f"{base['day_mean']:.3f}", f"{base['day_t']:.3f}", f"{base['pos_days']}/{base['days']}",
              f"{base['gross_pips_mean']:.2f}", f"{base['net_pips_mean']:.2f}",
              f"daily-MTM max DD ${acct['max_dd_usd']:.2f}; worst intraday combined floating ${wc:.2f} close / ${wl:.2f} low; "
              f"max simultaneous {acct['max_concurrent_positions']}; max open stop-risk ${acct['max_open_stop_risk_usd']:.2f}"])
    with open(os.path.join(V4, "S011_ROBUSTNESS_RESULTS_V4.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "type", "trades", "event_days", "net_usd", "net_2023", "net_2024", "day_mean_usd",
                    "day_level_t", "positive_days", "gross_pips_per_trade", "net_pips_per_trade_incl_comm", "note"])
        w.writerows(R)
    nums["acct"] = {k: v for k, v in acct.items() if k != "series"}
    nums["worst_floating"] = [wc, wl]
    # ---------------- statistics ----------------
    n, m, sd, t = day_stats(dv)
    k = sum(1 for v in dv if v > 0)
    ranks = sorted(range(n), key=lambda i: abs(dv[i])); rk = [0] * n
    for r_, i in enumerate(ranks, 1):
        rk[i] = r_
    wplus = sum(rk[i] for i in range(n) if dv[i] > 0)
    dist = [1] + [0] * (n * (n + 1) // 2)
    for r_ in range(1, n + 1):
        for s_ in range(len(dist) - 1, r_ - 1, -1):
            dist[s_] += dist[s_ - r_]
    rng = random.Random(20261120)
    boots = sorted(sum(rng.choice(dv) for _ in range(n)) / n for _ in range(10000))
    nums["stats"] = {"n_days": n, "mean": m, "sd": sd, "t": t, "p_two_sided": 2 * (1 - tcdf(abs(t), n - 1)),
                     "p_one_sided": 1 - tcdf(t, n - 1), "pos_days": k,
                     "sign_p_one": sum(math.comb(n, j) for j in range(k, n + 1)) / 2 ** n,
                     "wilcoxon_Wplus": wplus, "wilcoxon_p_one": sum(dist[wplus:]) / 2 ** n,
                     "boot_ci95": [boots[249], boots[9749]],
                     "year": {str(y): dict(zip(("n", "mean", "sd", "t"), day_stats([v for d, v in zip(days, dv) if d.year == y])))
                              for y in (2023, 2024)},
                     "mde_80": (2.131 + 0.866) * sd / math.sqrt(n), "bonferroni_t": 3.20, "bonferroni_alpha": 0.05 / 36}
    nums["day_net"] = {d.isoformat(): v for d, v in zip(days, dv)}
    nums["day_symbol"] = {d.isoformat(): {x.symbol: x.pnl_usd for x in v} for d, v in days.items()}
    nums["costs"] = {"gross_usd": sum(x.gross_pips * 0.10 for x in tr), "spread_usd": sum(x.spread_entry_pips for x in tr) * 0.10,
                     "slip_usd": sum(x.slip_pips for x in tr) * 0.10, "commission_usd": sum(x.commission_usd for x in tr),
                     "net_usd": sum(x.pnl_usd for x in tr)}
    # ---------------- FundedNext news-window calculation, corrected (per trade, not blanket) ----------------
    def funded(trs, in_win):
        tot = 0.0; affected = 0
        for x in trs:
            if x.pnl_usd > 0 and in_win(x):
                tot += 0.4 * x.pnl_usd; affected += 1
            else:
                tot += x.pnl_usd
        return tot, affected
    win4 = lambda x: abs(x.exit_fill_time - ea[(x.symbol, x.sig_i)]) <= NEWS_WINDOW
    o_tr = list(orig.values())
    win2 = lambda x: abs(ctx.data[x.symbol].ts[x.exit_i] + Q - ea[(x.symbol, x.sig_i)]) <= NEWS_WINDOW
    f4, a4 = funded(tr, win4); f2, a2 = funded(o_tr, win2)
    nums["funded_news"] = {
        "v4": {"net": base["net_usd"], "funded_net_if_fomc_listed": f4, "profitable_trades_in_window": a4,
               "trades_in_window": sum(1 for x in tr if win4(x)), "profitable_trades": sum(1 for x in tr if x.pnl_usd > 0)},
        "original_v2": {"net": sum(x.pnl_usd for x in o_tr), "funded_net_if_fomc_listed": f2,
                        "profitable_trades_in_window": a2, "trades_in_window": sum(1 for x in o_tr if win2(x)),
                        "profitable_trades": sum(1 for x in o_tr if x.pnl_usd > 0)},
        "previous_audit_blanket_figure": 25.938}
    json.dump(nums, open(os.path.join(V4, "s011_audit_v4_numbers.json"), "w"), indent=1, default=str)
    print(json.dumps({k: nums[k] for k in ("exit_times_ny", "late_exits", "missing_candle_trades", "stats", "costs",
                                          "funded_news", "worst_floating")}, indent=1, default=str))
    for r in R:
        print(" | ".join(str(x) for x in r[:10]))


if __name__ == "__main__":
    main()
