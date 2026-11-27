"""Executes outputs/s030_oot/S030_OOT_REGISTER.md (sealed). Frozen S030 on 2015-2022, conservative costs, engine v2."""
import os, sys, json, hashlib
from datetime import datetime
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); O = os.path.join(ROOT, "outputs", "s030_oot")
reg = os.path.join(O, "S030_OOT_REGISTER.md")
assert hashlib.sha256(open(reg, "rb").read()).hexdigest() in open(os.path.join(O, "S030_OOT_REGISTER_SEAL_SHA256.txt")).read(), "seal mismatch"
sys.path.insert(0, HERE)
src = open(os.path.join(HERE, "run15.py"), encoding="utf-8").read().split("# ======================= RUN")[0]
g = {"__file__": os.path.join(HERE, "run15.py"), "__name__": "run15_defs"}; exec(compile(src, "run15_defs", "exec"), g)
E = g["E"]; V = g["V"]
import strategies_batch2 as SB2

# conservative costs (register)
E.BASE_SPREAD.update({"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6})
E.SCEN["cons"] = (1.0, 0.3); E.SCEN["cons_stress"] = (1.5, 1.0); C14 = 0.14
g["M_TOTAL"] = 101

def bars(sym):
    b = g["make_bars"](sym, 2014, 2022); keep = [i for i, t in enumerate(b.t) if t >= "2014.07.01"]
    c = E.Bars.__new__(E.Bars); c.sym = sym
    for k in ("t", "o", "h", "l", "c", "v", "dt", "hour", "minute", "wd", "date"): setattr(c, k, [getattr(b, k)[i] for i in keep])
    c.n = len(c.t); c.idx = {s: i for i, s in enumerate(c.t)}
    c.pre_gap = [False] * c.n
    for i in range(c.n - 1):
        if (c.dt[i + 1] - c.dt[i]).total_seconds() > 3600: c.pre_gap[i] = True
    c.pre_gap[-1] = True
    return c
for s in E.SYMS: E._cache[s] = bars(s)
assert max(E._cache[s].t[-1] for s in E.SYMS) < "2023"
E.START_TRADING = "2015.01.01 00:00:00"
rows = SB2.s030({"mode": "rev", "k": 0.5})
assert rows and all("2015" <= r[2][:4] <= "2022" for r in rows)

YRS = [str(y) for y in range(2015, 2023)]
res = {"register_seal": hashlib.sha256(open(reg, "rb").read()).hexdigest(), "signals": len(rows)}
for sc in ("cons", "cons_stress"):
    tr = g["b_trades_with_twins"](rows, sc, C14); nets = [x["net"] for x in tr]; yr = g["yearly"](tr, nets, YRS)
    res[sc] = dict(n=len(tr), net=round(sum(nets), 2), pf=g["pf"](nets), pos_years=sum(1 for v in yr.values() if v > 0), years=yr,
                   by_pair={s: round(sum(x["net"] for x in tr if x["sym"] == s), 2) for s in E.SYMS}, win_rate=round(sum(1 for v in nets if v > 0) / len(nets), 3))
tr = g["b_trades_with_twins"](rows, "cons", C14); nets = [x["net"] for x in tr]
tw, _ = g["twin_null"](tr, C14, "SW0", sum(nets)); res["twin"] = tw
days = sorted({d for s in E.SYMS for d in E._cache[s].date if "2015" <= d[:4] <= "2022"})
res["bootstrap"] = g["block_boot"](tr, nets, days)
E.SCEN["zero"] = (0.0, 0.0); gz = V.simulate_v2(rows, "zero", commission=0.0)
res["gross_pips_per_trade"] = round(sum(x["pips"] for x in gz) / len(gz), 3)
res["net_pips_per_trade"] = round(sum(x["pips"] for x in tr) / len(tr) - C14 / 0.10, 3)
c1 = res["cons"]["pos_years"] >= 6; c2 = tw["p_RC"] < 0.01
res["decision"] = dict(years_ok=c1, null_ok=c2, verdict="PASS" if (c1 and c2) else "REJECT")
json.dump(res, open(os.path.join(O, "s030_oot_results.json"), "w"), indent=1)
with open(os.path.join(O, "S030_OOT_signals.csv"), "w") as fh:
    fh.write("strategy_id,symbol,signal_bar_open,side,stop_pips,target_pips,max_hold_bars\n")
    for r in rows: fh.write(",".join(str(v) for v in r) + "\n")
print(json.dumps(res, indent=1))
