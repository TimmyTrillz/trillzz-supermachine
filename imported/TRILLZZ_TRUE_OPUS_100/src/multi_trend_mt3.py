"""S-MT3 one-shot run exactly as sealed in outputs/multi_trend/MT3_PREREGISTRATION.md (seal d451b467; refuses on mismatch).
Hold-until-flip (C1), entry score >= 0.5 (C2), 13-week carry filter at 50% (C3), FN25_RESEARCH policy, S-MT2 costs."""
import csv
import hashlib
import json
import math
import os
import sys
from datetime import datetime
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multi_trend as mt
import multi_trend_run as mtr
import multi_trend_fn25 as fn

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "multi_trend")
PRE, SEAL = os.path.join(OUT, "MT3_PREREGISTRATION.md"), os.path.join(OUT, "MT3_SEAL_SHA256.txt")
BAL, ENTRY_SCORE, H_WEEKS, CARRY_SHARE, LIT_WEEKLY = 25000.0, 0.5, 13, 0.5, 0.4 / math.sqrt(52)
CHARGES_H = 7 * H_WEEKS          # 5 weekday rollovers + 2 extra on the triple day, per week
SP = None


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise SystemExit("preregistration hash mismatch")
    return h


def debit_price_units(s, d):
    """Overnight debit per rollover charge, in price units (credits count as 0)."""
    if s in mt.FX:
        lo, sh = mt.SWAP_PTS[s]
        pts = lo if d > 0 else sh
        return max(0.0, -pts) / 10 * (0.01 if s.endswith("JPY") else 0.0001)
    lo, sh, unit, point, contract, _, _ = fn.SWAP[s]
    v = lo if d > 0 else sh
    if unit == "points":
        return max(0.0, -v) * point
    return max(0.0, -v) / SP[s]["contract"]


def carry_ok(s, d, vol, price, t):
    carry_frac = CHARGES_H * debit_price_units(s, d) / price
    trend_frac = LIT_WEEKLY * vol * H_WEEKS
    return carry_frac <= CARRY_SHARE * trend_frac


def main():
    global SP
    seal = check_seal()
    SP = mt.specs()
    bars = {s: mt.load_bars(s) for s in mtr.UNIVERSE}
    g = mtr.gate(bars, SP)
    K33 = NormalDist().inv_cdf(1 - 0.05 / 33) + NormalDist().inv_cdf(0.8)
    n_eff4 = g["weeks"] * 4 / (1 + 3 * g["mean_abs_corr"])
    trades, events, shutdown = mt.simulate(bars, SP, fn.POLICY, risk=fn.POLICY["per_trade"], top_n=4, balance=BAL,
                                           carry_fn=fn.carry_fn, spread_fn=fn.spread_fn, mode="flip",
                                           entry_score=ENTRY_SCORE, carry_ok=carry_ok)
    net = [t["net_usd"] for t in trades]
    by_year = {str(y): 0.0 for y in range(2011, 2025)}
    by_sym = {}
    holds = []
    for t in trades:
        by_year[t["exit_time"][:4]] += t["net_usd"]
        by_sym[t["symbol"]] = by_sym.get(t["symbol"], 0) + t["net_usd"]
        holds.append((datetime.strptime(t["exit_time"], "%Y.%m.%d %H:%M") - datetime.strptime(t["entry_time"], "%Y.%m.%d %H:%M")).days)
    eq, peak, mdd, curve = 0.0, 0.0, 0.0, []
    for t in sorted(trades, key=lambda z: z["exit_time"]):
        eq += t["net_usd"]
        peak = max(peak, eq)
        mdd = min(mdd, eq - peak)
        curve.append((t["exit_time"][:10].replace(".", "-"), round(eq, 2)))
    yrs_pos = sum(1 for v in by_year.values() if v > 0)
    ev, reasons = {}, {}
    for e in events:
        k = e["event"] + (":" + e["reason"] if "reason" in e else "")
        ev[k] = ev.get(k, 0) + 1
    for t in trades:
        reasons[t["reason"]] = reasons.get(t["reason"], 0) + 1
    W = {"W1_no_shutdown": shutdown is None, "W2_net_positive": sum(net) > 0, "W3_9_of_14_years": yrs_pos >= 9,
         "W4_avg_4pct_per_year": sum(net) / 14 >= 1000}
    hs = sorted(holds)
    res = {"preregistration_sha256": seal, "S_req_K33_breadth4": K33 / math.sqrt(n_eff4) + g["mean_cost_over_rms"],
           "trades": len(trades), "wins": sum(1 for v in net if v > 0), "net_usd": round(sum(net), 2),
           "net_pct_per_year": round(sum(net) / 14 / BAL * 100, 2), "gross_usd": round(sum(t["gross_usd"] for t in trades), 2),
           "carry_usd": round(sum(t["carry_usd"] for t in trades), 2), "max_drawdown_usd": round(mdd, 2),
           "median_hold_days": hs[len(hs) // 2] if hs else None, "years_positive": yrs_pos,
           "by_year": {k: round(v, 2) for k, v in by_year.items()},
           "by_symbol": {k: round(v, 2) for k, v in sorted(by_sym.items(), key=lambda z: -z[1])}, "exit_reasons": reasons,
           "events": ev, "limit_events": [e for e in events if e["event"] in ("DAILY_LIMIT", "OVERALL_SHUTDOWN")],
           "shutdown": shutdown.strftime("%Y.%m.%d %H:%M") if shutdown else None,
           "challenge_phase1_by_start_month": fn.challenge_stats(curve, trades), "W": W, "WIN": all(W.values())}
    json.dump(res, open(os.path.join(OUT, "mt3_result.json"), "w", encoding="utf-8"), indent=1)
    with open(os.path.join(OUT, "mt3_trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(trades[0]))
        w.writeheader()
        w.writerows(trades)
    lab = {k: res[k] for k in ("trades", "wins", "net_usd", "gross_usd", "carry_usd", "max_drawdown_usd", "years_positive",
                               "by_year", "by_symbol", "shutdown", "W", "WIN", "net_pct_per_year",
                               "challenge_phase1_by_start_month", "median_hold_days")}
    lab["S_req"] = res["S_req_K33_breadth4"]
    lab["curve"] = curve
    lab["trades_list"] = [{k: t[k] for k in ("symbol", "dir", "entry_time", "exit_time", "reason", "net_usd")} for t in trades]
    json.dump(lab, open(os.path.join(OUT, "mt3_lab_section.json"), "w", encoding="utf-8"))
    print(json.dumps(res, indent=1)[:4000])


if __name__ == "__main__":
    main()
