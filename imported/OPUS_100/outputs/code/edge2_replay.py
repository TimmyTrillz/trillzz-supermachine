"""Edge #2 LOCKED DESCRIPTIVE REPLAY (owner override), exactly as sealed in outputs/edge2/EDGE2_REPLAY_PREREGISTRATION.md.
Runs once. Stdlib only. Writes outputs/edge2/edge2_replay_results.json."""
import os, sys, csv, json, math, random, hashlib, re, zipfile
import xml.etree.ElementTree as ET
from datetime import date
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); O = os.path.join(ROOT, "outputs", "edge2")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
PRE = os.path.join(O, "EDGE2_REPLAY_PREREGISTRATION.md")
assert sha(PRE) in open(os.path.join(O, "EDGE2_REPLAY_SEAL_SHA256.txt")).read(), "seal mismatch"
D = os.path.join(ROOT, "DATA_EXT", "edge2_20261127")
for line in open(os.path.join(D, "SHA256.txt")):
    h, f = line.split(); assert sha(os.path.join(D, f.lstrip("*"))) == h, f
mi = lambda y, m: y * 12 + m - 1; mstr = lambda k: f"{k // 12:04d}-{k % 12 + 1:02d}"
K_END = mi(2024, 12); SEED = 20261119; NTWIN = 20000; M_RC = 127
RISK = 0.008 * 25000 / 3.0

