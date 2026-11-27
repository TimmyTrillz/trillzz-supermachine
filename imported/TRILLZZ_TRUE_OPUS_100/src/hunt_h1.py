"""Strategy hunt H1 (M68-M79) exactly as sealed (prereg e2ccb86e; refuses on mismatch).
Train 2010-2017 -> Bonferroni survivors (z>=2.638 and net>0) -> validate ONCE 2018-2024 (V1-V4).
Writes outputs/hunt_h1/{train.csv, result.json, survivor_trades.csv, lab_section.json}."""
import csv
import hashlib
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import date

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "outputs", "hunt_h1")
HIST = os.path.join(ROOT, "external_data", "mt5_demo", "hist")
sys.path.insert(0, os.path.expanduser("~/.claude/skills/trillzz-challenge-math/scripts"))
Z_TRAIN, Z_VALID, SEED = 2.638, 1.645, 20261127
TIMES = ["01:00", "10:00", "11:00", "12:30", "15:00", "15:30", "16:00", "17:00", "18:00", "19:00", "20:30", "22:45"]
FX = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDJPY", "USDCHF", "USDCAD"]
GOLD_COST = {"decide": 0.35, "sealed": 0.69}
E_SPREAD = {"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDJPY": 1.0, "USDCHF": 1.5, "USDCAD": 1.5}

# ---- the 12 strategies as data: (id, name, signal, trade legs, mult)
# signal: ("intra", sym, t_from, t_to) or ("daily", sym)   trade: (t_from, t_to, next_day) ; legs: [(sym, leg_sign)]
STRATS = [
    ("M68", "G-LDN-OPEN", ("intra", "XAUUSD", "10:00", "11:00"), ("11:00", "15:00", False), [("XAUUSD", 1)], 1),
    ("M69", "G-COMEX-OPEN", ("intra", "XAUUSD", "15:30", "16:00"), ("16:00", "18:00", False), [("XAUUSD", 1)], 1),
    ("M70", "G-NY-FOLLOWS-LDN", ("intra", "XAUUSD", "10:00", "15:30"), ("15:30", "22:45", False), [("XAUUSD", 1)], 1),
    ("M71", "G-SETTLE-REV", ("intra", "XAUUSD", "19:00", "20:30"), ("20:30", "22:45", False), [("XAUUSD", 1)], -1),
    ("M72", "G-USD-LINK", ("intra", "EURUSD", "10:00", "15:30"), ("15:30", "22:45", False), [("XAUUSD", 1)], 1),
    ("M73", "G-AM-TO-PM", ("intra", "XAUUSD", "10:00", "12:30"), ("12:30", "17:00", False), [("XAUUSD", 1)], 1),
    ("M74", "G-DAILY-REV", ("daily", "XAUUSD"), ("01:00", "22:45", True), [("XAUUSD", 1)], -1),
    ("M75", "G-DOLLAR-LAG", ("daily", "EURUSD"), ("01:00", "22:45", True), [("XAUUSD", 1)], 1),
    ("M76", "G-RISKOFF-LAG", ("daily", "US500"), ("01:00", "22:45", True), [("XAUUSD", 1)], -1),
    ("M77", "F-GOLD-AUDNZD-INTRA", ("intra", "XAUUSD", "10:00", "15:30"), ("15:30", "22:45", False), [("AUDUSD", 1), ("NZDUSD", 1)], 1),
    ("M78", "F-GOLD-AUDNZD-DAILY", ("daily", "XAUUSD"), ("01:00", "22:45", True), [("AUDUSD", 1), ("NZDUSD", 1)], 1),
    ("M79", "F-EQUITY-RISKFX", ("daily", "US500"), ("01:00", "22:45", True), [("AUDUSD", 1), ("NZDUSD", 1), ("USDJPY", 1), ("USDCHF", 1)], 1),
]


