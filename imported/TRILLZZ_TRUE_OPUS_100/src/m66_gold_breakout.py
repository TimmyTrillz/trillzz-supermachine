"""M66 gold multi-day breakout, run ONCE exactly as sealed (prereg 061e82bd; refuses on mismatch).
Daily signal (10-day breakout, Mon-Thu), entry next day's first M15 open (no Friday entries, max 3/week, one at a time),
stop/target 2xATR14 (1R), M15 exits (gap fills at open, stop first if both), flat Friday <=21:45 server.
$25k fixed, 0.5% risk ($125) incl. cost. Costs: spread 2.92 (+0.25x per side slippage), $7/lot/side, swap debits.
Writes outputs/m66_gold_breakout/{result.json,trades.csv,lab_section.json}."""
import csv
import hashlib
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import date
from statistics import NormalDist

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "m66_gold_breakout")
HIST = os.path.join(ROOT, "external_data", "mt5_demo", "hist")
K = NormalDist().inv_cdf(1 - 0.05 / 127) + 0.8416
RISK, ACCT, LOOK, ATRN = 125.0, 25000.0, 10, 14
SWAP_LOT = {1: 12.6, -1: 4.6}
SEED, TWINS = 20261127, 1000


def check_seal():
    h = hashlib.sha256(open(os.path.join(OUT, "M66_PREREGISTRATION.md"), "rb").read()).hexdigest()
    if h not in open(os.path.join(OUT, "M66_SEAL_SHA256.txt"), encoding="utf-8").read():
        raise SystemExit("hash mismatch: preregistration changed after sealing")
    return h


def load():
    bars = []
    for y in range(2010, 2025):
        with open(os.path.join(HIST, f"XAUUSD_M15_{y}.csv"), newline="") as f:
            for r in csv.DictReader(f):
                t = r["server_time"]
                d = date(int(t[:4]), int(t[5:7]), int(t[8:10]))
                if d > date(2024, 12, 31):
                    raise SystemExit("bar after 2024: refusing")
                if d.weekday() > 4:
                    continue
                bars.append((d, t[11:16], float(r["open"]), float(r["high"]), float(r["low"]), float(r["close"])))
    bars.sort(key=lambda b: (b[0], b[1]))
    return bars


def build(bars):
    days, first_idx, fri_last = [], {}, {}
    agg = {}
    for i, (d, tm, o, h, l, c) in enumerate(bars):
        if d not in agg:
            agg[d] = [o, h, l, c]
            first_idx[d] = i
            days.append(d)
        else:
            a = agg[d]
            a[1], a[2], a[3] = max(a[1], h), min(a[2], l), c
        if d.weekday() == 4 and tm <= "21:45":
            fri_last[d] = i
    return days, agg, first_idx, fri_last


def simulate_one(bars, k0, dr, stop_d, fri_last, week_end_idx):
    """Return (exit_idx, exit_price, why). Entry at bars[k0].open."""
    e = bars[k0][2]
    stop, tgt = e - dr * stop_d, e + dr * stop_d
    k = k0
    while k < len(bars):
        d, tm, o, h, l, c = bars[k]
        if k > k0:
            if (dr > 0 and o <= stop) or (dr < 0 and o >= stop):
                return k, o, "stop (gap)"
            if (dr > 0 and o >= tgt) or (dr < 0 and o <= tgt):
                return k, o, "target (gap)"
        if (dr > 0 and l <= stop) or (dr < 0 and h >= stop):
            return k, stop, "stop"
        if (dr > 0 and h >= tgt) or (dr < 0 and l <= tgt):
            return k, tgt, "target"
        if fri_last.get(d) == k or k == week_end_idx.get(k, -1):
            return k, c, "Friday flat"
        k += 1
    return len(bars) - 1, bars[-1][5], "data end"


def swap_nights(d0, d1, days_idx, days):
    n = 0
    for j in range(days_idx[d0], days_idx[d1]):
        n += 3 if days[j].weekday() == 2 else 1
    return n


