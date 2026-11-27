"""EDUCATIONAL DEMO, not a strategy and not a hypothesis test (not counted in K).

Shows the 'YouTube backtest' trap: try 800 moving-average crossover versions (4 pairs x H1/H4 x 10 fast x 10 slow,
fast < slow) on 2011-2018, pick the best by GROSS pips (no costs, the way most videos do), then show the same frozen
rules on 2019-2024 WITH costs (spread + 2x0.3 slip + C14 commission per flip). Always in the market, flips on cross,
0.01 lot. MetaQuotes-Demo M15 bars resampled to H1/H4 (server time). Writes outputs/demo_overfit/overfit_demo.json."""
import json
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m01_tsmom_replay import load_bars, pip, pip_value, SPREAD, SLIP, COMM_RT

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "demo_overfit")
PAIRS = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD"]
FAST = [3, 5, 8, 10, 13, 15, 20, 25, 30, 40]
SLOW = [20, 30, 40, 50, 60, 80, 100, 120, 150, 200]
SPLIT = datetime(2019, 1, 1)


def resample(bars, hours):
    out, key, cur = [], None, None
    for t, o, h, l, c in bars:
        k = (t.year, t.month, t.day, t.hour // hours)
        if k != key:
            if cur:
                out.append(cur)
            key, cur = k, [t.replace(minute=0, hour=(t.hour // hours) * hours), o, h, l, c]
        else:
            cur[2], cur[3], cur[4] = max(cur[2], h), min(cur[3], l), c
    if cur:
        out.append(cur)
    return out


def sma(xs, n):
    out, s = [None] * len(xs), 0.0
    for i, x in enumerate(xs):
        s += x
        if i >= n:
            s -= xs[i - n]
        if i >= n - 1:
            out[i] = s / n
    return out


def run(pair, bars, f, s, start, end, with_cost):
    """Signal on bar i close, fill at bar i+1 open. Returns (net_usd, trades, curve[(time, equity)])."""
    closes = [b[4] for b in bars]
    mf, ms = sma(closes, f), sma(closes, s)
    pos, entry, eq, n, curve = 0, 0.0, 0.0, 0, []
    for i in range(len(bars) - 1):
        t = bars[i + 1][0]
        if t < start or mf[i] is None or ms[i] is None:
            continue
        if t >= end:
            break
        want = 1 if mf[i] > ms[i] else -1
        if want != pos:
            px = bars[i + 1][1]
            if pos:
                pips = (px - entry) / pip(pair) * pos
                if with_cost:
                    pips -= SPREAD[pair] + 2 * SLIP + COMM_RT / pip_value(pair, px)
                eq += pips * pip_value(pair, px)
                n += 1
            pos, entry = want, px
        if not curve or (t - curve[-1][0]).days >= 7:
            curve.append((t, eq))
    return eq, n, curve


def main():
    data = {}
    for p in PAIRS:
        m15 = load_bars(p)
        data[(p, "H1")] = resample(m15, 1)
        data[(p, "H4")] = resample(m15, 4)
    a, b, z = datetime(2011, 1, 1), SPLIT, datetime(2025, 1, 1)
    results = []
    for (p, tf), bars in data.items():
        for f in FAST:
            for s in SLOW:
                if f >= s:
                    continue
                g, n, _ = run(p, bars, f, s, a, b, False)
                results.append({"pair": p, "tf": tf, "fast": f, "slow": s, "is_gross_usd": round(g, 2), "is_trades": n})
    results.sort(key=lambda r: -r["is_gross_usd"])
    best = results[0]
    bars = data[(best["pair"], best["tf"])]
    _, _, c_is_gross = run(best["pair"], bars, best["fast"], best["slow"], a, b, False)
    is_net, _, c_is_net = run(best["pair"], bars, best["fast"], best["slow"], a, b, True)
    oos_net, oos_n, c_oos = run(best["pair"], bars, best["fast"], best["slow"], b, z, True)
    oos_gross, _, _ = run(best["pair"], bars, best["fast"], best["slow"], b, z, False)
    top20 = []
    for r in results[:20]:
        bb = data[(r["pair"], r["tf"])]
        on, _, _ = run(r["pair"], bb, r["fast"], r["slow"], b, z, True)
        top20.append({**r, "oos_net_usd": round(on, 2)})
    gross_all = [r["is_gross_usd"] for r in results]
    res = {"NOTE": "EDUCATIONAL DEMO of selection bias; not a strategy; not a test",
           "combos_tried": len(results), "best": best, "best_is_net_usd": round(is_net, 2),
           "best_oos_gross_usd": round(oos_gross, 2), "best_oos_net_usd": round(oos_net, 2), "best_oos_trades": oos_n,
           "share_of_combos_positive_is_gross": sum(1 for g in gross_all if g > 0) / len(gross_all),
           "median_is_gross_usd": sorted(gross_all)[len(gross_all) // 2],
           "top20_oos_net_usd": [t["oos_net_usd"] for t in top20], "top20_oos_positive": sum(1 for t in top20 if t["oos_net_usd"] > 0),
           "top20": top20, "is_gross_all": gross_all,
           "curve_is_gross": [(t.strftime("%Y-%m-%d"), round(e, 2)) for t, e in c_is_gross],
           "curve_is_net": [(t.strftime("%Y-%m-%d"), round(e, 2)) for t, e in c_is_net],
           "curve_oos_net": [(t.strftime("%Y-%m-%d"), round(e, 2)) for t, e in c_oos]}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "overfit_demo.json"), "w", encoding="utf-8") as f:
        json.dump(res, f)
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("curve") and k not in ("is_gross_all", "top20")}, indent=1))


if __name__ == "__main__":
    main()