def check_seal():
    h = hashlib.sha256(open(os.path.join(OUT, "HUNT_H1_PREREGISTRATION.md"), "rb").read()).hexdigest()
    if h not in open(os.path.join(OUT, "HUNT_H1_SEAL_SHA256.txt"), encoding="utf-8").read():
        raise SystemExit("hash mismatch: preregistration changed after sealing")
    return h


def load(sym):
    days = defaultdict(dict)
    for y in range(2010, 2025):
        p = os.path.join(HIST, f"{sym}_M15_{y}.csv")
        if not os.path.isfile(p):
            continue
        with open(p, newline="") as f:
            rd = csv.reader(f)
            next(rd)
            for r in rd:
                t = r[0]
                if t[:4] > "2024":
                    raise SystemExit("2025+ row: refusing")
                d = date(int(t[:4]), int(t[5:7]), int(t[8:10]))
                if d.weekday() > 4:
                    continue
                hm = t[11:16]
                dd = days[d]
                if hm in TIMES:
                    dd[hm] = float(r[1])
                dd["_close"] = float(r[4])        # rows are time-ordered: last one wins = day close
    return days


def leg_pnl(sym, dr, a, b, view):
    if sym == "XAUUSD":
        return dr * (b - a), GOLD_COST[view]
    if sym.endswith("USD"):
        g, pv = 1000 * dr * (b - a), 0.10
    else:
        g = 1000 * dr * (b - a) / b
        pv = (10.0 if sym == "USDJPY" else 0.1) / b
    if view == "decide":                       # FundedNext: raw 0.35 + slippage 0.40 pips, $0.14 commission
        return g, (0.35 + 0.40) * pv + 0.14
    return g, (E_SPREAD[sym] + 0.6) * pv + 0.14  # sealed C14 view (information only)


def run_strategy(s, data, view="decide"):
    sid, name, sig, (ta, tb, nxt), legs, mult = s
    sig_days = data[sig[1]]
    trades = []
    leg_days = [data[l[0]] for l in legs]
    anchor = sorted(leg_days[0])
    idx = {d: i for i, d in enumerate(anchor)}
    sig_sorted = sorted(sig_days)
    sig_prev = {sig_sorted[i]: sig_sorted[i - 1] for i in range(1, len(sig_sorted))}
    for d in anchor:
        if nxt:
            i = idx[d]
            if i == 0:
                continue
            sd = anchor[i - 1]                    # signal day = previous trading day of the traded market
            if sd not in sig_days or sd not in sig_prev or "_close" not in sig_days[sd] or "_close" not in sig_days[sig_prev[sd]]:
                continue
            x = sig_days[sd]["_close"] / sig_days[sig_prev[sd]]["_close"] - 1
        else:
            sd = d
            v = sig_days.get(d, {})
            if sig[2] not in v or sig[3] not in v:
                continue
            x = v[sig[3]] - v[sig[2]]
        if x == 0:
            continue
        dr = mult * (1 if x > 0 else -1)
        g = c = 0.0
        ok = True
        for (sym, ls), ld in zip(legs, leg_days):
            v = ld.get(d, {})
            if ta not in v or tb not in v:
                ok = False
                break
            gg, cc = leg_pnl(sym, dr * ls, v[ta], v[tb], view)
            g += gg
            c += cc
        if ok:
            trades.append((d, dr, g, c))
    return trades


