"""S011 independent readiness audit. Read-only on frozen S011 inputs; parameters are NOT changed.

Inputs: outputs/signals/S011.csv (frozen; hash verified), DATA/*.csv. Engines v2 (original record) and v3 (corrected
outage handling). Outputs under outputs/:
  S011_COMPLETE_EVENT_LEDGER.csv, S011_ROBUSTNESS_RESULTS.csv, s011_audit/audit_numbers.json
All rows here are DIAGNOSTICS. None selects parameters or replaces the pre-registered batch-2 decision.
"""
import csv
import hashlib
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
from fxlab.engine import Signal, CostModel, BASE, STRESS, ZERO
from fxlab import engine_v2 as E2, engine_v3 as E3, tz
from fxlab.strategies.common import Context

OUT = os.path.join(ROOT, "outputs")
AUD = os.path.join(OUT, "s011_audit")
FROZEN_SIG_SHA = "205fcdf363263da7bd6e8c40f445af5b7c3103086d4a16e71155534aaadb9d4e"
DOUBLE = CostModel("DOUBLE_SPREAD_SLIP", {k: 2 * v for k, v in BASE.spread_pips.items()}, rollover_mult=BASE.rollover_mult,
                   use_recorded_max=True, entry_slip_pips=2 * BASE.entry_slip_pips, stop_slip_pips=2 * BASE.stop_slip_pips,
                   commission_usd_rt=BASE.commission_usd_rt)
NOTIONAL_CAP = 1000.0   # historical internal aggregate gross-notional ceiling (USD)
RISK_BUDGET = 12.50     # historical internal per-trade risk budget (USD)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def tcdf(t, df):
    """Student-t CDF by Simpson integration of the pdf (stdlib only)."""
    c = math.gamma((df + 1) / 2) / (math.sqrt(df * math.pi) * math.gamma(df / 2))
    f = lambda x: c * (1 + x * x / df) ** (-(df + 1) / 2)
    a, b, n = 0.0, abs(t), 20000
    h = (b - a) / n
    s = f(a) + f(b) + sum((4 if k % 2 else 2) * f(a + k * h) for k in range(1, n))
    half = s * h / 3
    return 0.5 + half if t >= 0 else 0.5 - half


def day_stats(vals):
    n = len(vals)
    m = sum(vals) / n
    sd = (sum((v - m) ** 2 for v in vals) / (n - 1)) ** 0.5 if n > 1 else 0.0
    t = m / (sd / math.sqrt(n)) if sd > 0 else None
    return n, m, sd, t


def load_frozen(ctx):
    p = os.path.join(OUT, "signals", "S011.csv")
    assert sha(p) == FROZEN_SIG_SHA, "S011 signal file changed since freeze"
    idx = {s: {t: i for i, t in enumerate(ctx.data[s].ts_str)} for s in SYMBOLS}
    return [Signal(r["symbol"], idx[r["symbol"]][r["signal_bar_open"]], r["side"], int(r["stop_pips"]),
                   int(r["target_pips"]), int(r["max_hold_bars"])) for r in csv.DictReader(open(p))]


def day_of(prep, t):
    return prep.data[t.symbol].ts[t.entry_i].date()


def by_day(prep, trades):
    g = defaultdict(list)
    for t in trades:
        g[day_of(prep, t)].append(t)
    return dict(sorted(g.items()))


