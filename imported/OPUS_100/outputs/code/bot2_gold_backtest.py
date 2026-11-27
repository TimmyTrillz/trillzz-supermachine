"""DESCRIPTIVE backtest of bot #2's rule (gold 12-month trend, 2-sigma stop, monthly) at the bot's own sizing:
$100k demo, 0.8% = $800 risk per position, whole-ounce lots (0.01 lot = 1 oz), notional <= balance.
Reuses edge2_replay.py data + mechanics (World Bank MONTHLY AVERAGE gold, stop checked at month ends only, financing = rate + 2.5%).
Not a new trial (gold leg already seen in the owner-override replay). Data to 2024-12 only."""
import os, sys, json, math
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
src = open(os.path.join(HERE, "edge2_replay.py"), encoding="utf-8").read().split("mon, segs = run()")[0]
g = {"__file__": os.path.join(HERE, "edge2_replay.py"), "__name__": "e2"}; exec(compile(src, "e2", "exec"), g)
PX, sigma, rate, mi, COST = g["PX"]["GOLD"], g["sigma"], g["rate"], g["mi"], g["COST"]["GOLD"]
A, RISK = 100000.0, 800.0
def run(a, b, markup=2.5, cost_mult=1.0):
    bal = A; pos = None; mon = {}; trades = []; skipped = 0
    for k in range(mi(a, 1) - 1, mi(b, 12)):
        if k not in PX or k - 12 not in PX or k + 1 not in PX: continue
        d = 1 if math.log(PX[k] / PX[k - 12]) > 0 else -1
        if pos and pos["dir"] != d: trades.append(pos); pos = None
        if pos is None:
            s = sigma("GOLD", k)
            if not s: continue
            oz = math.floor(RISK / (2 * s * PX[k] + COST * PX[k]))           # whole ounces that fit the $800 slot incl. cost
            oz = min(oz, math.floor(bal / PX[k]))
            if oz < 1: skipped += 1; continue
            pos = dict(dir=d, entry=PX[k], stop=2 * s, oz=oz, k0=k, pnl=-oz * PX[k] * COST * cost_mult)
            net0 = pos["pnl"]
        else: net0 = 0.0
        stopped = pos["dir"] * (PX[k + 1] / pos["entry"] - 1) <= -pos["stop"]
        move = pos["oz"] * (PX[k + 1] - PX[k]) * pos["dir"]
        fin = -pos["oz"] * PX[k] * ((rate("GOLD", k) + markup) if pos["dir"] > 0 else (markup - rate("GOLD", k))) / 1200
        net = move + fin + net0; pos["pnl"] += move + fin
        mon[k + 1] = mon.get(k + 1, 0.0) + net; bal += net
        if stopped: pos["stopped"] = True; trades.append(pos); pos = None
    if pos: trades.append(pos)
    return mon, trades, skipped
def stats(mon, trades, a, b):
    ks = sorted(k for k in mon if mi(a, 1) <= k <= mi(b, 12)); xs = [mon[k] for k in ks]
    e = pk = mdd = 0.0
    for x in xs: e += x; pk = max(pk, e); mdd = max(mdd, pk - e)
    yrs = {y: round(sum(mon.get(mi(y, q), 0) for q in range(1, 13)), 0) for y in range(a, b + 1)}
    m = sum(xs) / len(xs); sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    tr = [t for t in trades if mi(a, 1) - 1 <= t["k0"] <= mi(b, 12)]
    return dict(net_usd=round(e, 0), per_year_usd=round(e / (len(xs) / 12), 0), per_year_pct_of_100k=round(100 * e / (len(xs) / 12) / A, 2),
                worst_drawdown_usd=round(mdd, 0), sharpe_annual=round(m / sd * math.sqrt(12), 2), trades=len(tr),
                stopped=sum(1 for t in tr if t.get("stopped")), winning_trades=sum(1 for t in tr if t["pnl"] > 0),
                positive_years=sum(1 for v in yrs.values() if v > 0), years=len(yrs), by_year=yrs)
OUT = {}
for lab, (a, b) in {"2005_2024": (2005, 2024), "2010_2024": (2010, 2024), "2005_2009": (2005, 2009)}.items():
    mon, tr, sk = run(a, b); OUT[lab] = dict(stats(mon, tr, a, b), months_skipped_min_lot=sk)
    smon, str_, _ = run(a, b, markup=5.0, cost_mult=2.0); OUT[lab]["stress_2x_cost_5pct_markup_net_usd"] = round(sum(smon.values()), 0)
os.makedirs(os.path.join(ROOT, "outputs", "forward", "GOLDTREND"), exist_ok=True)
json.dump(OUT, open(os.path.join(ROOT, "outputs", "forward", "GOLDTREND", "bot2_backtest.json"), "w"), indent=1)
for lab, r in OUT.items():
    print(lab, {k: v for k, v in r.items() if k != "by_year"})
print("by year 2005-2024:", OUT["2005_2024"]["by_year"])
