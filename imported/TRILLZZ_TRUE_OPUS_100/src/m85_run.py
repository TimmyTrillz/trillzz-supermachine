"""M85: QS08-C1 USDJPY H4 inside-bar breakout, original frozen rules, run once as sealed. Never reads 2025+."""
import csv
import hashlib
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "m85_qs08_c1")
PIP = 0.01
COSTS = {"FN": (0.35, 0.2, 0.14), "STRESS": (2.5, 1.0, 0.10)}      # spread pips, slippage pips per leg, commission USD
SWAP = {1: 0.1, -1: 0.6}                                           # points per night, debit


def load():
    b = []
    for y in range(2010, 2025):
        with open(os.path.join(ROOT, "external_data", "mt5_demo", "hist", f"USDJPY_M15_{y}.csv"), newline="") as f:
            for r in csv.DictReader(f):
                t = r["server_time"]
                if t[:4] > "2024":
                    raise SystemExit("2025+ row: refusing")
                b.append((datetime(int(t[:4]), int(t[5:7]), int(t[8:10]), int(t[11:13]), int(t[14:16])),
                          float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
    return b


def h4(bars):
    """[start, o, h, l, c, first_index, last_index_exclusive]"""
    out = []
    for i, (t, o, h, l, c) in enumerate(bars):
        k = t.replace(hour=t.hour // 4 * 4, minute=0)
        if not out or out[-1][0] != k:
            out.append([k, o, h, l, c, i, i + 1])
        else:
            x = out[-1]
            x[2], x[3], x[4], x[6] = max(x[2], h), min(x[3], l), c, i + 1
    return out


def indicators(H, n=14, ema_n=200):
    N = len(H)
    atr, adx, ema = [None] * N, [None] * N, [None] * N
    tr, pdm, mdm = [0.0] * N, [0.0] * N, [0.0] * N
    for i in range(1, N):
        h, l, ph, pl, pc = H[i][2], H[i][3], H[i - 1][2], H[i - 1][3], H[i - 1][4]
        tr[i] = max(h - l, abs(h - pc), abs(l - pc))
        up, dn = h - ph, pl - l
        pdm[i] = up if up > dn and up > 0 else 0.0
        mdm[i] = dn if dn > up and dn > 0 else 0.0
    a = p = m = None
    dxs = []
    for i in range(1, N):
        if i == n:
            a, p, m = sum(tr[1:n + 1]) / n, sum(pdm[1:n + 1]) / n, sum(mdm[1:n + 1]) / n
        elif i > n:
            a, p, m = (a * (n - 1) + tr[i]) / n, (p * (n - 1) + pdm[i]) / n, (m * (n - 1) + mdm[i]) / n
        if i >= n:
            atr[i] = a
            dx = 100 * abs(p - m) / (p + m) if p + m else 0.0
            if len(dxs) < n:
                dxs.append(dx)
                if len(dxs) == n:
                    adx[i] = sum(dxs) / n
            else:
                adx[i] = (adx[i - 1] * (n - 1) + dx) / n
    if N >= ema_n:
        e = sum(x[4] for x in H[:ema_n]) / ema_n
        ema[ema_n - 1] = e
        for i in range(ema_n, N):
            e += (H[i][4] - e) * 2 / (ema_n + 1)
            ema[i] = e
    return atr, adx, ema


def simulate(bars, cost):
    sp, sl_pip, comm = cost
    sp, slip = sp * PIP, sl_pip * PIP
    H = h4(bars)
    atr, adx, ema = indicators(H)
    trades, busy = [], -1
    for j in range(1, len(H) - 1):
        if ema[j] is None or adx[j] is None or H[j + 1][5] <= busy:
            continue
        mo, s = H[j - 1], H[j]
        if not (s[2] < mo[2] and s[3] > mo[3] and adx[j] > 22) or s[4] == ema[j]:
            continue
        dr = 1 if s[4] > ema[j] else -1
        trig = mo[2] + PIP if dr > 0 else mo[3] - PIP
        fill = None
        for k in range(H[j + 1][5], H[j + 1][6]):
            t, o, h, l, c = bars[k]
            if t.weekday() == 4 and t.hour >= 17:                  # Friday 15:00 London
                break
            if dr > 0 and h + sp >= trig:
                fill = max(trig, o + sp) + slip
                break
            if dr < 0 and l <= trig:
                fill = min(trig, o) - slip
                break
        if fill is None:
            continue
        t0, dist = bars[k][0], 1.2 * atr[j]
        stop, tgt = fill - dr * dist, fill + dr * 2 * dist
        px = why = None
        q = k
        while q < len(bars):
            t, o, h, l, c = bars[q]
            xo = o if dr > 0 else o + sp                           # executable exit price at the open
            if q > k:
                if t - t0 >= timedelta(hours=72):
                    px, why = xo - dr * slip, "72h"
                elif (t.weekday() == 4 and t.hour >= 21) or t.isocalendar()[:2] != bars[q - 1][0].isocalendar()[:2]:
                    px, why = xo - dr * slip, "Friday flat"
                elif dr * (xo - stop) <= 0:
                    px, why = xo - dr * slip, "stop gap"
                elif dr * (xo - tgt) >= 0:
                    px, why = tgt, "target"
                if px is not None:
                    break
            adverse = l if dr > 0 else h + sp
            favour = h if dr > 0 else l + sp
            if dr * (adverse - stop) <= 0:
                px, why = stop - dr * slip, "stop"
                break
            if q > k and dr * (favour - tgt) >= 0:
                px, why = tgt, "target"
                break
            q += 1
        if px is None:
            break                                                  # unresolved at end of data: not counted
        nights, d = 0, t0.date()
        while d < bars[q][0].date():
            nights += 0 if d.weekday() > 4 else 3 if d.weekday() == 2 else 1
            d += timedelta(days=1)
        net = 1000 * dr * (px - fill) / px - comm - nights * SWAP[dr] * 0.001 * 1000 / px
        trades.append({"entry_time": str(t0), "exit_time": str(bars[q][0]), "side": dr, "entry": round(fill, 4), "exit": round(px, 4),
                       "why": why, "net": net, "R": net / (1000 * dist / fill)})
        busy = q
    return trades


def summary(tr):
    if len(tr) < 2:
        return {"trades": len(tr)}
    net, R = [t["net"] for t in tr], [t["R"] for t in tr]
    wk, yr = defaultdict(list), defaultdict(float)
    for t in tr:
        wk[datetime.fromisoformat(t["entry_time"]).isocalendar()[:2]].append(t["R"])
        yr[t["entry_time"][:4]] += t["net"]
    W, rng, boots = list(wk.values()), random.Random(20261127), []
    for _ in range(10000):
        s = n = 0
        for _ in W:
            w = W[int(rng.random() * len(W))]
            s += sum(w)
            n += len(w)
        boots.append(s / n)
    boots.sort()
    loss = -sum(x for x in net if x < 0)
    return {"trades": len(tr), "weeks": len(W), "net_usd_0.01lot": round(sum(net), 2), "pf": round(sum(x for x in net if x > 0) / loss, 3) if loss else None,
            "win_rate": round(sum(x > 0 for x in net) / len(net), 3), "mean_R": round(sum(R) / len(R), 4), "mean_R_lower95": round(boots[500], 4),
            "years_pos": f"{sum(v > 0 for v in yr.values())}/{len(yr)}", "by_year": {k: round(v, 1) for k, v in sorted(yr.items())}}


def main():
    sh = hashlib.sha256(open(os.path.join(OUT, "M85_PREREGISTRATION.md"), "rb").read()).hexdigest()
    if sh not in open(os.path.join(OUT, "M85_SEAL_SHA256.txt"), encoding="utf-8").read():
        raise SystemExit("seal mismatch")
    bars = load()
    res = {"seal": sh}
    for name, c in COSTS.items():
        tr = simulate(bars, c)
        res[name] = {"deciding_2010_2020": summary([t for t in tr if "2010-06-01" <= t["entry_time"] < "2021"]),
                     "info_2021_2024": summary([t for t in tr if t["entry_time"] >= "2021"])}
        with open(os.path.join(OUT, f"trades_{name}.csv"), "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(tr[0]))
            w.writeheader()
            w.writerows(tr)
    f, s = res["FN"]["deciding_2010_2020"], res["STRESS"]["deciding_2010_2020"]
    G = {"trades_weeks_100": f["trades"] >= 100 and f["weeks"] >= 100, "net_pos_both": f["net_usd_0.01lot"] > 0 and s["net_usd_0.01lot"] > 0,
         "stress_pf_1.35": s["pf"] >= 1.35, "lower_bound_pos": f["mean_R_lower95"] > 0}
    res.update(criteria=G, PASS=all(G.values()))
    json.dump(res, open(os.path.join(OUT, "result.json"), "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