def intraday_combined(prep, trades):
    """Bar-by-bar combined floating P&L of all positions open on the day (close-marked and worst-case low-marked)."""
    times = sorted({prep.data[t.symbol].ts[k] for t in trades for k in range(t.entry_i, t.exit_i + 1)})
    worst_close, worst_low, when = 0.0, 0.0, None
    max_open, max_notional = 0, 0.0
    for ts in times:
        fc = fl = 0.0; nopen = 0; notional = 0.0
        for t in trades:
            b = prep.data[t.symbol]
            k = prep_index(prep, t.symbol, ts)
            if k is None or not (t.entry_i <= k <= t.exit_i):
                continue
            nopen += 1; notional += 1000 * t.entry
            if k == t.exit_i:
                fc += t.pnl_usd; fl += t.pnl_usd
            else:
                fc += (b.c[k] - t.entry) / PIP * 0.10 - t.commission_usd
                fl += (b.l[k] - t.entry) / PIP * 0.10 - t.commission_usd
        if fc < worst_close:
            worst_close, when = fc, ts
        worst_low = min(worst_low, fl)
        max_open = max(max_open, nopen); max_notional = max(max_notional, notional)
    return worst_close, worst_low, when, max_open, max_notional


_IDX = {}


def prep_index(prep, s, ts):
    if s not in _IDX:
        _IDX[s] = {t: i for i, t in enumerate(prep.data[s].ts)}
    return _IDX[s].get(ts)


def scenario(prep, sigs, cost, engine="v3", gap_policy="BAR_COUNT", exclude=()):
    if engine == "v2":
        tr = E2.simulate_fixed(prep, sigs, cost, "S011")
    else:
        tr = E3.simulate_fixed(prep, sigs, cost, "S011", gap_policy)
    tr = [t for t in tr if day_of(prep, t) not in set(exclude)]
    days = by_day(prep, tr)
    dv = [sum(t.pnl_usd for t in v) for v in days.values()]
    n, m, sd, tt = day_stats(dv) if len(dv) > 1 else (len(dv), sum(dv), 0, None)
    return tr, days, dv, {"trades": len(tr), "days": len(days), "net_usd": sum(dv),
                          "net_2023": sum(v for d, v in zip(days, dv) if d.year == 2023),
                          "net_2024": sum(v for d, v in zip(days, dv) if d.year == 2024),
                          "day_mean": m, "day_sd": sd, "day_t": tt, "pos_days": sum(1 for v in dv if v > 0),
                          "gross_pips_mean": sum(t.gross_pips for t in tr) / len(tr) if tr else 0,
                          "net_pips_mean": sum(t.net_pips_incl_comm for t in tr) / len(tr) if tr else 0}


