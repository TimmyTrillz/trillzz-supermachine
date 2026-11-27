"""ERRATA 2026-11-26: (1) independent check of the broker clock in US/EU daylight-saving mismatch weeks;
(2) rescore every selected signal file at C14 commission ($0.14 per 0.01-lot round trip) beside the recorded C07 ($0.07);
(3) S034 and S040 under the corrected EU-DST clock (the pre-registered verdicts are NOT re-decided; this is a correction record).
Original files, signals, ledger rows and frozen documents are not modified; outputs are new files. Run from workspace root."""
import os, sys, csv, json, math, random, hashlib
from datetime import date, datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, engine_v2 as V
from engine import load, stats, SYMS, PIP, ROOT, BASE_SPREAD, Emitter
OUT = os.path.join(ROOT, "outputs"); D = os.path.join(OUT, "errata_20261126"); os.makedirs(D, exist_ok=True)
C07, C14 = 0.07, 0.14

def nth_sunday(y, m, n):
    d = date(y, m, 1)
    while d.weekday() != 6: d += timedelta(days=1)
    return d + timedelta(days=7 * (n - 1))
def last_sunday(y, m):
    d = date(y, m + 1, 1) - timedelta(days=1)
    while d.weekday() != 6: d -= timedelta(days=1)
    return d
def us_dst(d): return nth_sunday(d.year, 3, 2) <= d < nth_sunday(d.year, 11, 1)
def eu_dst(d): return last_sunday(d.year, 3) <= d < last_sunday(d.year, 10)   # UK and EU share these dates
def parse(s): return datetime.strptime(s, "%Y.%m.%d").date()
def mismatch(d): return us_dst(d) and not eu_dst(d)
EU = lambda d: 3 if eu_dst(d) else 2          # hypothesis A: broker = UTC+2/+3 on EU dates
NY = lambda d: 3 if us_dst(d) else 2          # hypothesis B (used earlier): broker = New York + 7h
def ny_to_broker(d, h, off): return h + (4 if us_dst(d) else 5) + off(d)
def london_to_broker(d, h, off): return h - (1 if eu_dst(d) else 0) + off(d)

# ---------- (1) clock check: US 08:30 ET data-release spike in mismatch weeks ----------
clock = {}
for sym in SYMS:
    b = load(sym); acc = {"mm_1430": [], "mm_1530": [], "nm_1430": [], "nm_1530": []}
    for i in range(1, b.n):
        d = parse(b.date[i])
        if not (2023 <= d.year <= 2024) or d.weekday() >= 5: continue
        hm = b.t[i][11:16]
        if hm not in ("14:30", "15:30"): continue
        move = abs(b.c[i] - b.o[i]) / PIP
        acc[("mm_" if mismatch(d) else "nm_") + hm.replace(":", "")].append((b.v[i], move))
    clock[sym] = {k: dict(n=len(v), mean_tickvol=round(sum(x[0] for x in v) / len(v), 1), mean_abs_pips=round(sum(x[1] for x in v) / len(v), 2)) for k, v in acc.items()}
mm_votes = sum(1 for s in SYMS if clock[s]["mm_1430"]["mean_tickvol"] > clock[s]["mm_1530"]["mean_tickvol"])
nm_votes = sum(1 for s in SYMS if clock[s]["nm_1530"]["mean_tickvol"] > clock[s]["nm_1430"]["mean_tickvol"])

# ---------- (2) C14 rescore of all selected signal files ----------
def read_sig(sid):
    p = os.path.join(OUT, "signals", f"{sid}.csv")
    return [(r["strategy_id"], r["symbol"], r["signal_bar_open"], r["side"], float(r["stop_pips"]), float(r["target_pips"]), int(r["max_hold_bars"])) for r in csv.DictReader(open(p))]
sids = sorted(os.path.splitext(f)[0] for f in os.listdir(os.path.join(OUT, "signals")) if f.startswith("S") and f.endswith(".csv"))
rows = []
for sid in sids:
    sg = read_sig(sid)
    rec = {}
    for sc in ("base", "stress"):
        for cname, cv in (("C07", C07), ("C14", C14)):
            t = V.simulate_v2(sg, sc, commission=cv)
            rec[(sc, cname)] = {y: stats([x for x in t if x["year"] == y]) for y in ("2023", "2024")}
    for sc in ("base", "stress"):
        a, c = rec[(sc, "C07")], rec[(sc, "C14")]
        rows.append([sid, sc, a["2023"]["n"] + a["2024"]["n"], a["2023"]["net"], a["2024"]["net"], round(a["2023"]["net"] + a["2024"]["net"], 2),
                     c["2023"]["net"], c["2024"]["net"], round(c["2023"]["net"] + c["2024"]["net"], 2),
                     "yes" if c["2023"]["net"] > 0 and c["2024"]["net"] > 0 else "no"])