def stats(tr):
    if not tr:
        return {"trades": 0}
    g = [t[2] for t in tr]
    net = [t[2] - t[3] for t in tr]
    sg2 = math.sqrt(sum(x * x for x in g))
    yrs = defaultdict(float)
    for t, n in zip(tr, net):
        yrs[t[0].year] += n
    y0, y1 = tr[0][0].year, tr[-1][0].year
    tpy = len(tr) / (y1 - y0 + 1)
    m = sum(net) / len(net)
    sd = math.sqrt(sum((v - m) ** 2 for v in net) / (len(net) - 1))
    return {"trades": len(tr), "trades_per_month": round(tpy / 12, 1), "gross": round(sum(g), 2), "net": round(sum(net), 2),
            "z_twin": round(sum(g) / sg2, 3) if sg2 else 0, "annual_sharpe": round(m / sd * math.sqrt(tpy), 3) if sd else 0,
            "years_pos": sum(v > 0 for v in yrs.values()), "years": len(yrs), "by_year": {str(k): round(v, 2) for k, v in sorted(yrs.items())}}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    seal = check_seal()
    syms = {"XAUUSD", "US500"} | set(FX)
    data = {s: load(s) for s in syms}
    rows, res = [], {"seal": seal, "strategies": {}}
    for s in STRATS:
        tr = run_strategy(s, data)
        trn = [t for t in tr if t[0].year <= 2017]
        st = stats(trn)
        st["survives"] = st.get("z_twin", 0) >= Z_TRAIN and st.get("net", 0) > 0
        sealed = stats([t for t in run_strategy(s, data, "sealed") if t[0].year <= 2017])
        st["net_at_sealed_costs"] = sealed.get("net")
        res["strategies"][s[0]] = {"name": s[1], "train": st}
        rows.append([s[0], s[1], st.get("trades"), st.get("trades_per_month"), st.get("gross"), st.get("net"), st.get("z_twin"),
                     st.get("annual_sharpe"), st.get("years_pos"), st.get("years"), st["survives"], st["net_at_sealed_costs"]])
    with open(os.path.join(OUT, "train.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["id", "name", "trades", "per_month", "gross_usd", "net_usd", "z_twin", "annual_sharpe", "years_pos", "years", "survives", "net_sealed_costs"])
        w.writerows(rows)
    print("TRAINING 2010-2017 (gold P&L per 1 oz, FX per 0.01 lot per leg)")
    for r in rows:
        print(" | ".join(map(str, r)))
    # validation, survivors only, once
    import challenge_math as cm

    class A:  # challenge rules: Stellar Lite 2-step, 1% risk
        risk, t1, t2, daily, maxloss, months, sims = 1.0, 8, 4, 4, 8, 6, 20000
    survivors = [s for s in STRATS if res["strategies"][s[0]]["train"]["survives"]]
    lab_trades = {}
    for s in survivors:
        tr = [t for t in run_strategy(s, data) if t[0].year >= 2018]
        v = stats(tr)
        rng = random.Random(SEED)
        actual = sum(t[2] - t[3] for t in tr)
        sims = [sum((t[2] if rng.random() < 0.5 else -t[2]) - t[3] for t in tr) for _ in range(1000)]
        v["twin_mc_p"] = sum(1 for x in sims if x >= actual) / 1000
        a = A()
        a.tpm = max(v["trades_per_month"], 0.5)
        luck = cm.simulate(a, sharpe=0.0)["p_both"]
        mine = cm.simulate(a, sharpe=v["annual_sharpe"])["p_both"]
        v.update({"pass6m_strategy": round(mine, 3), "pass6m_luck": round(luck, 3)})
        W = {"V1_net_pos": v["net"] > 0, "V2_twin_z": v["z_twin"] >= Z_VALID, "V3_years_4of7": v["years_pos"] >= 4,
             "V4_2x_luck": mine >= 2 * luck}
        v["criteria"], v["WIN"] = W, all(W.values())
        res["strategies"][s[0]]["valid"] = v
        lab_trades[s[0]] = [[str(t[0]), t[1], round(t[2] - t[3], 3)] for t in tr]
        print("VALID", s[0], s[1], json.dumps({k: v[k] for k in v if k != "by_year"}))
    res["survivors"] = [s[0] for s in survivors]
    res["winners"] = [s[0] for s in survivors if res["strategies"][s[0]]["valid"]["WIN"]]
    json.dump(res, open(os.path.join(OUT, "result.json"), "w", encoding="utf-8"), indent=1)
    json.dump({"result": res, "valid_trades": lab_trades}, open(os.path.join(OUT, "lab_section.json"), "w", encoding="utf-8"), separators=(",", ":"))
    print("SURVIVORS:", res["survivors"], "WINNERS:", res["winners"])


if __name__ == "__main__":
    main()
