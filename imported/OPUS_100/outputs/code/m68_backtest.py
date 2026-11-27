"""M68 sealed backtest (run ONCE): low-tick-volume daily cross-sectional FX reversal, exactly per
outputs/dev/M68/M68_PREREGISTRATION.md (seal 58fad230). Refuses to run if the preregistration changed."""
import os, sys, csv, math, json, hashlib, random
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
PRE = os.path.join(ROOT, "outputs", "dev", "M68", "M68_PREREGISTRATION.md")
assert hashlib.sha256(open(PRE, "rb").read()).hexdigest() in open(os.path.join(ROOT, "outputs", "dev", "M68", "M68_SEAL_SHA256.txt")).read(), "seal mismatch"
D = os.path.join(ROOT, "DATA_EXT", "mt5_demo_2010_2024")
SPREAD = {"EURUSD": 1.0, "USDJPY": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDCAD": 1.4, "USDCHF": 1.4, "EURGBP": 1.4}
P = sorted(SPREAD)
A0, RISK, CAP, DAILY, HALT = 5000.0, 30.0, 40.0, 100.0, 300.0

# ---------- load ----------
B = {}
for p in P:
    T, O, H, L, C, V = [], [], [], [], [], []
    for y in range(2010, 2025):
        for r in csv.DictReader(open(os.path.join(D, f"{p}_M15_{y}.csv"), encoding="utf-8")):
            T.append(r["server_time"]); O.append(float(r["open"])); H.append(float(r["high"])); L.append(float(r["low"])); C.append(float(r["close"])); V.append(float(r["tick_volume"]))
    B[p] = dict(T=T, O=O, H=H, L=L, C=C, V=V, idx={t: i for i, t in enumerate(T)})
pip = {p: 0.01 if p.endswith("JPY") else 0.0001 for p in P}
def pv(p, t):                                               # $ per pip per 0.01 lot at time t
    b = B[p]; i = b["idx"][t]; px = b["O"][i]
    if p.endswith("USD"): return 0.10
    if p == "EURGBP":
        g = B["GBPUSD"]; j = g["idx"].get(t); return 0.10 * (g["O"][j] if j is not None else 1.30)
    if p.endswith("JPY"): return 10.0 / px
    return 0.10 / px
# signal days: dates whose 02:00 bar exists for all pairs, weekday Mon-Fri
import datetime as dt
def wd(t): return dt.date(int(t[:4]), int(t[5:7]), int(t[8:10])).weekday()
days = sorted(set.intersection(*[{t for t in B[p]["T"] if t[11:16] == "02:00"} for p in P]))
days = [t for t in days if wd(t) < 5]
hist = {p: [] for p in P}                                    # (ret24, vol24) per signal day
UNION = sorted(set().union(*[set(B[p]["T"]) for p in P])); UI = {t: i for i, t in enumerate(UNION)}

equity = A0; halted = False; daily = []; trades = []; halt_day = None
for di, t in enumerate(days):
    feats = {}
    for p in P:
        b = B[p]; i = b["idx"][t]
        if i < 96: break
        r24 = (b["O"][i] - b["O"][i - 96]) / pip[p]; v24 = sum(b["V"][i - 96:i])
        feats[p] = (r24, v24)
    if len(feats) < len(P): continue
    ready = all(len(hist[p]) >= 20 for p in P)
    sel = []
    if ready and not halted:
        z = {}
        for p in P:
            h = hist[p][-20:]; rms = math.sqrt(sum(x[0] ** 2 for x in h) / 20); vm = sum(x[1] for x in h) / 20
            z[p] = (feats[p][1] / vm, feats[p][0] / rms, rms)
        low = sorted(P, key=lambda p: (z[p][0], p))[:4]
        byret = sorted(low, key=lambda p: (z[p][1], p))
        sel = [(p, +1, z[p][2]) for p in byret[:2]] + [(p, -1, z[p][2]) for p in byret[2:]]
    for p in P: hist[p].append(feats[p])
    if not sel: continue
    # exit time: next signal day's 02:00 (Mon-Thu) or Friday 21:00 bar
    if wd(t) == 4:
        ex = next((u for u in UNION[UI[t]:] if u[:10] == t[:10] and u[11:16] >= "21:00"), None)
    else:
        ex = days[di + 1] if di + 1 < len(days) else None
    if ex is None: continue
    legs = []
    for p, d, rms in sel:
        stop = 2.0 * rms; v = pv(p, t); cost_pips = SPREAD[p] + 0.6
        per001 = (stop + cost_pips) * v + 0.14
        if per001 > CAP: continue
        k = int(RISK / per001 + 1e-9)
        if k < 1: continue
        e = B[p]["O"][B[p]["idx"][t]]
        legs.append(dict(p=p, d=d, k=k, e=e, sl=e - d * stop * pip[p], v=v, cost=k * (cost_pips * v + 0.14), open=True, pnl=0.0, exit=None))
    nights = 0 if wd(t) == 4 else (3 if wd(t) == 2 else 1)
    for lg in legs: lg["cost"] += lg["k"] * 0.5 * nights * lg["v"]
    day_start_eq = equity; cur_day = t[:10]; paused = False
    i0, i1 = UI[t], UI[ex]
    for ui in range(i0, i1):
        u = UNION[ui]
        if u[:10] != cur_day:
            cur_day = u[:10]; day_start_eq = equity + sum(l["pnl"] for l in legs if l["open"]) - 0.0
        for lg in legs:
            if not lg["open"]: continue
            b = B[lg["p"]]; j = b["idx"].get(u)
            if j is None: continue
            hit = (b["L"][j] <= lg["sl"]) if lg["d"] > 0 else (b["H"][j] >= lg["sl"])
            px = lg["sl"] if hit else b["C"][j]
            lg["pnl"] = lg["d"] * (px - lg["e"]) / pip[lg["p"]] * lg["v"] * lg["k"]
            if hit: lg["open"] = False; lg["exit"] = "STOP"
        eq_now = equity + sum(l["pnl"] for l in legs) - sum(l["cost"] for l in legs)
        if eq_now - day_start_eq <= -DAILY or A0 - eq_now >= HALT:
            for lg in legs:
                if lg["open"]: lg["open"] = False; lg["exit"] = "DAILY_PAUSE" if A0 - eq_now < HALT else "HALT"
            if A0 - eq_now >= HALT: halted = True; halt_day = u
            break
    for lg in legs:
        if lg["open"]:
            b = B[lg["p"]]; j = b["idx"][ex]
            lg["pnl"] = lg["d"] * (b["O"][j] - lg["e"]) / pip[lg["p"]] * lg["v"] * lg["k"]; lg["exit"] = "TIME"
    net = sum(l["pnl"] - l["cost"] for l in legs); equity += net
    daily.append((t[:10], net)); trades += [dict(day=t[:10], p=l["p"], d=l["d"], lots=l["k"] / 100, net=round(l["pnl"] - l["cost"], 2), exit=l["exit"]) for l in legs]
    if halted: break

# ---------- report ----------
xs = [x for _, x in daily]; n = len(xs); m = sum(xs) / n; sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (n - 1))
t_stat = m / sd * math.sqrt(n)
h1 = sum(x for d, x in daily if d < "2018"); h2 = sum(x for d, x in daily if d >= "2018")
mon = {}
for d, x in daily: mon[d[:7]] = mon.get(d[:7], 0.0) + x
eqc, pk, mdd = 0.0, 0.0, 0.0
for x in xs: eqc += x; pk = max(pk, eqc); mdd = max(mdd, pk - eqc)
def scorecard(series):                                         # rolling monthly starts; FundedNext 8% then 4%, 8% static, daily 4% (approx: day net)
    res = []
    for s0 in range(0, len(series), 21):
        ph, e, out = 1, 0.0, "RUNNING"
        for x in series[s0:]:
            if x <= -0.04 * A0: out = "FAIL"; break
            e += x
            if e <= -0.08 * A0: out = "FAIL"; break
            if ph == 1 and e >= 0.08 * A0: ph, e = 2, 0.0; continue
            if ph == 2 and e >= 0.04 * A0: out = "PASS"; break
        res.append(out)
    return sum(r == "PASS" for r in res) / len(res), sum(r == "FAIL" for r in res) / len(res)