def run(bars, spread):
    days, agg, first_idx, fri_last = build(bars)
    days_idx = {d: i for i, d in enumerate(days)}
    # last bar of each ISO week (holiday Fridays): exit there if no Friday bar
    week_end_idx = {}
    for i in range(len(bars) - 1):
        if bars[i + 1][0].isocalendar()[:2] != bars[i][0].isocalendar()[:2]:
            week_end_idx[i] = i
    cost_oz = 1.5 * spread + 0.14
    trs = [None] + [max(agg[days[i]][1] - agg[days[i]][2], abs(agg[days[i]][1] - agg[days[i - 1]][3]),
                        abs(agg[days[i]][2] - agg[days[i - 1]][3])) for i in range(1, len(days))]
    trades, busy_until, week_count, skipped = [], -1, defaultdict(int), 0
    for i in range(max(LOOK, ATRN) + 1, len(days) - 1):
        d, e = days[i], days[i + 1]
        if d.weekday() > 3 or e.weekday() == 4:
            continue
        hi = max(agg[days[j]][1] for j in range(i - LOOK, i))
        lo = min(agg[days[j]][2] for j in range(i - LOOK, i))
        c = agg[d][3]
        dr = 1 if c > hi else (-1 if c < lo else 0)
        if not dr:
            continue
        k0 = first_idx[e]
        if k0 <= busy_until:
            continue
        wk = e.isocalendar()[:2]
        if week_count[wk] >= 3:
            continue
        atr = sum(trs[j] for j in range(i - ATRN + 1, i + 1)) / ATRN
        lots = math.floor(RISK / ((2 * atr + cost_oz) * 100) / 0.01 + 1e-9) * 0.01
        if lots < 0.01:
            skipped += 1
            continue
        out = {}
        for dd in (dr, -dr):
            kx, px, why = simulate_one(bars, k0, dd, 2 * atr, fri_last, week_end_idx)
            entry = bars[k0][2]
            gross = dd * (px - entry) * lots * 100
            sw = swap_nights(e, bars[kx][0], days_idx, days) * SWAP_LOT[dd] * lots
            cst = cost_oz * lots * 100 + sw
            out[dd] = (kx, px, why, gross, cst)
        kx, px, why, gross, cst = out[dr]
        busy_until = kx
        week_count[wk] += 1
        trades.append({"signal_day": d.isoformat(), "entry_time": f"{e.isoformat()} {bars[k0][1]}", "side": "BUY" if dr > 0 else "SELL",
                       "entry": round(bars[k0][2], 2), "exit_time": f"{bars[kx][0].isoformat()} {bars[kx][1]}", "exit": round(px, 2),
                       "why": why, "atr": round(atr, 2), "lots": round(lots, 2), "gross_usd": round(gross, 2), "cost_usd": round(cst, 2),
                       "net_usd": round(gross - cst, 2), "R": round((gross - cst) / RISK, 3),
                       "_twin": (out[-dr][3] - out[-dr][4])})
    return trades, skipped


