"""M63 + RA1: gate with the amended cost, then (only if it passes) the sealed replay ONCE.
Refuses unless both the original prereg (39422525) and RA1 (fd6ad641) hashes match.
Rules exactly as sealed in M63_GOLD_FIX_PREREGISTRATION.md; RA1 changes only the cost ($0.35/oz decides).
Writes outputs/m63_gold_fix/ra1_gate.json, ra1_result.json, ra1_trades.csv, lab_section.json."""
import csv
import hashlib
import json
import math
import os
import random
import sys
from collections import defaultdict
from statistics import NormalDist

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import multi_trend as mt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "m63_gold_fix")
SEALS = [("M63_GOLD_FIX_PREREGISTRATION.md", "M63_GOLD_FIX_SEAL_SHA256.txt"), ("M63_AMENDMENT_RA1.md", "M63_AMENDMENT_RA1_SEAL_SHA256.txt")]
COST, SENS = 0.35, (0.15, 0.69, 0.94)
RISK, ACCT, DAILY_STOP, TOTAL_STOP, CEIL = 187.5, 25000.0, 750.0, 1750.0, 0.15
K36 = NormalDist().inv_cdf(1 - 0.05 / 36) + NormalDist().inv_cdf(0.8)
K127 = NormalDist().inv_cdf(1 - 0.05 / 127) + 0.8416
SEED, TWINS = 20261127, 1000


def check_seals():
    out = []
    for pre, seal in SEALS:
        h = hashlib.sha256(open(os.path.join(OUT, pre), "rb").read()).hexdigest()
        if h not in open(os.path.join(OUT, seal), encoding="utf-8").read():
            raise SystemExit(f"hash mismatch: {pre}")
        out.append(h)
    return out


def build_days(bars):
    by = defaultdict(dict)
    for t, o, h, l, c in bars:
        if t.year < 2015 or t.weekday() > 4:
            continue
        by[t.date()][(t.hour, t.minute)] = (o, h, l, c)
    days = []
    for d in sorted(by):
        b = by[d]
        if all(k in b for k in ((10, 0), (17, 0), (17, 15), (22, 45))):
            path = [b[k] for k in sorted(b) if (17, 15) <= k < (22, 45)]
            days.append({"d": d, "runup": math.log(b[(17, 0)][3] / b[(10, 0)][0]), "entry": b[(17, 15)][0],
                         "exit": b[(22, 45)][0], "path": path})
    return days


def sim(day, dr, stop_d):
    e = day["entry"]
    stop, tgt = e - dr * stop_d, e + dr * 4 * stop_d
    worst = 0.0
    for i, (o, h, l, c) in enumerate(day["path"]):
        if i > 0:
            if (dr > 0 and o <= stop) or (dr < 0 and o >= stop):
                return o, "stop (gap)", min(worst, dr * (o - e))
        adverse = (l - e) if dr > 0 else (e - h)
        worst = min(worst, adverse)
        if (dr > 0 and l <= stop) or (dr < 0 and h >= stop):
            return stop, "stop", worst
        if (dr > 0 and h >= tgt) or (dr < 0 and l <= tgt):
            return tgt, "target", worst
    return day["exit"], "time exit 22:45", worst


def replay(days, cost):
    moves = [x["exit"] - x["entry"] for x in days]
    trades, eq, halted = [], 0.0, None
    for i in range(60, len(days)):
        day = days[i]
        if day["runup"] == 0:
            continue
        stop_d = 3 * math.sqrt(sum(m * m for m in moves[i - 60:i]) / 60)
        lots = math.floor(RISK / ((stop_d + cost) * 100) / 0.01 + 1e-9) * 0.01
        if lots < 0.01:
            continue
        dr = -1 if day["runup"] > 0 else 1
        res = {}
        for dd in (dr, -dr):
            px, why, worst = sim(day, dd, stop_d)
            net = dd * (px - day["entry"]) * lots * 100 - cost * lots * 100
            res[dd] = (px, why, net, worst * lots * 100)
        px, why, net, worst = res[dr]
        if halted is None and eq + worst - cost * lots * 100 <= -TOTAL_STOP:
            halted = str(day["d"])
        trades.append({"date": str(day["d"]), "weekday": day["d"].strftime("%a"), "side": "BUY" if dr > 0 else "SELL",
                       "runup_pct": round(100 * day["runup"], 3), "entry": round(day["entry"], 2), "exit": round(px, 2),
                       "why": why, "stop_usd_oz": round(stop_d, 2), "lots": round(lots, 2), "net_usd": round(net, 2),
                       "_twin": res[-dr][2]})
        eq += net
    return trades, halted