with open(os.path.join(D, "C14_RESCORE_ALL_SIGNALS.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["strategy_id", "scenario", "trades", "C07_net_2023", "C07_net_2024", "C07_total", "C14_net_2023", "C14_net_2024", "C14_total", "C14_positive_both_years"]); w.writerows(rows)
pos_c14 = sorted({r[0] for r in rows if r[1] == "stress" and r[9] == "yes"} & {r[0] for r in rows if r[1] == "base" and r[9] == "yes"})

# ---------- (3) corrected-clock schedules for S034 and S040 ----------
b_e = load("EURUSD")
DAYS = sorted({d for d in b_e.date if "2023.01.01" <= d <= "2024.12.31" and parse(d).weekday() < 5})
def schedule_rows(sym, side, start_fn, end_fn, sid):
    b = load(sym); em = Emitter(sid); out = []
    for d in DAYS:
        dd = parse(d); h0, h1 = start_fn(dd), end_fn(dd)
        sig_t = (datetime.strptime(d + " %02d:00:00" % h0, E.FMT) - timedelta(minutes=15)).strftime(E.FMT)
        i = b.idx.get(sig_t)
        if i is None or b.t[i + 1][11:16] != "%02d:00" % h0: continue
        if em.emit(b, i, side, 50, 100, (h1 - h0) * 4): out.append(em.rows[-1])
    return out
def evaluate(rr):
    res = {}
    E.SCEN["zero"] = (0.0, 0.0)
    g = V.simulate_v2(rr, "zero", commission=0.0); res["n"] = len(rr); res["gross_pips"] = round(sum(t["pips"] for t in g) / len(g), 3)
    for sc in ("base", "stress"):
        for cname, cv in (("C07", C07), ("C14", C14)):
            t = V.simulate_v2(rr, sc, commission=cv); s23 = stats([x for x in t if x["year"] == "2023"]); s24 = stats([x for x in t if x["year"] == "2024"])
            _, mdd, _ = V.daily_equity_v2(t, scen=sc, commission=cv)
            res[f"{sc}_{cname}"] = dict(net_2023=s23["net"], net_2024=s24["net"], total=round(s23["net"] + s24["net"], 2), pf=stats(t)["pf"], max_dd=round(mdd, 2))
    return res
S034_orig = read_sig("S034")
S034_eu = schedule_rows("EURUSD", "SELL", lambda d: london_to_broker(d, 7, EU), lambda d: ny_to_broker(d, 8, EU), "S034")
S040_orig = read_sig("S040")
S040_eu = schedule_rows("GBPUSD", "BUY", lambda d: london_to_broker(d, 16, EU), lambda d: ny_to_broker(d, 16, EU), "S040")
diff34 = sum(1 for a, b_ in zip(S034_orig, S034_eu) if a != b_); diff40 = sum(1 for a, b_ in zip(S040_orig, S040_eu) if a != b_)
R = {"S034_recorded": evaluate(S034_orig), "S034_EU_clock": evaluate(S034_eu), "S040_recorded": evaluate(S040_orig), "S040_EU_clock": evaluate(S040_eu)}
for k, rr in (("S034_EU_clock", S034_eu), ("S040_EU_clock", S040_eu)):
    p = os.path.join(D, f"{k}_signals.csv")
    with open(p, "w", newline="") as fh:
        fh.write("strategy_id,symbol,signal_bar_open,side,stop_pips,target_pips,max_hold_bars\n")
        for r in rr: fh.write(",".join(str(x) for x in r) + "\n")

# event-study re-check under the corrected clock (gross pips; break-even at C07 and C14)
def event_mean(sym, start_fn, end_fn, sign):
    b = load(sym); xs = []; yrs = []
    for d in DAYS:
        dd = parse(d); i0 = b.idx.get(d + " %02d:00:00" % start_fn(dd)); i1 = b.idx.get(d + " %02d:00:00" % end_fn(dd))
        if i0 is None or i1 is None: continue
        xs.append(sign * (b.o[i1] - b.o[i0]) / PIP); yrs.append(d[:4])
    rng = random.Random(20261119); n = len(xs); L = 10; dr = []
    for _ in range(5000):
        s = []
        while len(s) < n: k = rng.randrange(n - L + 1); s.extend(xs[k:k + L])
        dr.append(sum(s[:n]) / n)
    dr.sort()
    m = lambda v: round(sum(v) / len(v), 3)
    return dict(n=n, mean=m(xs), y2023=m([x for x, y in zip(xs, yrs) if y == "2023"]), y2024=m([x for x, y in zip(xs, yrs) if y == "2024"]), ci95=[round(dr[125], 3), round(dr[4874], 3)])
EV = {"S034_legA_EURUSD": event_mean("EURUSD", lambda d: london_to_broker(d, 7, EU), lambda d: ny_to_broker(d, 8, EU), -1),
      "S040_GBPUSD": event_mean("GBPUSD", lambda d: london_to_broker(d, 16, EU), lambda d: ny_to_broker(d, 16, EU), +1),
      "S040_EURUSD": event_mean("EURUSD", lambda d: london_to_broker(d, 16, EU), lambda d: ny_to_broker(d, 16, EU), +1)}
BE = {"EURUSD": {"C07": BASE_SPREAD["EURUSD"] + 0.7, "C14": BASE_SPREAD["EURUSD"] + 1.4}, "GBPUSD": {"C07": BASE_SPREAD["GBPUSD"] + 0.7, "C14": BASE_SPREAD["GBPUSD"] + 1.4}}
json.dump(dict(clock=clock, mm_votes=mm_votes, nm_votes=nm_votes, schedules=R, event_studies=EV, break_even=BE, changed_signals=dict(S034=diff34, S040=diff40, S034_n=(len(S034_orig), len(S034_eu)), S040_n=(len(S040_orig), len(S040_eu))), c14_positive_both_years_base_and_stress=pos_c14),
          open(os.path.join(D, "errata_results.json"), "w"), indent=1)
print("clock votes mismatch(14:30>15:30):", mm_votes, "/4; normal(15:30>14:30):", nm_votes, "/4")
print(json.dumps(clock["EURUSD"]))
print("changed signals", diff34, diff40, len(S034_orig), len(S034_eu), len(S040_orig), len(S040_eu))
for k, v in R.items(): print(k, v["n"], v["gross_pips"], {kk: vv["total"] for kk, vv in v.items() if isinstance(vv, dict)})
print("EV", EV); print("C14 positive both years base+stress:", pos_c14)
