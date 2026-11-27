"""Replay all frozen strategies under P0/P1/P2 with engine v8 (design sealed in outputs/v8/V8_RISK_POLICY_PREREGISTRATION.md).

Grid: scenario {P0,P1,P2} x sizing {FIXED_MIN (primary), RISK_BUDGET (sizing scenario)} x cost {BASE (primary),
STRESS (sensitivity), ZERO (gross diagnostic)}. Strategy rules and frozen signal files are unchanged. S008 appears three
times: the frozen file (INVALID_FOR_REGISTERED_STRATEGY), the post-defect reconstruction S008R (primary correction)
and S008R_V1CMP (sensitivity). Writes outputs/RISK_COMPLIANT_REPLAY.csv, outputs/v8/replay_numbers.json.
Historical development-data results; not forecasts, not income.
"""
import csv
import json
import math
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fxlab.data import ROOT, SYMBOLS
from fxlab.engine import Signal, BASE, STRESS, ZERO
from fxlab import engine_v4 as E4, engine_v8 as E8
from fxlab.portfolio_policy_v7 import BASKET_STRATEGIES
from fxlab.engine_v7 import Intent
from fxlab.strategies.common import Context
from fxlab.strategies import s011_fomc_short_usd as S011
from fxlab.target_math import p_hit_within  # AMENDMENT RA2 (disclosed): time-limited version added

OUT = os.path.join(ROOT, "outputs")
IDS = ["S001", "S002", "S003", "S005", "S006", "S007", "S008", "S008R", "S008R_V1CMP", "S009", "S010", "S011", "S012", "S013"]
YEARS, TARGET, OVERALL_STOP = 2.0, 400.0, 150.0
STATUS = {"S008": "INVALID_FOR_REGISTERED_STRATEGY (frozen file: 42/82 one-leg groups)",
          "S008R": "POST_DEFECT_CORRECTION (not a new discovery; not promotable)",
          "S008R_V1CMP": "SENSITIVITY of the S008 correction (v1 same-bar comparison)",
          "S011": "RESEARCH ONLY"}


def load(ctx, sid):
    path = (os.path.join(OUT, "v8", "signals", f"{sid}.csv") if sid.startswith("S008R") else os.path.join(OUT, "signals", f"{sid}.csv"))
    idx = {s: {t: i for i, t in enumerate(ctx.data[s].ts_str)} for s in SYMBOLS}
    return [Signal(r["symbol"], idx[r["symbol"]][r["signal_bar_open"]], r["side"], int(r["stop_pips"]), int(r["target_pips"]),
                   int(r["max_hold_bars"])) for r in csv.DictReader(open(path))]


def intents(sid, sigs, ctx, ea):
    basket = sid in BASKET_STRATEGIES or sid.startswith("S008R")
    out = []
    for g in sigs:
        t = ctx.data[g.symbol].ts[g.i]
        if basket:
            out.append(Intent(sid, t.isoformat(), "ALL_OR_NONE", g, 0.01, (ea or {}).get((g.symbol, g.i))))
        else:
            out.append(Intent(sid, f"{g.symbol}@{t.isoformat()}", "INDEPENDENT", g, 0.01, (ea or {}).get((g.symbol, g.i))))
    return out


def unit_key(o):
    it = o["intent"]
    return (it.basket_id,) if it.policy == "ALL_OR_NONE" else (it.basket_id, it.signal.symbol)


def concurrency(prep, outs):
    ev = []
    for o in outs:
        if o["status"] not in E8.LIVE:
            continue
        r = o["path"]; b = prep.data[r.symbol]
        t0 = o["decision_time"]
        if o["liquidated_at"]:
            from datetime import datetime
            t1 = datetime.fromisoformat(o["liquidated_at"])
        elif o["status"] == "CLOSED":
            t1 = b.ts[r.exit_i]
        elif o["status"] == "UNRESOLVED_EVENT_QUOTE":
            t1 = r.exit_deadline
        else:
            t1 = b.ts[-1]
        ev.append((t0, 1, o)); ev.append((t1, 0, o))
    n = rk = mg = 0.0; mx = [0.0, 0.0, 0.0]
    for t, kind, o in sorted(ev, key=lambda e: (e[0], e[1])):
        s = 1 if kind == 1 else -1
        n += s * o["notional_usd"]; rk += s * o["risk_usd"]; mg += s * o["margin_usd"]
        mx = [max(mx[0], n), max(mx[1], rk), max(mx[2], mg)]
    return mx


