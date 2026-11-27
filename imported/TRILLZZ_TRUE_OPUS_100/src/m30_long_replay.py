"""M30-LONG one-shot replay exactly as sealed (prereg 3709a3ce + RA1 4e7554f3; refuses on mismatch).
Weekly fade-the-crowd on 7 USD pairs, 1992-2024, 0.01 lot, H.10 Tuesday prices, today's costs; 1,000 random-direction
twins (seed 20261127). Consistency guard: the trade set must equal the gate's count (3,738 pair-weeks) or it refuses.
Costs: spread + 0.6 pip slippage + C14 commission (at exit price) + 7 swap charges for the trade's own direction
(demo debits charged, credits 0). Writes outputs/m30_long/replay_result.json, replay_trades.csv, lab_section.json."""
import csv
import json
import math
import os
import random
import sys
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m30_long_gate as g

OUT = g.OUT
GATE_TRADES = 3738
N_TWINS, SEED = 1000, 20261127


def trade_set():
    px = {p: g.load_h10(p) for p in g.PAIR.values()}
    z = {c: g.zscores(s) for c, s in g.load_cot().items()}
    t = date(1986, 1, 7)
    trades = []
    while t + timedelta(days=7) <= date(2024, 12, 31):
        cand = []
        for c in g.ORDER:
            if c == "EUR" and t < g.EUR_FROM:
                continue
            ds = [d for d in z[c] if d <= t - timedelta(days=7)]
            if not ds:
                continue
            d = max(ds)
            if (t - d).days > 28:
                continue
            zz = z[c][d]
            p = g.PAIR[c]
            a, b = g.price_on_or_before(px[p], t), g.price_on_or_before(px[p], t + timedelta(days=7))
            if abs(zz) >= 1.0 and a and b:
                cand.append((abs(zz), g.ORDER.index(c), c, zz, a, b, d))
        cand.sort(key=lambda q: (-q[0], q[1]))
        for _, _, c, zz, a, b, d in cand[:3]:
            p = g.PAIR[c]
            ccy_dir = -1 if zz > 0 else 1
            pdir = -ccy_dir if p in g.USD_BASE else ccy_dir
            trades.append({"week": t, "ccy": c, "pair": p, "z": zz, "report": d, "entry": a, "exit": b, "dir": pdir})
        t += timedelta(days=7)
    return trades


def pnl(tr, d):
    p = tr["pair"]
    pip = 0.01 if p.endswith("JPY") else 0.0001
    pv = 1000 * pip / tr["exit"] if p in g.USD_BASE else 1000 * pip
    gross_pips = (tr["exit"] - tr["entry"]) / pip * d
    lo, sh = g.SWAP_PTS[p]
    swap_pips = 7 * max(0.0, -(lo if d > 0 else sh)) / 10
    cost_pips = g.SPREAD[p] + 0.6 + 0.14 / pv + swap_pips
    return gross_pips * pv, (gross_pips - cost_pips) * pv


def main():
    seals = g.check_seals()
    trades = trade_set()
    if len(trades) != GATE_TRADES:
        raise SystemExit(f"trade count {len(trades)} != gate {GATE_TRADES}: refusing")
    rows, gross, net = [], 0.0, 0.0
    for tr in trades:
        gu, nu = pnl(tr, tr["dir"])
        gross += gu
        net += nu
        rows.append({"week": str(tr["week"]), "pair": tr["pair"], "ccy": tr["ccy"], "side": "BUY" if tr["dir"] > 0 else "SELL",
                     "z": round(tr["z"], 3), "report_date": str(tr["report"]), "entry": tr["entry"], "exit": tr["exit"],
                     "gross_usd": round(gu, 3), "net_usd": round(nu, 3)})
    by_year, by_pair = {}, {}
    for r in rows:
        y = r["week"][:4]
        by_year[y] = by_year.get(y, 0) + r["net_usd"]
        by_pair[r["pair"]] = by_pair.get(r["pair"], 0) + r["net_usd"]
    full_years = [str(y) for y in range(1993, 2025)]
    yrs_pos = sum(1 for y in full_years if by_year.get(y, 0) > 0)
    need_years = math.ceil(len(full_years) * 2 / 3)
    post2010 = sum(r["net_usd"] for r in rows if r["week"] >= "2010")
    pre2010 = sum(r["net_usd"] for r in rows if r["week"] < "2010")
    rng = random.Random(SEED)
    twins = []
    for _ in range(N_TWINS):
        s = 0.0
        for tr in trades:
            s += pnl(tr, rng.choice((-1, 1)))[1]
        twins.append(s)
    twins_sorted = sorted(twins)
    beat = sum(1 for v in twins if v < net) / N_TWINS
    eq, peak, mdd, curve = 0.0, 0.0, 0.0, []
    for r in rows:
        eq += r["net_usd"]
        peak = max(peak, eq)
        mdd = min(mdd, eq - peak)
        curve.append((r["week"], round(eq, 2)))
    weekly = {}
    for r in rows:
        weekly[r["week"]] = weekly.get(r["week"], 0) + r["net_usd"]
    wv = list(weekly.values())
    mu = sum(wv) / len(wv)
    sd = math.sqrt(sum((v - mu) ** 2 for v in wv) / (len(wv) - 1))
    W = {"W1_net_positive": net > 0, "W2_beats_95pct_twins": beat >= 0.95,
         f"W3_{need_years}_of_{len(full_years)}_years": yrs_pos >= need_years, "W4_2010_2024_positive": post2010 > 0}
    res = {"seals": [h[:8] for h in seals], "trades": len(rows), "wins": sum(1 for r in rows if r["net_usd"] > 0),
           "gross_usd": round(gross, 2), "costs_usd": round(gross - net, 2), "net_usd": round(net, 2),
           "net_usd_per_year": round(net / (len(full_years) + 0.5), 2), "pre2010_usd": round(pre2010, 2),
           "post2010_usd": round(post2010, 2), "max_drawdown_usd": round(mdd, 2), "years_positive": yrs_pos,
           "years_needed": need_years, "full_years": len(full_years), "twin_beat_share": beat,
           "twin_p_value": 1 - beat, "twin_median_usd": round(twins_sorted[N_TWINS // 2], 2),
           "twin_p95_usd": round(twins_sorted[int(N_TWINS * 0.95)], 2),
           "weekly_sharpe_descriptive": round(mu / sd, 4), "annual_sharpe_descriptive": round(mu / sd * math.sqrt(52), 3),
           "by_year": {k: round(v, 2) for k, v in sorted(by_year.items())},
           "by_pair": {k: round(v, 2) for k, v in sorted(by_pair.items(), key=lambda q: -q[1])}, "W": W, "WIN": all(W.values())}
    json.dump(res, open(os.path.join(OUT, "replay_result.json"), "w", encoding="utf-8"), indent=1)
    with open(os.path.join(OUT, "replay_trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    step = max(1, len(curve) // 900)
    lab = {**{k: res[k] for k in res if k not in ("seals",)}, "curve": curve[::step] + [curve[-1]],
           "twins": [round(v, 1) for v in twins], "trades_list": rows}
    json.dump(lab, open(os.path.join(OUT, "lab_section.json"), "w", encoding="utf-8"))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
