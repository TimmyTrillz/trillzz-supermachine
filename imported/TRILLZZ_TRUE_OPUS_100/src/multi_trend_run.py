"""One-shot run of S-MT1 exactly as sealed in outputs/multi_trend/MT1_PREREGISTRATION.md (refuses on hash mismatch):
gate numbers + replay + W1-W4 verdict + Backtest Lab section data."""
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
from fxlab import risk_policies as rp

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "multi_trend")
PRE, SEAL = os.path.join(OUT, "MT1_PREREGISTRATION.md"), os.path.join(OUT, "MT1_SEAL_SHA256.txt")
UNIVERSE = mt.FX + ["XAUUSD", "XAGUSD", "US500", "US30", "DE40"]
N_TESTS, CEIL, LIT = 32, 0.15, 0.4 / math.sqrt(52)


def check_seal():
    h = hashlib.sha256(open(PRE, "rb").read()).hexdigest()
    if h not in open(SEAL, encoding="utf-8").read():
        raise SystemExit("preregistration hash mismatch")
    return h


def gate(bars, sp):
    wk = {}
    for s, b in bars.items():
        wc = mt.weekly_closes(b)
        wk[s] = {wc[i][0]: math.log(wc[i][2] / wc[i - 1][2]) for i in range(1, len(wc)) if wc[i][1].year >= 2011}
    per = {}
    for s, r in wk.items():
        v = list(r.values())
        rms = math.sqrt(sum(x * x for x in v) / len(v))
        b = [x for x in bars[s] if x[0].year >= 2011]
        avgp = sum(x[4] for x in b[::500]) / len(b[::500])
        spr = mt.spread_price(s, avgp)
        trade = (spr + 2 * mt.SLIP_FRAC * spr) / avgp
        k = mt.kind(s)
        notional_per_lot_quote = sp[s]["contract"] * avgp
        comm = 2 * mt.COMM_SIDE_PER_LOT_USD[k] / (notional_per_lot_quote * (1.0 if s.endswith("USD") or s in ("US500", "US30") else (1 / avgp if s.startswith("USD") else 1.1)))
        if s in mt.FX:
            lo, sh = mt.SWAP_PTS[s]
            pipv = 0.01 if s.endswith("JPY") else 0.0001
            carry = 7 * (max(0, -lo) + max(0, -sh)) / 2 / 10 * pipv / avgp
        else:
            carry = 7 * mt.CFD_FINANCING_YR / 365
        per[s] = {"weeks": len(v), "rms_weekly": rms, "cost_over_rms": (trade + comm + carry) / rms}
    syms = list(wk)
    cors = []
    for i, a in enumerate(syms):
        for b2 in syms[i + 1:]:
            c = sorted(set(wk[a]) & set(wk[b2]))
            if len(c) < 100:
                continue
            x, y = [wk[a][k] for k in c], [wk[b2][k] for k in c]
            mx, my = sum(x) / len(x), sum(y) / len(y)
            sxy = sum((u - mx) * (w - my) for u, w in zip(x, y))
            cors.append(abs(sxy / math.sqrt(sum((u - mx) ** 2 for u in x) * sum((w - my) ** 2 for w in y))))
    rho = sum(cors) / len(cors)
    weeks = max(v["weeks"] for v in per.values())
    n_eff = weeks * 3 / (1 + 2 * rho)
    nd = NormalDist()
    K = nd.inv_cdf(1 - 0.05 / N_TESTS) + nd.inv_cdf(0.8)
    mc = sum(v["cost_over_rms"] for v in per.values()) / len(per)
    s_req = K / math.sqrt(n_eff) + mc
    return {"per_symbol": per, "mean_abs_corr": rho, "weeks": weeks, "N_eff": n_eff, "K": K, "mean_cost_over_rms": mc,
            "S_req": s_req, "ceiling": CEIL, "literature": LIT, "PASS": s_req <= CEIL and s_req <= LIT}


def main():
    seal = check_seal()
    sp = mt.specs()
    policy = rp.get_policy("SLEEVE_C")
    bars = {s: [b for b in mt.load_bars(s)] for s in UNIVERSE}
    g = gate(bars, sp)
    trades, events, shutdown = mt.simulate(bars, sp, policy)
    net = [t["net_usd"] for t in trades]
    by_year = {str(y): 0.0 for y in range(2011, 2025)}
    by_sym = {}
    for t in trades:
        by_year[t["exit_time"][:4]] = by_year.get(t["exit_time"][:4], 0) + t["net_usd"]
        by_sym[t["symbol"]] = by_sym.get(t["symbol"], 0) + t["net_usd"]
    eq, peak, mdd, curve = 0.0, 0.0, 0.0, []
    for t in sorted(trades, key=lambda z: z["exit_time"]):
        eq += t["net_usd"]
        peak = max(peak, eq)
        mdd = min(mdd, eq - peak)
        curve.append((t["exit_time"][:10].replace(".", "-"), round(eq, 2)))
    yrs_pos = sum(1 for v in by_year.values() if v > 0)
    reasons, ev = {}, {}
    for t in trades:
        reasons[t["reason"]] = reasons.get(t["reason"], 0) + 1
    for e in events:
        k = e["event"] + (":" + e["reason"] if "reason" in e else "")
        ev[k] = ev.get(k, 0) + 1
    W = {"W1_no_shutdown": shutdown is None, "W2_net_positive": sum(net) > 0, "W3_9_of_14_years": yrs_pos >= 9,
         "W4_drawdown_under_300": mdd > -300}
    res = {"preregistration_sha256": seal, "gate": g, "trades": len(trades), "wins": sum(1 for v in net if v > 0),
           "net_usd": round(sum(net), 2), "gross_usd": round(sum(t["gross_usd"] for t in trades), 2),
           "carry_usd": round(sum(t["carry_usd"] for t in trades), 2), "max_drawdown_usd": round(mdd, 2),
           "years_positive": yrs_pos, "by_year": {k: round(v, 2) for k, v in by_year.items()},
           "by_symbol": {k: round(v, 2) for k, v in sorted(by_sym.items(), key=lambda z: -z[1])},
           "exit_reasons": reasons, "events": ev, "limit_events": [e for e in events if e["event"] in ("DAILY_LIMIT", "OVERALL_SHUTDOWN")],
           "shutdown": shutdown.strftime("%Y.%m.%d %H:%M") if shutdown else None, "W": W, "WIN": all(W.values())}
    os.makedirs(OUT, exist_ok=True)
    json.dump(res, open(os.path.join(OUT, "mt1_result.json"), "w", encoding="utf-8"), indent=1)
    with open(os.path.join(OUT, "mt1_trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(trades[0]))
        w.writeheader()
        w.writerows(trades)
    lab = {k: res[k] for k in ("trades", "wins", "net_usd", "gross_usd", "carry_usd", "max_drawdown_usd", "years_positive",
                               "by_year", "by_symbol", "shutdown", "W", "WIN")}
    lab["gate"] = {k: g[k] for k in ("S_req", "ceiling", "literature", "PASS", "N_eff")}
    lab["curve"] = curve
    lab["trades_list"] = [{k: t[k] for k in ("symbol", "dir", "entry_time", "exit_time", "reason", "net_usd")} for t in trades]
    json.dump(lab, open(os.path.join(OUT, "lab_section.json"), "w", encoding="utf-8"))
    print(json.dumps({k: v for k, v in res.items() if k not in ("gate",)}, indent=1))
    print("GATE", json.dumps({k: v for k, v in g.items() if k != "per_symbol"}, indent=1))


if __name__ == "__main__":
    main()