def summarise(trades):
    net = [t["net_usd"] for t in trades]
    yrs, wd = defaultdict(float), defaultdict(float)
    for t in trades:
        yrs[t["date"][:4]] += t["net_usd"]
        wd[t["weekday"]] += t["net_usd"]
    eq = peak = mdd = 0.0
    for v in net:
        eq += v
        peak = max(peak, eq)
        mdd = max(mdd, peak - eq)
    m = sum(net) / len(net)
    sd = math.sqrt(sum((v - m) ** 2 for v in net) / (len(net) - 1))
    tpy = len(net) / 10
    return {"trades": len(net), "net_usd": round(sum(net), 2), "win_rate": round(sum(v > 0 for v in net) / len(net), 3),
            "avg_net_usd": round(m, 3), "max_drawdown_usd": round(mdd, 2), "annual_sharpe": round(m / sd * math.sqrt(tpy), 3),
            "trades_per_month": round(tpy / 12, 2), "net_per_year": round(sum(net) / 10, 2),
            "by_year": {k: round(v, 2) for k, v in sorted(yrs.items())}, "years_positive": sum(v > 0 for v in yrs.values()),
            "net_2020_2024": round(sum(v for k, v in yrs.items() if k >= "2020"), 2),
            "by_weekday": {k: round(v, 2) for k, v in wd.items()}}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    seals = check_seals()
    days = build_days(mt.load_bars("XAUUSD"))
    moves = [x["exit"] - x["entry"] for x in days][60:]
    n = len(moves)
    rms = math.sqrt(sum(m * m for m in moves) / n)
    gate = {"N": n, "rms_usd_oz": round(rms, 4), "K36": round(K36, 4), "K127": round(K127, 4),
            "S_req": round(K36 / math.sqrt(n) + COST / rms, 4), "S_req_K127": round(K127 / math.sqrt(n) + COST / rms, 4),
            "S_req_at": {str(c): round(K36 / math.sqrt(n) + c / rms, 4) for c in SENS}}
    gate["PASS"] = gate["S_req"] <= CEIL and n >= 300
    json.dump(gate, open(os.path.join(OUT, "ra1_gate.json"), "w", encoding="utf-8"), indent=1)
    print("GATE", json.dumps(gate))
    if not gate["PASS"]:
        print("RA1 gate FAILED: M63 stays closed; no replay run.")
        return
    trades, halted = replay(days, COST)
    s = summarise(trades)
    rng = random.Random(SEED)
    sims = [sum((t["net_usd"] if rng.random() < 0.5 else t["_twin"]) for t in trades) for _ in range(TWINS)]
    beat = sum(1 for v in sims if v < s["net_usd"]) / TWINS
    W = {"W1_7pct_stop_never_hit": halted is None, "W2_net_pos": s["net_usd"] > 0, "W3_beats_95pct_twins": beat >= 0.95,
         "W4_2020_2024_pos": s["net_2020_2024"] > 0, "W5_7of10_years_pos": s["years_positive"] >= 7,
         "W6_4pct_per_year": s["net_per_year"] >= 1000}
    sens = {}
    for c in SENS:
        tr_c, h_c = replay(days, c)
        sc = summarise(tr_c)
        sens[str(c)] = {k: sc[k] for k in ("trades", "net_usd", "net_2020_2024", "years_positive", "annual_sharpe")} | {"halted": h_c}
    res = {"seals": seals, "gate": gate, "decision_cost": COST, "summary": s, "halted_on": halted, "twin_beat_share": beat,
           "twin_median": round(sorted(sims)[TWINS // 2], 2), "criteria": W, "WIN": all(W.values()), "sensitivity": sens}
    json.dump(res, open(os.path.join(OUT, "ra1_result.json"), "w", encoding="utf-8"), indent=1)
    keys = [k for k in trades[0] if not k.startswith("_")]
    with open(os.path.join(OUT, "ra1_trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows([{k: t[k] for k in keys} for t in trades])
    lab = {"result": res, "trades": [{k: t[k] for k in ("date", "side", "runup_pct", "entry", "exit", "why", "lots", "net_usd")} for t in trades]}
    json.dump(lab, open(os.path.join(OUT, "lab_section.json"), "w", encoding="utf-8"), separators=(",", ":"))
    show = dict(res)
    show["summary"] = {k: v for k, v in s.items() if k not in ("by_year",)}
    print(json.dumps(show, indent=1))
    print("by year:", s["by_year"])


if __name__ == "__main__":
    main()