def stats(tr, label):
    if not tr:
        return {"label": label, "trades": 0}
    net = [t["net_usd"] for t in tr]
    yrs = defaultdict(float)
    for t in tr:
        yrs[t["exit_time"][:4]] += t["net_usd"]
    eq, peak, mdd = 0.0, 0.0, 0.0
    for v in net:
        eq += v
        peak = max(peak, eq)
        mdd = max(mdd, peak - eq)
    m = sum(net) / len(net)
    sd = math.sqrt(sum((v - m) ** 2 for v in net) / (len(net) - 1)) if len(net) > 1 else 0
    y0, y1 = int(tr[0]["entry_time"][:4]), int(tr[-1]["entry_time"][:4])
    tpy = len(tr) / (y1 - y0 + 1)
    return {"label": label, "trades": len(tr), "net_usd": round(sum(net), 2), "gross_usd": round(sum(t["gross_usd"] for t in tr), 2),
            "cost_usd": round(sum(t["cost_usd"] for t in tr), 2), "win_rate": round(sum(v > 0 for v in net) / len(net), 3),
            "avg_R": round(sum(t["R"] for t in tr) / len(tr), 4), "max_drawdown_usd": round(mdd, 2),
            "trades_per_month": round(tpy / 12, 2), "annual_sharpe": round(m / sd * math.sqrt(tpy), 3) if sd else 0,
            "by_year": {k: round(v, 2) for k, v in sorted(yrs.items())}, "years_positive": sum(v > 0 for v in yrs.values()),
            "years": len(yrs)}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    seal = check_seal()
    bars = load()
    trades, skipped = run(bars, 2.92)
    # gate (unconditional: both directions pooled)
    g_both = [t["gross_usd"] / RISK for t in trades] + [(t["_twin"] + t["cost_usd"]) / RISK for t in trades]
    rms = math.sqrt(sum(v * v for v in g_both) / len(g_both))
    c_r = sum(t["cost_usd"] for t in trades) / len(trades) / RISK
    s_req = K / math.sqrt(len(trades)) + c_r / rms
    gate = {"N": len(trades), "rms_R": round(rms, 4), "cost_R": round(c_r, 4), "cost_over_rms": round(c_r / rms, 4),
            "K": round(K, 4), "S_req": round(s_req, 4), "P1": s_req <= 0.15, "P2": len(trades) >= 300}
    gate["label"] = "GATE_PASS" if gate["P1"] and gate["P2"] else "OWNER_OVERRIDE_DESCRIPTIVE"
    full = stats(trades, "2010-2024")
    h1 = stats([t for t in trades if t["entry_time"] < "2018"], "2010-2017")
    h2 = stats([t for t in trades if t["entry_time"] >= "2018"], "2018-2024")
    rng = random.Random(SEED)
    sims = []
    for _ in range(TWINS):
        sims.append(sum((t["net_usd"] if rng.random() < 0.5 else t["_twin"]) for t in trades))
    p = sum(1 for v in sims if v >= full["net_usd"]) / TWINS
    W = {"W1_full_net_pos": full["net_usd"] > 0, "W2_twin_p_le_0.05": p <= 0.05,
         "W3_2018_2024_net_pos": h2.get("net_usd", 0) > 0, "W4_years_pos_ge_9": full["years_positive"] >= 9}
    cheap, _ = run(bars, 0.35)
    res = {"seal": seal, "gate": gate, "skipped_min_lot": skipped, "full": full, "first_half": h1, "second_half": h2,
           "twin_p": p, "twin_median": round(sorted(sims)[TWINS // 2], 2), "criteria": W, "WIN": all(W.values()),
           "info_spread_0.35": stats(cheap, "2010-2024 at spread 0.35 (information only)"),
           "big_losses_over_500": sum(1 for t in trades if t["net_usd"] < -500)}
    json.dump(res, open(os.path.join(OUT, "result.json"), "w", encoding="utf-8"), indent=1)
    keys = [k for k in trades[0] if not k.startswith("_")]
    with open(os.path.join(OUT, "trades.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows([{k: t[k] for k in keys} for t in trades])
    lab = {"result": {k: v for k, v in res.items()}, "trades": [{k: t[k] for k in ("entry_time", "exit_time", "side", "entry", "exit", "why", "lots", "net_usd")} for t in trades],
           "cheap_curve": [[c["exit_time"][:10], c["net_usd"]] for c in cheap]}
    json.dump(lab, open(os.path.join(OUT, "lab_section.json"), "w", encoding="utf-8"), separators=(",", ":"))
    show = {k: v for k, v in res.items()}
    for s in ("full", "first_half", "second_half", "info_spread_0.35"):
        show[s] = {k: v for k, v in show[s].items() if k != "by_year"}
    print(json.dumps(show, indent=1))
    print("by year:", full["by_year"])


if __name__ == "__main__":
    main()