# ---------- data ----------
z = zipfile.ZipFile(os.path.join(D, "E1_WB_CMO_Historical_Data_Monthly.xlsx")); ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
ss = ["".join(t.text or "" for t in si.iter("{%s}t" % ns["m"])) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns)]
wb = ET.fromstring(z.read("xl/workbook.xml")); rels = {r.get("Id"): r.get("Target") for r in ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))}
sh = [s for s in wb.find("m:sheets", ns) if s.get("name") == "Monthly Prices"][0]
root = ET.fromstring(z.read("xl/" + rels[sh.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id")].replace("xl/", "").lstrip("/")))
grid = {}
for c in root.iter("{%s}c" % ns["m"]):
    ref = c.get("r"); col = re.match(r"[A-Z]+", ref).group(); row = int(ref[len(col):]); v = c.find("m:v", ns)
    if v is not None: grid[(row, col)] = ss[int(v.text)] if c.get("t") == "s" else v.text
gcol = [c for (r, c), v in grid.items() if v == "Gold"][0]
GOLD = {}
for (r, c), v in grid.items():
    if c == "A" and re.fullmatch(r"\d{4}M\d{2}", str(v)):
        k = mi(int(v[:4]), int(v[5:])); g = grid.get((r, gcol))
        if k <= K_END and g not in (None, "", ".."): GOLD[k] = float(g)
assert max(GOLD) <= K_END
def daily(fn):
    out = {}
    for r in list(csv.reader(open(os.path.join(D, fn))))[1:]:
        if r[1].strip() not in ("", "."):
            d = r[0]; assert d <= "2024-12-31"; out.setdefault(mi(int(d[:4]), int(d[5:7])), []).append((d, float(r[1])))
    return out
DAY = {"NASDAQ": daily("E3_NASDAQCOM.csv"), "NIKKEI": daily("E2_NIKKEI225.csv")}
PX = {"GOLD": GOLD, "NASDAQ": {k: v[-1][1] for k, v in DAY["NASDAQ"].items()}, "NIKKEI": {k: v[-1][1] for k, v in DAY["NIKKEI"].items()}}
def rates(fn):
    return {mi(int(r[0][:4]), int(r[0][5:7])): float(r[1]) for r in list(csv.reader(open(os.path.join(ROOT, "DATA_EXT", "fred_20261126", fn))))[1:] if r[1].strip() not in ("", ".")}
US, JP = rates("IR3TIB01USM156N.csv"), rates("IR3TIB01JPM156N.csv")
def rate(inst, k):
    if inst == "NIKKEI" and k in JP: return JP[k]
    return US.get(k, US.get(k - 1, 0.0))
COST = {"GOLD": 0.0002 + 2 * 0.000018, "NASDAQ": 0.0002, "NIKKEI": 0.0002}
INST = ["GOLD", "NASDAQ", "NIKKEI"]

def sigma(inst, k):
    rs = [math.log(PX[inst][j] / PX[inst][j - 1]) for j in range(k - 35, k + 1) if j in PX[inst] and j - 1 in PX[inst]]
    if len(rs) < 24: return None
    m = sum(rs) / len(rs); return math.sqrt(sum((x - m) ** 2 for x in rs) / (len(rs) - 1))

K0, K1 = mi(1972, 12), mi(2024, 11)
def run(cost_mult=1.0, markup=2.5):
    segs = []; monthly = {}; pos = {}
    for k in range(K0, K1 + 1):
        for inst in INST:
            P = PX[inst]
            if k not in P or k - 12 not in P or k + 1 not in P: pos.pop(inst, None); continue
            r12 = math.log(P[k] / P[k - 12]); d = 1 if r12 > 0 else (-1 if r12 < 0 else 0)
            p = pos.get(inst)
            if p and p["dir"] != d: pos.pop(inst); p = None
            if d == 0: continue
            if p is None:
                s = sigma(inst, k)
                if not s: continue
                p = pos[inst] = dict(dir=d, entry=P[k], stop=2 * s, N=RISK / (2 * s), new=True)
            # walk month k -> k+1
            start, end, frac, stopped = P[k], P[k + 1], 1.0, False
            if inst == "GOLD":
                if p["dir"] * (P[k + 1] / p["entry"] - 1) <= -p["stop"]: stopped = True
            else:
                days = DAY[inst][k + 1]
                for i, (dd, v) in enumerate(days):
                    if p["dir"] * (v / p["entry"] - 1) <= -p["stop"]: end = v; frac = (i + 1) / len(days); stopped = True; break
            g = p["N"] * (end / start - 1)
            rt = rate(inst, k)
            fin_long = -p["N"] * (rt + markup) / 1200 * frac; fin_short = p["N"] * (rt - markup) / 1200 * frac
            c = p["N"] * COST[inst] * cost_mult if p["new"] else 0.0; p["new"] = False
            net = p["dir"] * g + (fin_long if p["dir"] > 0 else fin_short) - c
            segs.append((k, inst, g, fin_long, fin_short, c, p["dir"])); monthly[k] = monthly.get(k, 0.0) + net
            if stopped: pos.pop(inst)
        monthly.setdefault(k, 0.0)
    return monthly, segs

def per(mon, a, b):
    ks = [k for k in sorted(mon) if mi(a, 1) <= k <= mi(b, 12)]; xs = [mon[k] for k in ks]
    m = sum(xs) / len(xs); sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    return dict(months=len(xs), net=round(sum(xs), 2), per_year=round(12 * m, 2), sharpe_annual=round(m / sd * math.sqrt(12), 3) if sd else None, worst_month=round(min(xs), 2),
                worst_12m=round(min(sum(xs[i:i + 12]) for i in range(len(xs) - 11)), 2), pos_years=sum(1 for y in range(a, b + 1) if sum(mon.get(mi(y, q), 0) for q in range(1, 13)) > 0))
def twin(segs, actual):
    a = [g + fl - c for (_, _, g, fl, fs, c, _) in segs]; s = [-g + fs - c for (_, _, g, fl, fs, c, _) in segs]
    mu = sum((x + y) / 2 for x, y in zip(a, s)); sd = math.sqrt(sum(((x - y) / 2) ** 2 for x, y in zip(a, s)))
    rng = random.Random(SEED); ge = 0
    for _ in range(NTWIN):
        t = 0.0
        for x, y in zip(a, s): t += x if rng.random() < 0.5 else y
        ge += t >= actual - 1e-9
    pe = (ge + 1) / (NTWIN + 1); z_ = (actual - mu) / sd; pn = 0.5 * math.erfc(z_ / math.sqrt(2)); pu = max(pe, pn)
    return dict(twin_mean=round(mu, 2), z=round(z_, 3), p_empirical=pe, p_normal=pn, p_RC=min(1.0, M_RC * pu))

mon, segs = run()
RES = {"seal": sha(PRE), "risk_per_position_usd": round(RISK, 2), "periods": {"1972_2009": per(mon, 1972, 2009), "2010_2024": per(mon, 2010, 2024)}}
RES["twin_full"] = twin(segs, sum(mon.values()))
RES["by_instrument"] = {i: {p: round(sum((d * g + (fl if d > 0 else fs) - c) for (k, ii, g, fl, fs, c, d) in segs if ii == i and mi(a, 1) <= k <= mi(b, 12)), 2) for p, (a, b) in {"1972_2009": (1972, 2009), "2010_2024": (2010, 2024)}.items()} for i in INST}
smon, _ = run(cost_mult=2.0, markup=5.0); RES["stress"] = {"1972_2009": per(smon, 1972, 2009), "2010_2024": per(smon, 2010, 2024)}
RES["reported"] = dict(positive_both_periods=RES["periods"]["1972_2009"]["net"] > 0 and RES["periods"]["2010_2024"]["net"] > 0, beats_twin=RES["twin_full"]["p_RC"] < 0.01)

# ---------- correlation with sealed CVM (unconstrained) ----------
src = open(os.path.join(HERE, "cvm_long_run.py"), encoding="utf-8").read().split("RES = {")[0]
g1 = {"__file__": os.path.join(HERE, "cvm_long_run.py"), "__name__": "c"}; exec(compile(src, "c", "exec"), g1)
cmon, _, _ = g1["run"]()
common = [k for k in mon if k in cmon and K0 <= k <= K1]
xa = [mon[k] for k in common]; xb = [cmon[k] for k in common]
ma, mb = sum(xa) / len(xa), sum(xb) / len(xb)
RES["corr_with_cvm"] = round(sum((x - ma) * (y - mb) for x, y in zip(xa, xb)) / math.sqrt(sum((x - ma) ** 2 for x in xa) * sum((y - mb) ** 2 for y in xb)), 3)

# ---------- combined at $25k: CVM v5 account replay x5 + edge 2 ----------
src2 = open(os.path.join(HERE, "cvm_account_sizes.py"), encoding="utf-8").read().split("R = {p: continuous")[0]
src2 = src2.replace("    yrs = (k1 - k0 + 1) / 12.0; end = eq_m[-1][1]", "    return eq_m\n    yrs = (k1 - k0 + 1) / 12.0; end = eq_m[-1][1]")
g2 = {"__file__": os.path.join(HERE, "cvm_account_sizes.py"), "__name__": "a"}; exec(compile(src2, "a", "exec"), g2)
eq = g2["continuous"](mi(1976, 1), mi(2024, 12)); cv = {}
for (k, e), (k2, e2) in zip(eq, eq[1:]): cv[k] = 5 * (e2 - e)
COMB = {k: cv.get(k, 0.0) + mon.get(k, 0.0) for k in range(mi(1976, 1), K1 + 1)}
def scorecard(series, a, b, A=25000.0):
    ks = [k for k in sorted(series) if mi(a, 1) <= k <= mi(b, 12)]; res = []
    for s0 in range(len(ks)):
        phase, base, eqv, out = 1, A, A, None
        for j in range(s0, len(ks)):
            eqv += series[ks[j]]
            if eqv <= A - 0.08 * A or eqv <= A - 0.06 * A: out = ("FAIL_OR_HALT", None); break
            if phase == 1 and eqv >= A + 0.08 * A: phase, eqv = 2, A; continue
            if phase == 2 and eqv >= A + 0.04 * A: out = ("PASS", j - s0 + 1); break
        res.append(out or ("RUNNING", None))
    n = len(res); t = sorted(x[1] for x in res if x[0] == "PASS")
    return dict(starts=n, pass_share=round(sum(x[0] == "PASS" for x in res) / n, 3), fail_share=round(sum(x[0] == "FAIL_OR_HALT" for x in res) / n, 3),
                running_share=round(sum(x[0] == "RUNNING" for x in res) / n, 3), median_months_to_pass=t[len(t) // 2] if t else None)
def dd(series, a, b):
    ks = [k for k in sorted(series) if mi(a, 1) <= k <= mi(b, 12)]; e = 0; pk = 0; m = 0
    for k in ks: e += series[k]; pk = max(pk, e); m = max(m, pk - e)
    return dict(per_year_usd=round(e / (len(ks) / 12), 0), worst_drawdown_usd=round(m, 0), worst_drawdown_pct=round(100 * m / 25000, 2))
RES["at_25k"] = {}
for name, ser in (("cvm_v5_alone", cv), ("edge2_alone", mon), ("combined", COMB)):
    RES["at_25k"][name] = {p: dict(dd(ser, a, b), **scorecard(ser, a, b)) for p, (a, b) in {"1976_2009": (1976, 2009), "2010_2024": (2010, 2024)}.items()}
json.dump(RES, open(os.path.join(O, "edge2_replay_results.json"), "w"), indent=1)
print(json.dumps(RES, indent=1))