def p_hit(mu, sd, up=TARGET, down=OVERALL_STOP):
    """P(reach +up before -down) for Brownian motion with annual drift mu and vol sd (illustrative only)."""
    if sd <= 0:
        return None
    if abs(mu) < 1e-12:
        return down / (up + down)
    a = 2 * mu / sd ** 2
    # AMENDMENT RA1 (disclosed, after the first run crashed with OverflowError; numerics only, design unchanged):
    # for strongly negative drift both exponentials overflow; the ratio then equals exp(a*up) to machine precision.
    if -a * (up + down) > 700:
        return math.exp(a * up)
    return (1 - math.exp(-a * down)) / (1 - math.exp(-a * (up + down)))


def stats(outs):
    done = [o for o in outs if o["realised_usd"] is not None and o["status"] in ("CLOSED", "LIQUIDATED_DAILY_STOP", "LIQUIDATED_OVERALL_STOP")]
    v = [o["realised_usd"] for o in done]
    units = Counter()
    for o in done:
        units[unit_key(o)] += o["realised_usd"]
    u = list(units.values())
    gw = sum(x for x in v if x > 0); gl = -sum(x for x in v if x < 0)
    tot = sum(v); n = len(u)
    sd_u = (sum((x - tot / n) ** 2 for x in u) / (n - 1)) ** 0.5 if n > 1 else 0.0
    t = (tot / n) / (sd_u / math.sqrt(n)) if n > 1 and sd_u > 0 else None
    mu = tot / YEARS; sd_a = sd_u * math.sqrt(n / YEARS) if n else 0.0
    ci = (tot - 1.96 * sd_u * math.sqrt(n), tot + 1.96 * sd_u * math.sqrt(n)) if n > 1 else (None, None)
    lo_mu = ci[0] / YEARS if ci[0] is not None else None
    return {"trades_done": len(v), "units_done": n, "realised": tot, "win_rate": (100 * sum(1 for x in v if x > 0) / len(v)) if v else None,
            "pf": (gw / gl) if gl > 0 else None, "unit_t": t, "ci_lo": ci[0], "ci_hi": ci[1], "mu_year": mu, "sd_year": sd_a,
            "years_to_400": (TARGET / mu) if mu > 0 else None, "years_to_400_at_ci_lo": (TARGET / lo_mu) if lo_mu and lo_mu > 0 else None,
            "p_400_before_minus150": p_hit(mu, sd_a) if n > 1 else None,
            "p_400_within_24m": p_hit_within(mu, sd_a, 2.0, paths=2000) if n > 1 else None}


def f2(x):
    return "" if x is None else f"{x:.2f}"


