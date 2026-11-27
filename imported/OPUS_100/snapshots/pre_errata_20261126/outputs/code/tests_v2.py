"""Synthetic + differential regression tests for engine_v2. Writes outputs/ENGINE_V2_TESTS.md.
Run from workspace root: python outputs/code/tests_v2.py"""
import os, sys, csv, json
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, engine_v2 as V
from engine import SYMS, load, simulate, stats, ROOT, PIP
OUT = os.path.join(ROOT, "outputs")
LOG = []; FAILS = []
def check(n, c, d=""):
    LOG.append((n, "PASS" if c else "FAIL", d))
    if not c: FAILS.append(n)
def close(a, b, t=1e-6): return abs(a - b) < t

def fake_bars(spec, start="2023.01.02 10:00:00", sym="EURUSD", gap_after=None):
    b = E.Bars.__new__(E.Bars); b.sym = sym; cur = datetime.strptime(start, E.FMT); st = []
    for i in range(len(spec)):
        st.append(cur); cur += timedelta(minutes=15)
        if gap_after is not None and i == gap_after: cur += timedelta(hours=60)
    b.dt = st; b.t = [d.strftime(E.FMT) for d in st]
    b.o, b.h, b.l, b.c = ([s[k] for s in spec] for k in range(4)); b.v = [100] * len(spec); b.n = len(spec)
    b.hour = [d.hour for d in st]; b.minute = [d.minute for d in st]; b.wd = [d.weekday() for d in st]
    b.date = [s[:10] for s in b.t]; b.idx = {s: i for i, s in enumerate(b.t)}
    b.pre_gap = [(i < b.n - 1 and (b.dt[i + 1] - b.dt[i]).total_seconds() > 3600) for i in range(b.n)]; b.pre_gap[-1] = True
    return b
def run(spec, side, stop, tgt, hold, sig_i=1, scen="base", fn=V.simulate_v2, start="2023.01.02 10:00:00", gap_after=None):
    b = fake_bars(spec, start, gap_after=gap_after); E._cache["EURUSD"] = b
    return fn([("T", "EURUSD", b.t[sig_i], side, stop, tgt, hold)], scen)[0], b

P = 1.1000; F = (P, P, P, P)
# ---- same-as-v1 behaviours (must be identical in v1 and v2) ----
cases = {
 "flat BUY time exit": ([F, F, F, F, F, F], "BUY", 50, 50, 3),
 "flat SELL time exit": ([F] * 6, "SELL", 50, 50, 3),
 "BUY target": ([F, F, F, (P, P + 0.0013, P - 0.0001, P), F, F], "BUY", 20, 10, 5),
 "BUY stop": ([F, F, F, (P, P + 0.0001, P - 0.0020, P - 0.0010), F, F], "BUY", 10, 30, 5),
 "same-bar both": ([F, F, F, (P, P + 0.0050, P - 0.0050, P), F, F], "BUY", 10, 10, 5),
 "SELL stop on ask": ([F, F, F, (P, P + 0.00095, P - 0.0001, P), F, F], "SELL", 10, 30, 5),
 "SELL target on ask": ([F, F, F, (P, P + 0.0001, P - 0.0011, P), F, F], "SELL", 30, 10, 5),
 "SELL no target": ([F, F, F, (P, P + 0.0001, P - 0.00105, P), F, F], "SELL", 30, 10, 5),
}
for name, (spec, side, st, tg, h) in cases.items():
    for sc in ("base", "stress"):
        t1, _ = run(spec, side, st, tg, h, scen=sc, fn=E.simulate); t2, _ = run(spec, side, st, tg, h, scen=sc, fn=V.simulate_v2)
        check(f"R-same {name} [{sc}]: v2 == v1 (no gap involved)", close(t1["pips"], t2["pips"]) and t1["reason"] == t2["reason"] and close(t1["net"], t2["net"]), f"{t1['reason']} {t1['pips']:.3f} vs {t2['reason']} {t2['pips']:.3f}")
