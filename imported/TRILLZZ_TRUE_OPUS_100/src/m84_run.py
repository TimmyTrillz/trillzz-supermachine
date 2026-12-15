"""M84 (recovered S011, single-pair FOMC-day short USD, GBPUSD) run ONCE on 2010-2022 exactly as sealed
(prereg 2751cf82 + RA1 e0d195f5; refuses on mismatch). Writes outputs/m84_fomc_recovery/{result.json,trades.csv}."""
import csv
import hashlib
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
sys.path.insert(0, os.path.expanduser("~/.claude/skills/trillzz-challenge-math/scripts"))
from fxlab.strategies.s011_fomc_short_usd import _broker_from_ny  # noqa: E402

OUT = os.path.join(ROOT, "outputs", "m84_fomc_recovery")
HIST = os.path.join(ROOT, "external_data", "mt5_demo", "hist")
SEALS = [("M84_PREREGISTRATION.md", "M84_SEAL_SHA256.txt"), ("M84_AMENDMENT_RA1.md", "M84_AMENDMENT_RA1_SEAL_SHA256.txt")]
COST_FN = (0.35 + 0.40) * 0.10 + 0.14
COST_C14 = (1.4 + 0.6) * 0.10 + 0.14


def check():
    hs = []
    for p, s in SEALS:
        h = hashlib.sha256(open(os.path.join(OUT, p), "rb").read()).hexdigest()
        if h not in open(os.path.join(OUT, s), encoding="utf-8").read():
            raise SystemExit("hash mismatch " + p)
        hs.append(h)
    return hs


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    seals = check()
    days = [date.fromisoformat(r["statement_day"]) for r in csv.DictReader(open(os.path.join(OUT, "fomc_scheduled_2010_2022.csv")))]
    bars = []
    for y in range(2010, 2023):
        with open(os.path.join(HIST, f"GBPUSD_M15_{y}.csv"), newline="") as f:
            for r in csv.DictReader(f):
                t = r["server_time"]
                bars.append((datetime(int(t[:4]), int(t[5:7]), int(t[8:10]), int(t[11:13]), int(t[14:16])),
                             float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
    idx = {b[0]: i for i, b in enumerate(bars)}
    daily = {}
    for t, o, h, l, c in bars:
        d = t.date()
        if d not in daily:
            daily[d] = [h, l, c]
        else:
            x = daily[d]
            x[0], x[1], x[2] = max(x[0], h), min(x[1], l), c
    dd = sorted(daily)
    trs = {}
    for i in range(1, len(dd)):
        h, l, _ = daily[dd[i]]
        pc = daily[dd[i - 1]][2]
        trs[dd[i]] = max(h - l, abs(h - pc), abs(l - pc))
    trades, skipped = [], []
    for d in days:
        prev = [x for x in dd if x < d][-14:]
        t_in, t_out = datetime(d.year, d.month, d.day, 2, 15), _broker_from_ny(d, 11, 45)
        if len(prev) < 14 or t_in not in idx or t_out not in idx or t_out <= t_in:
            skipped.append(str(d))
            continue
        atr = sum(trs[x] for x in prev) / 14
        i0, i1 = idx[t_in], idx[t_out]
        e = bars[i0][1]
        stop, tgt = e - atr, e + 2 * atr
        px, why = bars[i1][1], "time 11:45 ET"
        for k in range(i0, i1):
            t, o, h, l, c = bars[k]
            if k > i0 and o <= stop:
                px, why = o, "stop (gap)"
                break
            if k > i0 and o >= tgt:
                px, why = o, "target (gap)"
                break
            if l <= stop:
                px, why = stop, "stop"
                break
            if h >= tgt:
                px, why = tgt, "target"
                break
        g = 1000 * (px - e)
        trades.append({"day": str(d), "entry_server": str(t_in), "exit_server_planned": str(t_out), "entry": e, "exit": px,
                       "why": why, "atr": round(atr, 5), "gross": round(g, 4), "net": round(g - COST_FN, 4)})
    g = [t["gross"] for t in trades]
    net = [t["net"] for t in trades]
    yrs = defaultdict(float)
    for t in trades:
        yrs[t["day"][:4]] += t["net"]
    z = sum(g) / math.sqrt(sum(x * x for x in g))
    rng = random.Random(20261127)
    actual = sum(net)
    sims = [sum((x if rng.random() < 0.5 else -x) - COST_FN for x in g) for _ in range(1000)]
    mc_p = sum(1 for s in sims if s >= actual) / 1000
    best5 = sum(sorted(net)[:-5])
    m = sum(net) / len(net)
    sd = math.sqrt(sum((v - m) ** 2 for v in net) / (len(net) - 1))
    sharpe = m / sd * math.sqrt(len(net) / 13)
    import challenge_math as cm

    class A:
        risk, t1, t2, daily, maxloss, months, sims = 1.0, 8, 4, 4, 8, 6, 20000
    a = A()
    a.tpm = len(net) / 13 / 12
    luck, mine = cm.simulate(a, sharpe=0.0)["p_both"], cm.simulate(a, sharpe=sharpe)["p_both"]
    W = {"W1_net_pos": actual > 0, "W2_twin": z >= 1.645 and mc_p <= 0.05, "W3_years_8of13": sum(v > 0 for v in yrs.values()) >= 8,
         "W4_minus_best5_pos": best5 > 0}
    res = {"seals": seals, "events": len(days), "trades": len(trades), "skipped": skipped, "gross": round(sum(g), 2),
           "net_FN": round(actual, 2), "net_C14": round(sum(x - COST_C14 for x in g), 2), "win_rate": round(sum(v > 0 for v in net) / len(net), 3),
           "z_twin": round(z, 3), "mc_p": mc_p, "net_minus_best5": round(best5, 2), "annual_sharpe": round(sharpe, 3),
           "by_year": {k: round(v, 2) for k, v in sorted(yrs.items())}, "years_pos": sum(v > 0 for v in yrs.values()),
           "exits": {w: sum(1 for t in trades if t["why"] == w) for w in set(t["why"] for t in trades)},
           "pass6m_1pct": round(mine, 4), "luck6m_1pct": round(luck, 4), "criteria": W, "WIN": all(W.values())}
    json.dump(res, open(os.path.join(OUT, "result.json"), "w", encoding="utf-8"), indent=1)
    with open(os.path.join(OUT, "trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(trades[0]))
        w.writeheader()
        w.writerows(trades)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