def main():
    os.makedirs(os.path.join(OUT, "v8"), exist_ok=True)
    ctx = Context(); prep = E4.PreparedV4(ctx.data)
    rows, nums = [], {}
    for sid in IDS:
        sigs = load(ctx, sid)
        ea = ({(g.symbol, g.i): S011._broker_from_ny(ctx.data[g.symbol].ts[g.i].date(), 14, 0) for g in sigs} if sid == "S011" else None)
        ints = intents(sid, sigs, ctx, ea)
        for scen, cap in E8.SCENARIOS.items():
            for sizing in ("FIXED_MIN", "RISK_BUDGET"):
                res = {}
                for cost in (BASE, STRESS, ZERO):
                    pol = E8.RiskPolicyV8(scen, cap, sizing=sizing)
                    outs, acct = E8.run(prep, ints, cost, pol)
                    res[cost.name] = (outs, acct)
                outs, acct = res["BASE"]
                st = stats(outs); sts = stats(res["STRESS"][0]); stz = stats(res["ZERO_DIAGNOSTIC"][0])
                rej = Counter(o["reason"] for o in outs if o["status"] in ("REJECTED", "NOT_FILLED"))
                live = [o for o in outs if o["status"] in E8.LIVE]
                bas = {}
                for o in outs:
                    if o["intent"].policy == "ALL_OR_NONE":
                        bas.setdefault(o["intent"].basket_id, set()).add(o["status"] in E8.LIVE)
                b_adm = sum(1 for v in bas.values() if v == {True}); b_rej = sum(1 for v in bas.values() if v == {False})
                b_partial = sum(1 for v in bas.values() if len(v) > 1)
                minlot_block = sum(c for r, c in rej.items() if r in ("REJECTED_NOTIONAL_CAP", "REJECTED_BASKET_NOTIONAL_CAP"))
                mx = concurrency(prep, outs)
                opn = [o for o in outs if o["status"] == "OPEN_AT_DATA_END"]
                liq = [o for o in outs if o["status"].startswith("LIQUIDATED")]
                halts = Counter(h["type"] for h in acct["halts"])
                lots = Counter(o["lots"] for o in live)
                rows.append([sid, STATUS.get(sid, "REJECTED (frozen)"), "ALL_OR_NONE" if (sid in BASKET_STRATEGIES or sid.startswith("S008R")) else "INDEPENDENT",
                             scen, f"{cap:.0f}", sizing, len(sigs), len(live), sum(1 for o in live if o["status"] == "CLOSED"), len(opn),
                             f2(sum(o["unrealised_usd"] or 0 for o in opn)), sum(1 for o in live if o["status"] == "UNRESOLVED_EVENT_QUOTE"), len(liq),
                             b_adm if bas else "", b_rej if bas else "", b_partial if bas else "", minlot_block, json.dumps(dict(rej)),
                             json.dumps({str(k): v for k, v in sorted(lots.items())}),
                             f2(mx[0]), f2(mx[2]), f2(mx[1]), f2(sum(o["risk_usd"] for o in live)),
                             f2(acct["max_dd_close_usd"]), f2(acct["max_dd_extreme_usd"]), f2(acct["max_daily_loss_close_usd"]),
                             f2(acct["max_daily_loss_extreme_usd"]), json.dumps(dict(halts)), f2(acct["final_equity_marked"] - 5000),
                             f2(stz["realised"]), f2(st["realised"]), f2(sts["realised"]),
                             f2(st["win_rate"]), f2(st["pf"]), f2(st["trades_done"] / YEARS), st["units_done"], f2(st["unit_t"]),
                             f2(st["ci_lo"]), f2(st["ci_hi"]), f2(st["mu_year"]), f2(st["sd_year"]),
                             f2(st["years_to_400"]) or "never (expectancy <= 0)", f2(st["years_to_400_at_ci_lo"]) or "never (CI lower bound <= 0)",
                             f2(st["p_400_before_minus150"]), f2(st["p_400_within_24m"])])
                nums[f"{sid}|{scen}|{sizing}"] = {"BASE": st, "STRESS": sts, "ZERO": stz, "account": {k: v for k, v in acct.items() if k != "halts"},
                                                 "halts": acct["halts"][:20], "rejections": dict(rej)}
                print(f"{sid:12s} {scen} {sizing:11s} live {len(live):4d} net {st['realised']:9.2f} stress {sts['realised']:9.2f} "
                      f"gross {stz['realised']:9.2f} t {f2(st['unit_t']):>6s} halts {dict(halts)}")
    hdr = ["strategy_id", "status", "execution_policy", "scenario", "notional_cap_usd", "sizing", "frozen_signals",
           "executed_positions", "closed", "open_at_data_end", "open_unrealised_usd", "unresolved_event_quote", "liquidated_by_internal_stop",
           "baskets_admitted", "baskets_rejected", "baskets_partial (must be 0)", "orders_blocked_by_notional_ceiling", "blocked_by_reason",
           "lot_sizes_used", "max_concurrent_notional_usd", "max_concurrent_margin_usd_1to100", "max_concurrent_stop_risk_usd",
           "total_admitted_stop_risk_usd", "max_dd_close_usd", "max_dd_floating_extreme_usd", "max_daily_loss_close_usd",
           "max_daily_loss_floating_extreme_usd", "internal_stop_halts", "account_change_incl_unrealised_usd",
           "GROSS_realised_usd (ZERO-cost diagnostic)", "NET_realised_usd_BASE", "NET_realised_usd_STRESS",
           "win_rate_pct", "profit_factor", "trades_per_year", "independent_units", "unit_t_stat", "net_total_95ci_lo",
           "net_total_95ci_hi", "expectancy_usd_per_year", "sd_usd_per_year", "years_to_400_at_observed_expectancy",
           "years_to_400_at_95ci_lower_bound", "P_reach_plus400_before_minus150_NO_TIME_LIMIT_illustrative",
           "P_reach_plus400_before_minus150_WITHIN_24_MONTHS_MC_illustrative (RA2)"]
    with open(os.path.join(OUT, "RISK_COMPLIANT_REPLAY.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
    json.dump(nums, open(os.path.join(OUT, "v8", "replay_numbers.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