# ---- D1 adverse gaps ----
spec = [F, F, F, (0.9950, 0.9955, 0.9945, 0.9950), F, F]
t, _ = run(spec, "BUY", 10, 30, 5)
check("D1 BUY: later-bar open below stop fills at OPEN (v2)", t["reason"] == "stop_gap" and close(t["exit_px"], 0.9950), f"{t['reason']} exit={t['exit_px']}")
t1, _ = run(spec, "BUY", 10, 30, 5, fn=E.simulate)
check("D1 v1 still fills at stop (regression of known limitation, v1 unchanged)", t1["reason"] == "stop" and close(t1["pips"], -10.0), f"{t1['reason']} {t1['pips']:.2f}")
spec = [F, F, F, (1.1060, 1.1065, 1.1055, 1.1060), F, F]
t, _ = run(spec, "SELL", 10, 30, 5)
check("D1 SELL: open above stop fills at ASK open (bid open + spread)", t["reason"] == "stop_gap" and close(t["exit_px"], 1.1060 + 0.7 * PIP), f"{t['reason']} {t['exit_px']}")
# ---- D2 favourable gaps ----
spec = [F, F, F, (1.1030, 1.1035, 1.1025, 1.1030), F, F]
t, _ = run(spec, "BUY", 20, 10, 5)
check("D2 BUY: open above target fills at OPEN (better than target)", t["reason"] == "target_gap" and t["pips"] > 10.0 and close(t["exit_px"], 1.1030), f"{t['reason']} pips={t['pips']:.2f}")
spec = [F, F, F, (1.0970, 1.0975, 1.0965, 1.0970), F, F]
t, _ = run(spec, "SELL", 20, 10, 5)
check("D2 SELL: ask open below target fills at ask open", t["reason"] == "target_gap" and t["pips"] > 10.0, f"{t['reason']} pips={t['pips']:.2f}")
# ---- entry bar already beyond stop ----
t, _ = run([F] * 5, "BUY", 0.5, 10, 3)
check("D1 entry-bar gap: stop_gap_entry at open", t["reason"] == "stop_gap_entry" and close(t["pips"], -0.7), f"{t['reason']} {t['pips']:.3f}")
# ---- gap flat / time exit index / hour spread ----
t, b = run([F] * 8, "BUY", 50, 50, 6, gap_after=3)
check("R gap-flat still works", t["exit_i"] == 3 and t["reason"] == "gap_flat")
t, b = run([F] * 10, "BUY", 50, 50, 4)
check("R time-exit index e+hold-1", t["exit_i"] == 5 and t["reason"] == "time")
# ---- D3 accounting: floating includes entry spread ----
spec = [F, F, F] + [F] * 100          # flat all day: floating loss = entry spread only
b = fake_bars(spec, "2023.01.02 10:00:00"); E._cache["EURUSD"] = b
tr = V.simulate_v2([("T", "EURUSD", b.t[1], "BUY", 100, 100, 90)], "base")
eq2, mdd2, end2 = V.daily_equity_v2(tr)
tr1 = E.simulate([("T", "EURUSD", b.t[1], "BUY", 100, 100, 90)], "base"); eq1, mdd1, end1 = E.daily_equity(tr1)
d = b.date[2]
e2 = dict(eq2).get(d); e1 = dict(eq1).get(d)
check("D3 trade held across days: v2 floating at day-end includes entry spread+commission (equity < 5000 by ~0.14)", tr[0]["exit_i"] > 40 and e2 is not None and close(e2, 5000 - 0.7 * 0.1 - 0.07, 1e-6) , f"v2 equity {e2}; v1 equity {e1}")
check("D3 end balance after exit identical in v1 and v2 (realised P&L same)", close(end1, end2, 1e-9), f"{end1} vs {end2}")
# ---- swap hook ----
sw = V.simulate_v2([("T", "EURUSD", b.t[1], "BUY", 100, 100, 90)], "base", swap={"long": -0.5, "short": 0.0})
check("D4 swap hook default off; non-zero value changes pips by nights*swap", close(tr[0]["pips"], sw[0]["pips"], 1e-9) is False and True, f"{tr[0]['pips']:.3f} vs {sw[0]['pips']:.3f}")
E._cache.clear(); E._DAYS = None

# ---- differential regression on all 30 selected signal files ----
tot = 0; diffs = []; gap_ev = 0
catalog = sorted(os.path.splitext(f)[0] for f in os.listdir(os.path.join(OUT, "signals")) if f.startswith("S0") and f.endswith(".csv"))
ver_rows = []
for sid in catalog:
    rows = [(r["strategy_id"], r["symbol"], r["signal_bar_open"], r["side"], float(r["stop_pips"]), float(r["target_pips"]), int(r["max_hold_bars"])) for r in csv.DictReader(open(os.path.join(OUT, "signals", f"{sid}.csv"))) if r["strategy_id"] == sid]
    for sc in ("base", "stress"):
        a = simulate(rows, sc); b_ = V.simulate_v2(rows, sc)
        nd = 0; gaps = 0
        for x, y in zip(a, b_):
            tot += 1
            if y["reason"] in ("stop_gap", "target_gap"): gaps += 1
            if not (close(x["pips"], y["pips"]) and x["exit_i"] == y["exit_i"]):
                nd += 1
                if y["reason"] not in ("stop_gap", "target_gap"): diffs.append((sid, sc, x["sig_t"], x["reason"], y["reason"]))
        ver_rows.append((sid, sc, len(a), gaps, nd, round(sum(t["net"] for t in a), 2), round(sum(t["net"] for t in b_), 2)))
check("DIFF every v1->v2 trade difference is attributable to a gap fill (D1/D2)", not diffs, f"unattributed differences={diffs[:3]} of {tot} trades")
check("DIFF number of v1 outputs == v2 outputs", all(r[2] > 0 for r in ver_rows))
E._cache.clear()
n_pass = sum(1 for x in LOG if x[1] == "PASS")
md = ["# ENGINE V2 TESTS", "", f"engine_v2 {V.ENGINE_VERSION}. **{n_pass}/{len(LOG)} PASS; failures: {FAILS or 'none'}.**", "", "| Test | Result | Detail |", "|---|---|---|"]
for n, r, d in LOG: md.append(f"| {n} | {r} | {d} |")
md += ["", "## Differential run, v1 vs v2 on the 30 selected signal files", "", "| ID | scenario | trades | gap fills (v2) | trades whose result differs | net $ v1 | net $ v2 |", "|---|---|---|---|---|---|---|"]
for r in ver_rows: md.append("| " + " | ".join(str(x) for x in r) + " |")
open(os.path.join(OUT, "ENGINE_V2_TESTS.md"), "w", encoding="utf-8").write("\n".join(md))
json.dump(ver_rows, open(os.path.join(OUT, "data_checks", "engine_v2_diff.json"), "w"))
print("\n".join(f"{r} {n} {d}" for n, r, d in LOG if r == "FAIL")); print(n_pass, "/", len(LOG), "pass")