pp, pf = scorecard(xs)
rng = random.Random(20261127); lb = [scorecard([x * (1 if rng.random() < 0.5 else -1) for x in xs]) for _ in range(200)]
OUT = dict(seal="58fad230", days_traded=n, legs=len(trades), legs_per_month=round(len(trades) / (n / 21), 1), net_usd=round(sum(xs), 2),
           per_month_pct=round(100 * sum(xs) / A0 / (n / 21), 3), t_stat=round(t_stat, 2), t_needed=3.36,
           half_2010_2017=round(h1, 2), half_2018_2024=round(h2, 2), halted=halted, halt_day=halt_day,
           worst_drawdown_usd=round(mdd, 2), losing_months=f"{sum(v < 0 for v in mon.values())}/{len(mon)}",
           exits={k: sum(1 for tr in trades if tr["exit"] == k) for k in ("TIME", "STOP", "DAILY_PAUSE", "HALT")},
           annual_sharpe=round(m / sd * math.sqrt(252), 2), fundednext_rolling_pass=round(pp, 3), fundednext_rolling_fail=round(pf, 3),
           luck_baseline_pass=round(sum(a for a, _ in lb) / len(lb), 3), luck_baseline_fail=round(sum(b for _, b in lb) / len(lb), 3))
OUT["PASS"] = OUT["t_stat"] >= 3.36 and h1 > 0 and h2 > 0 and not halted
os.makedirs(os.path.join(ROOT, "outputs", "dev", "M68"), exist_ok=True)
json.dump(dict(OUT, by_month={k: round(v, 2) for k, v in mon.items()}), open(os.path.join(ROOT, "outputs", "dev", "M68", "m68_backtest_result.json"), "w"), indent=1)
with open(os.path.join(ROOT, "outputs", "dev", "M68", "m68_trades.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(trades[0])); w.writeheader(); w.writerows(trades)
print(json.dumps(OUT, indent=1))