def main():
    os.makedirs(AUD, exist_ok=True)
    ctx = Context(); prep = E2.Prepared(ctx.data)
    sigs = load_frozen(ctx)
    nums = {}
    # ---------- original (v2) vs corrected (v3) ----------
    tr2 = E2.simulate_fixed(prep, sigs, BASE, "S011")
    tr3 = E3.simulate_fixed(prep, sigs, BASE, "S011")
    diffs = [(a.symbol, a.entry_i, a.pnl_usd, b.pnl_usd) for a, b in zip(tr2, tr3) if abs(a.pnl_usd - b.pnl_usd) > 1e-12
             or a.exit_i != b.exit_i]
    nums["v2_vs_v3_identical"] = not diffs and len(tr2) == len(tr3)
    nums["any_trade_crossed_gap"] = any(t.crossed_gap or t.entry_after_gap for t in tr3)
    nums["any_trade_stale_fill_bar"] = any(E2.stale(prep.data[t.symbol], t.entry_i) for t in tr3)
    zero3 = {(t.symbol, t.entry_i): t for t in E3.simulate_fixed(prep, sigs, ZERO, "S011")}
    # ---------- event ledger ----------
    rows = []
    days = by_day(prep, tr3)
    day_info = {}
    for d, trs in days.items():
        wc, wl, when, mo, mn = intraday_combined(prep, trs)
        day_info[d] = {"net": sum(t.pnl_usd for t in trs), "gross_usd": sum(t.gross_pips * 0.10 for t in trs),
                       "worst_close": wc, "worst_low": wl, "when": when, "max_open": mo, "max_notional": mn}
    for t in tr3:
        b = prep.data[t.symbol]
        d = day_of(prep, t)
        te, tx = b.ts[t.entry_i], b.ts[t.exit_i] + timedelta(minutes=15)  # exit at the CLOSE of the exit bar
        ue, ux = tz.to_utc(te), tz.to_utc(b.ts[t.exit_i]) + timedelta(minutes=15)
        crosses_rollover = tx.date() != te.date() or tx.hour >= 23
        z = zero3[(t.symbol, t.entry_i)]
        rows.append([
            d.isoformat(), t.symbol, t.side, 1000, b.ts_str[t.sig_i],
            te.strftime("%Y-%m-%d %H:%M"), ue.strftime("%Y-%m-%d %H:%M"), tz.new_york(ue).strftime("%Y-%m-%d %H:%M"),
            tx.strftime("%Y-%m-%d %H:%M"), ux.strftime("%Y-%m-%d %H:%M"), tz.new_york(ux).strftime("%Y-%m-%d %H:%M"),
            t.max_hold, f"{t.entry:.5f}", f"{t.exit:.5f}", t.stop_pips, t.target_pips, t.reason,
            f"{t.gross_pips:.2f}", f"{t.gross_pips*0.10:.4f}", f"{t.spread_entry_pips:.2f}",
            f"{t.slip_pips:.2f}", f"{t.commission_usd:.2f}", "0.00", f"{t.net_pips_incl_comm:.2f}", f"{t.pnl_usd:.4f}",
            f"{z.pnl_usd:.4f}", "none" if not (t.crossed_gap or t.entry_after_gap) else "CROSSED_DATA_HOLE",
            "no" if not crosses_rollover else "YES", f"{1000*t.entry:.2f}", f"{t.stop_pips*0.10:.2f}",
            f"{day_info[d]['net']:.4f}", f"{day_info[d]['worst_close']:.4f}", f"{day_info[d]['worst_low']:.4f}",
            day_info[d]["max_open"], f"{day_info[d]['max_notional']:.2f}"])
    hdr = ["fomc_statement_day", "symbol", "side", "units_0.01lot", "signal_bar_open_broker",
           "entry_broker", "entry_utc", "entry_new_york", "exit_broker(bar_close)", "exit_utc", "exit_new_york",
           "max_hold_bars", "entry_px_ask", "exit_px_bid", "stop_pips", "target_pips", "exit_reason",
           "gross_pips_bid_to_bid", "gross_usd", "spread_paid_pips", "slippage_pips", "commission_usd",
           "swap_usd(none:no_rollover_crossed)", "net_pips_incl_comm", "net_usd", "zero_cost_usd_check",
           "gap_treatment", "crosses_broker_rollover", "gross_notional_usd_0.01lot", "stop_risk_usd_0.01lot",
           "day_net_usd_all4", "day_worst_combined_floating_usd_close_marked", "day_worst_combined_floating_usd_low_marked",
           "day_max_simultaneous_positions", "day_max_aggregate_notional_usd"]
    with open(os.path.join(OUT, "S011_COMPLETE_EVENT_LEDGER.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
    nums["ledger_rows"] = len(rows)
    nums["swap_crossings"] = sum(1 for r in rows if r[27] == "YES")
    nums["costs"] = {"spread_pips_total": sum(t.spread_entry_pips for t in tr3), "slip_pips_total": sum(t.slip_pips for t in tr3),
                     "commission_usd_total": sum(t.commission_usd for t in tr3),
                     "gross_usd_total": sum(t.gross_pips * 0.10 for t in tr3), "net_usd_total": sum(t.pnl_usd for t in tr3)}
    nums["days"] = {d.isoformat(): {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in i.items()}
                    for d, i in day_info.items()}
    nums["per_day_symbol"] = {d.isoformat(): {t.symbol: {"net": t.pnl_usd, "gross": t.gross_pips * 0.10,
                                                         "cost": t.gross_pips * 0.10 - t.pnl_usd} for t in trs}
                              for d, trs in days.items()}
    # ---------- robustness ----------
    R = []
    def add(name, kind, res, note=""):
        R.append([name, kind, res["trades"], res["days"], f"{res['net_usd']:.2f}", f"{res['net_2023']:.2f}",
                  f"{res['net_2024']:.2f}", f"{res['day_mean']:.3f}", f"{(res['day_t'] or 0):.2f}",
                  f"{res['pos_days']}/{res['days']}", f"{res['gross_pips_mean']:.2f}", f"{res['net_pips_mean']:.2f}", note])
    allfomc = list(days)
    _, _, dv_base, r_base = scenario(prep, sigs, BASE)
    add("ORIGINAL frozen record (engine v2, BASE)", "reference", scenario(prep, sigs, BASE, "v2")[3],
        "batch-2 pre-registered result; unchanged")
    add("Standard execution costs (engine v3, BASE)", "cost", r_base, "corrected outage handling; identical to v2 for S011")
    add("Doubled spreads and slippage (v3)", "cost", scenario(prep, sigs, DOUBLE)[3], "spreads x2, entry/stop slip x2, commission unchanged")
    add("Pre-registered STRESS costs (v3)", "cost", scenario(prep, sigs, STRESS)[3], "batch-2 STRESS model")
    add("Conservative gap treatment (v3 CONSERVATIVE)", "gap", scenario(prep, sigs, BASE, gap_policy="CONSERVATIVE")[3],
        "close at first available open after any hole + 1 pip; no S011 trade touches a hole")
    for d in allfomc:
        add(f"Leave out {d}", "leave-one-out", scenario(prep, sigs, BASE, exclude=[d])[3])
    l2 = []
    for a, c in itertools.combinations(allfomc, 2):
        l2.append(((a, c), scenario(prep, sigs, BASE, exclude=[a, c])[3]))
    l2s = sorted(l2, key=lambda z: z[1]["net_usd"])
    worst = l2s[0]
    add(f"Leave-two-out WORST pair ({worst[0][0]}, {worst[0][1]})", "leave-two-out", worst[1],
        f"of {len(l2)} pairs: {sum(1 for _, r in l2 if r['net_usd'] > 0)} net positive; median net "
        f"${sorted(r['net_usd'] for _, r in l2)[len(l2)//2]:.2f}; min day-t {min((r['day_t'] or 0) for _, r in l2):.2f}")
    add(f"Leave-two-out MEDIAN pair ({l2s[len(l2s)//2][0][0]}, {l2s[len(l2s)//2][0][1]})", "leave-two-out", l2s[len(l2s)//2][1])
    J, N = date(2024, 6, 12), date(2024, 11, 7)
    add("Exclude 2024-06-12 (CPI same day)", "event-exclusion", scenario(prep, sigs, BASE, exclude=[J])[3])
    add("Exclude 2024-11-07 (day after US election)", "event-exclusion", scenario(prep, sigs, BASE, exclude=[N])[3])
    add("Exclude both 2024-06-12 and 2024-11-07", "event-exclusion", scenario(prep, sigs, BASE, exclude=[J, N])[3])
    add("Doubled costs AND exclude both", "combined-worst", scenario(prep, sigs, DOUBLE, exclude=[J, N])[3],
        "joint worst case of the requested diagnostics")
    acct = E2.account_path(prep, tr3, BASE, date(2023, 1, 2), date(2024, 12, 31))
    worst_intraday = min(i["worst_close"] for i in day_info.values())
    worst_intraday_low = min(i["worst_low"] for i in day_info.values())
    R.append(["All simultaneous positions as ONE $5,000 account (v3 BASE)", "one-account", r_base["trades"], r_base["days"],
              f"{acct['end_equity']-5000:.2f}", f"{r_base['net_2023']:.2f}", f"{r_base['net_2024']:.2f}",
              f"{r_base['day_mean']:.3f}", f"{(r_base['day_t'] or 0):.2f}", f"{r_base['pos_days']}/{r_base['days']}",
              f"{r_base['gross_pips_mean']:.2f}", f"{r_base['net_pips_mean']:.2f}",
              f"daily-MTM max DD ${acct['max_dd_usd']:.2f} ({acct['max_dd_pct']:.2f}%); worst intraday combined floating "
              f"${worst_intraday:.2f} close-marked / ${worst_intraday_low:.2f} bar-low-marked; max simultaneous "
              f"{acct['max_concurrent_positions']}; max open stop-risk ${acct['max_open_stop_risk_usd']:.2f}; max aggregate "
              f"notional ${max(i['max_notional'] for i in day_info.values()):.2f}"])
    with open(os.path.join(OUT, "S011_ROBUSTNESS_RESULTS.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["scenario", "type", "trades", "event_days", "net_usd", "net_2023", "net_2024", "day_mean_usd",
                    "day_level_t", "positive_days", "gross_pips_per_trade", "net_pips_per_trade_incl_comm", "note"])
        w.writerows(R)
    nums["robustness_rows"] = len(R)
    nums["l2_positive"] = sum(1 for _, r in l2 if r["net_usd"] > 0); nums["l2_total"] = len(l2)
    nums["acct"] = {k: v for k, v in acct.items() if k != "series"}
    nums["worst_intraday_close"] = worst_intraday; nums["worst_intraday_low"] = worst_intraday_low
    # ---------- statistics on independent event days ----------
    n, m, sd, t = day_stats(dv_base)
    p_two = 2 * (1 - tcdf(abs(t), n - 1)); p_one = 1 - tcdf(t, n - 1)
    k = sum(1 for v in dv_base if v > 0)
    sign_p_one = sum(math.comb(n, j) for j in range(k, n + 1)) / 2 ** n
    ranks = sorted(range(n), key=lambda i: abs(dv_base[i]))
    rk = [0] * n
    for r_, i in enumerate(ranks, 1):
        rk[i] = r_
    wplus = sum(rk[i] for i in range(n) if dv_base[i] > 0)
    dist = [0] * (n * (n + 1) // 2 + 1)
    dist[0] = 1
    for r_ in range(1, n + 1):
        for s_ in range(len(dist) - 1, r_ - 1, -1):
            dist[s_] += dist[s_ - r_]
    w_p_one = sum(dist[wplus:]) / 2 ** n
    rng = random.Random(20261120)
    boots = sorted(sum(rng.choice(dv_base) for _ in range(n)) / n for _ in range(10000))
    yr = {y: day_stats([v for d, v in zip(days, dv_base) if d.year == y]) for y in (2023, 2024)}
    n_cfg = 36
    nums["stats"] = {"n_days": n, "mean": m, "sd": sd, "t": t, "p_two_sided": p_two, "p_one_sided": p_one,
                     "sign_k": k, "sign_p_one": sign_p_one, "wilcoxon_Wplus": wplus, "wilcoxon_p_one": w_p_one,
                     "boot_ci95": [boots[249], boots[9749]], "boot_p_mean_le0": sum(1 for x in boots if x <= 0) / len(boots),
                     "year": {str(y): {"n": a[0], "mean": a[1], "sd": a[2], "t": a[3]} for y, a in yr.items()},
                     "bonferroni_alpha_two": 0.05 / n_cfg, "bonferroni_t": 3.20, "n_cfg": n_cfg,
                     "trade_level_t_reported": 4.00,
                     "mde_80pct_power_usd_per_day": (2.131 + 0.866) * sd / math.sqrt(n)}
    # ---------- notional / risk budget ----------
    nl = []
    for d, trs in days.items():
        agg = sum(1000 * t.entry for t in trs)
        nl.append({"day": d.isoformat(), "agg_notional_001": agg, "agg_notional_004": 4 * agg,
                   "max_single_001": max(1000 * t.entry for t in trs),
                   "risks_001": [round(t.stop_pips * 0.10, 2) for t in trs],
                   "risks_004": [round(t.stop_pips * 0.40, 2) for t in trs],
                   "per_symbol_notional_001": {t.symbol: round(1000 * t.entry, 2) for t in trs}})
    nums["notional"] = nl
    nums["notional_summary"] = {
        "days_agg_001_over_cap": sum(1 for x in nl if x["agg_notional_001"] > NOTIONAL_CAP),
        "trades_single_001_over_cap": sum(1 for t in tr3 if 1000 * t.entry > NOTIONAL_CAP),
        "trades_risk_001_over_budget": sum(1 for t in tr3 if t.stop_pips * 0.10 > RISK_BUDGET),
        "trades_risk_004_over_budget": sum(1 for t in tr3 if t.stop_pips * 0.40 > RISK_BUDGET),
        "agg_001_range": [min(x["agg_notional_001"] for x in nl), max(x["agg_notional_001"] for x in nl)],
        "agg_004_range": [min(x["agg_notional_004"] for x in nl), max(x["agg_notional_004"] for x in nl)],
        "single_001_by_symbol": {s: [round(min(1000 * t.entry for t in tr3 if t.symbol == s), 2),
                                     round(max(1000 * t.entry for t in tr3 if t.symbol == s), 2)] for s in SYMBOLS},
        "stop_pips_range": [min(t.stop_pips for t in tr3), max(t.stop_pips for t in tr3)]}
    # ---------- FundedNext-style replay (rules from help.fundednext.com, read 2026-11-20) ----------
    fn = {}
    for lots in (0.01, 0.04):
        sc = lots / 0.01
        worst_day_floating = min(i["worst_low"] for i in day_info.values()) * sc
        win_usd = sum(t.pnl_usd for t in tr3 if t.pnl_usd > 0) * sc
        loss_usd = sum(t.pnl_usd for t in tr3 if t.pnl_usd <= 0) * sc
        fn[str(lots)] = {"net_usd": (win_usd + loss_usd), "worst_intraday_floating_low_marked": worst_day_floating,
                         "daily_limit_4pct": 200.0, "max_loss_8pct": 400.0, "funded_risk_3pct": 150.0,
                         "max_open_stop_risk": acct["max_open_stop_risk_usd"] * sc,
                         "max_dd_daily_mtm": acct["max_dd_usd"] * sc,
                         "funded_net_if_fomc_is_listed_news (wins x0.4)": win_usd * 0.4 + loss_usd,
                         "years_to_8pct_target_at_observed_rate": 400.0 / ((win_usd + loss_usd) / 2) if win_usd + loss_usd > 0 else None}
    nums["fundednext"] = fn
    nums["entry_server_time_note"] = "entries at broker 01:00 (all 64 trades)"
    nums["hashes"] = {"S011.csv": FROZEN_SIG_SHA, "engine_v3.py": sha(os.path.join(ROOT, "src/fxlab/engine_v3.py")),
                      "S011_COMPLETE_EVENT_LEDGER.csv": sha(os.path.join(OUT, "S011_COMPLETE_EVENT_LEDGER.csv")),
                      "S011_ROBUSTNESS_RESULTS.csv": sha(os.path.join(OUT, "S011_ROBUSTNESS_RESULTS.csv"))}
    with open(os.path.join(AUD, "audit_numbers.json"), "w") as f:
        json.dump(nums, f, indent=1, default=str)
    print(json.dumps({k: nums[k] for k in ("v2_vs_v3_identical", "any_trade_crossed_gap", "any_trade_stale_fill_bar",
                                          "swap_crossings", "costs", "stats", "notional_summary", "fundednext",
                                          "l2_positive", "l2_total", "worst_intraday_close", "worst_intraday_low")},
                     indent=1, default=str))
    for r in R:
        print(" | ".join(str(x) for x in r[:10]))


if __name__ == "__main__":
    main()
