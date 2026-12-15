"""Executes outputs/cvm_long/CVM_LONG_PREREGISTRATION.md (sealed 99d60a5a) exactly once. Stdlib only.
Data: DATA_EXT/fred_20261126 (hash-checked), swap markups from DATA_EXT/mt5_spec_20261126. Writes outputs/cvm_long/cvm_long_results.json."""
import os, sys, csv, json, math, random, hashlib, glob
from datetime import date
sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE)); O = os.path.join(ROOT, "outputs", "cvm_long")
sys.path.insert(0, HERE); import risk_policy as RP
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
PRE = os.path.join(O, "CVM_LONG_PREREGISTRATION.md")
assert sha(PRE) in open(os.path.join(O, "CVM_LONG_SEAL_SHA256.txt")).read(), "preregistration seal mismatch"
FD = os.path.join(ROOT, "DATA_EXT", "fred_20261126")
for line in open(os.path.join(FD, "SHA256.txt")):
    h, f = line.split(); f = f.lstrip("*"); assert sha(os.path.join(FD, f)) == h, f"data hash mismatch {f}"
POL = RP.get_policy("ACCOUNT_C_V4", 5000.0, "USD")
SEED = 20261119; NTWIN = 20000; NBOOT = 5000; M_RC = 102

CUR = ["AUD", "NZD", "GBP", "JPY", "CHF", "CAD", "EUR"]
PAIR = {"AUD": "AUDUSD", "NZD": "NZDUSD", "GBP": "GBPUSD", "JPY": "USDJPY", "CHF": "USDCHF", "CAD": "USDCAD", "EUR": "EURUSD"}
FXID = {"AUD": ("DEXUSAL", False), "NZD": ("DEXUSNZ", False), "GBP": ("DEXUSUK", False), "JPY": ("DEXJPUS", True), "CHF": ("DEXSZUS", True), "CAD": ("DEXCAUS", True), "EUR": ("DEXUSEU", False)}
RID = {"USD": "IR3TIB01USM156N", "AUD": "IR3TIB01AUM156N", "NZD": "IR3TIB01NZM156N", "GBP": "IR3TIB01GBM156N", "JPY": "IR3TIB01JPM156N", "CHF": "IR3TIB01CHM156N", "CAD": "IR3TIB01CAM156N", "EUR": "IR3TIB01EZM156N"}
CID = {"USD": ("CPIAUCNS", "M"), "AUD": ("AUSCPIALLQINMEI", "Q"), "NZD": ("NZLCPIALLQINMEI", "Q"), "GBP": ("GBRCPIALLMINMEI", "M"), "JPY": ("JPNCPIALLMINMEI", "M"),
       "CHF": ("CHECPIALLMINMEI", "M"), "CAD": ("CANCPIALLMINMEI", "M"), "EUR": ("CP0000EZ19M086NEST", "M")}
SPREAD = {"EURUSD": 1.0, "AUDUSD": 1.2, "GBPUSD": 1.4, "NZDUSD": 1.6, "USDJPY": 1.0, "USDCHF": 1.5, "USDCAD": 1.5}
pipsz = lambda pair: 0.01 if pair.endswith("JPY") else 0.0001
mi = lambda y, m: y * 12 + m - 1                     # month index
mstr = lambda k: f"{k // 12:04d}-{k % 12 + 1:02d}"

def read(id_):
    out = []
    for r in list(csv.reader(open(os.path.join(FD, id_ + ".csv"), encoding="utf-8")))[1:]:
        if r[1].strip() not in ("", "."): out.append((r[0], float(r[1])))
    assert all(d <= "2024-12-31" for d, _ in out)
    return out

# ---- daily pair prices (pair quote convention), month-end close per pair ----
DAILY = {}; MEND = {}
for c in CUR:
    fid, foreign_per_usd = FXID[c]; s = read(fid)          # DEXJPUS etc are foreign per USD = USDXXX pair price; DEXUSxx = USD per foreign = XXXUSD
    DAILY[c] = s
    me = {}
    for i, (d, v) in enumerate(s): me[mi(int(d[:4]), int(d[5:7]))] = i  # last valid index in month
    MEND[c] = me
def S_usd_per_foreign(c, k):          # month-end, USD per 1 foreign unit
    i = MEND[c].get(k)
    if i is None: return None
    v = DAILY[c][i][1]
    return 1.0 / v if FXID[c][1] else v
RATE = {c: {mi(int(d[:4]), int(d[5:7])): v for d, v in read(i)} for c, i in RID.items()}
CPI = {}
for c, (i, fq) in CID.items():
    CPI[c] = (fq, {mi(int(d[:4]), int(d[5:7])): v for d, v in read(i)})
def cpi_at(c, k):
    fq, ser = CPI[c]
    if fq == "M": return ser.get(k - 2)
    best = None                                            # quarterly: latest quarter whose END month <= k-4
    for s0, v in ser.items():
        if s0 + 2 <= k - 4 and (best is None or s0 > best[0]): best = (s0, v)
    return best[1] if best else None
_cpi_cache = {}
def cpi(c, k):
    if (c, k) not in _cpi_cache: _cpi_cache[(c, k)] = cpi_at(c, k)
    return _cpi_cache[(c, k)]

# ---- swap markup per night (pips), today's demo export ----
SPEC = {}
for r in csv.DictReader(open(glob.glob(os.path.join(ROOT, "DATA_EXT", "mt5_spec_20261126", "TRILLZZ_OPUS100_spec_all_*.csv"))[0], encoding="latin-1")):
    if r["field"] in ("swap_long", "swap_short"): SPEC.setdefault(r["symbol"], {})[r["field"]] = float(r["value"])
MARKUP = {p: -(SPEC[p]["swap_long"] + SPEC[p]["swap_short"]) / 2 / 10 for p in SPREAD}

# ---- signals ----
K0, K1 = mi(1976, 1), mi(2024, 11)                        # signal months
def signals(k):
    raw = {"carry": {}, "mom": {}, "value": {}}
    for c in CUR:
        if S_usd_per_foreign(c, k) is None: continue
        if RATE[c].get(k) is not None and RATE["USD"].get(k) is not None: raw["carry"][c] = RATE[c][k] - RATE["USD"][k]
        s12 = S_usd_per_foreign(c, k - 12)
        if s12: raw["mom"][c] = math.log(S_usd_per_foreign(c, k) / s12)
        s60 = S_usd_per_foreign(c, k - 60); a, b, a0, b0 = cpi(c, k), cpi("USD", k), cpi(c, k - 60), cpi("USD", k - 60)
        if s60 and a and b and a0 and b0:
            q, q0 = S_usd_per_foreign(c, k) * a / b, s60 * a0 / b0
            raw["value"][c] = -math.log(q / q0)
    return raw
def scaled_ranks(d):
    n = len(d)
    if n < 2: return {}
    items = sorted(d.items(), key=lambda x: x[1]); out = {}; i = 0
    while i < n:
        j = i
        while j + 1 < n and items[j + 1][1] == items[i][1]: j += 1
        avg = (i + j) / 2 + 1
        for t in range(i, j + 1): out[items[t][0]] = (avg - (n + 1) / 2) / ((n - 1) / 2)
        i = j + 1
    return out
def combined(k, only=None):
    raw = signals(k); R = {s: scaled_ranks(v) for s, v in raw.items()}
    out = {}
    for c in CUR:
        if S_usd_per_foreign(c, k) is None: continue
        av = [R[s][c] for s in R if c in R[s] and (only is None or s == only)]
        need = 1 if only else 2
        if len(av) >= need: out[c] = sum(av) / len(av)
    return out
def select(k, only=None, npos=3):
    sc = combined(k, only)
    cand = [(c, v) for c, v in sc.items() if v != 0]
    cand.sort(key=lambda x: (-abs(x[1]), CUR.index(x[0])))
    return [(c, 1 if v > 0 else -1) for c, v in cand[:npos]]   # direction: +1 long foreign currency

# ---- backtest (unconstrained, 0.01 lot per position) ----
def run(cost=dict(smult=1.0, slip=0.3, markup_mult=1.0), only=None, keep_segments=False, delay=0):
    comm = 0.14; segs = []; monthly = {}; trades = []
    open_pos = {}                                      # c -> dict(dir, entry_px, stop_px, entry_day)
    for k in range(K0, K1 + 1):
        sel = dict(select(k, only))
        # close positions not selected / flipped (cost already paid at open)
        for c in list(open_pos):
            if c not in sel or sel[c] != open_pos[c]["dir"]: trades.append(open_pos.pop(c))
        for c, d in sel.items():
            if c in open_pos: continue
            pair = PAIR[c]; ie = min(MEND[c][k] + delay, len(DAILY[c]) - 1); P0 = DAILY[c][ie][1]; pip = pipsz(pair)
            pv = 0.10 if pair.endswith("USD") else 1000 * pip / P0
            cost_pips = SPREAD[pair] * cost["smult"] + 2 * cost["slip"] + comm / pv
            stop_pips = POL["per_trade_max"] / pv - cost_pips
            pdir = d if pair.endswith("USD") else -d                       # pair direction
            open_pos[c] = dict(c=c, dir=d, pdir=pdir, entry_px=P0, stop_px=P0 - pdir * stop_pips * pip, entry_k=k, open_cost=cost_pips * pv, paid=False, entry_i=ie)
        # walk the month for every open position
        for c in list(open_pos):
            p = open_pos[c]; pair = PAIR[c]; i0 = max(MEND[c][k], p.get("entry_i", 0)) if not p["paid"] else MEND[c][k]; i1 = MEND[c].get(k + 1)
            if i1 is None: i1 = len(DAILY[c]) - 1
            P_start = DAILY[c][i0][1]; exit_i = i1; stopped = False
            for i in range(i0 + 1, i1 + 1):
                Pd = DAILY[c][i][1]
                if (p["pdir"] > 0 and Pd <= p["stop_px"]) or (p["pdir"] < 0 and Pd >= p["stop_px"]): exit_i = i; stopped = True; break
            P_end = DAILY[c][exit_i][1]
            d0 = date.fromisoformat(DAILY[c][i0][0]); d1 = date.fromisoformat(DAILY[c][exit_i][0]); nights = (d1 - d0).days
            if pair.endswith("USD"): gross_long = 1000 * (P_end - P_start); notional = 1000 * P_start; pv_end = 0.10
            else: gross_long = 1000 * (P_start - P_end) / P_end; notional = 1000.0; pv_end = 1000 * pipsz(pair) / P_end
            # RA1 (2026-11-26, disclosed): if either rate is missing (JPY before 2002-04, CHF before 1999-07, one US month),
            # the carry accrual is unknown and is set to 0. The as-run v1 wrongly treated a missing rate as 0%.
            ri, ru = RATE[c].get(k), RATE["USD"].get(k)
            gap = (ri - ru) / 100.0 if (ri is not None and ru is not None) else 0.0
            carry_long = notional * gap * nights / 365.0
            fixed = cost["markup_mult"] * MARKUP[pair] * nights * pv_end + (0.0 if p["paid"] else p["open_cost"])
            p["paid"] = True
            net = p["dir"] * (gross_long + carry_long) - fixed
            segs.append((k, gross_long + carry_long, fixed, p["dir"], c))
            monthly[k] = monthly.get(k, 0.0) + net
            if stopped: p["stopped_k"] = k; trades.append(open_pos.pop(c))
        monthly.setdefault(k, 0.0)
    return monthly, segs, trades

def per(monthly, a, b):
    ks = [k for k in sorted(monthly) if mi(a, 1) <= k <= mi(b, 12)]; xs = [monthly[k] for k in ks]
    m = sum(xs) / len(xs); sd = math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))
    w12 = min(sum(xs[i:i + 12]) for i in range(len(xs) - 11))
    return dict(months=len(xs), net=round(sum(xs), 2), per_year=round(12 * m, 2), sharpe_annual=round(m / sd * math.sqrt(12), 3) if sd > 0 else None,
                worst_month=round(min(xs), 2), worst_12m=round(w12, 2), pos_years=sum(1 for y in range(a, b + 1) if sum(monthly.get(mi(y, mm), 0) for mm in range(1, 13)) > 0), years=b - a + 1)
def boot(monthly, a, b):
    xs = [monthly[k] for k in sorted(monthly) if mi(a, 1) <= k <= mi(b, 12)]; n = len(xs); rng = random.Random(SEED); tot = []
    for _ in range(NBOOT):
        t = 0.0; m = 0
        while m < n:
            s = rng.randrange(n - 12 + 1); take = min(12, n - m); t += sum(xs[s:s + take]); m += take
        tot.append(t)
    tot.sort(); return dict(ci95=[round(tot[int(0.025 * NBOOT)], 2), round(tot[int(0.975 * NBOOT) - 1], 2)], p_le0=round(sum(1 for v in tot if v <= 0) / NBOOT, 4))
def twin(segs, actual):
    a = [g - f for (_, g, f, _, _) in segs]; s = [-g - f for (_, g, f, _, _) in segs]
    mu = sum((x + y) / 2 for x, y in zip(a, s)); sd = math.sqrt(sum(((x - y) / 2) ** 2 for x, y in zip(a, s)))
    rng = random.Random(SEED); ge = 0
    for _ in range(NTWIN):
        t = 0.0
        for x, y in zip(a, s): t += x if rng.random() < 0.5 else y
        if t >= actual - 1e-9: ge += 1
    pe = (ge + 1) / (NTWIN + 1); z = (actual - mu) / sd; pn = 0.5 * math.erfc(z / math.sqrt(2)); pu = max(pe, pn)
    return dict(twin_mean=round(mu, 2), twin_sd=round(sd, 2), z=round(z, 3), p_empirical=pe, p_normal=pn, p_used=pu, p_RC=min(1.0, M_RC * pu))

RES = {"preregistration_seal": sha(PRE), "policy_seal": RP.verify_seal_v4(), "markup_pips_per_night": {k: round(v, 3) for k, v in MARKUP.items()}}
mon, segs, trades = run()
RES["decisive"] = {"1976_2009": per(mon, 1976, 2009), "2010_2024": per(mon, 2010, 2024), "1976_2024": per(mon, 1976, 2024)}
RES["bootstrap"] = {"1976_2009": boot(mon, 1976, 2009), "2010_2024": boot(mon, 2010, 2024)}
full_net = sum(mon.values())
RES["twin"] = twin(segs, full_net)
RES["trades"] = dict(n=len(trades) + 0, segments=len(segs), stopped=sum(1 for t in trades if "stopped_k" in t))
RES["by_currency"] = {c: round(sum((d * g - f) for (_, g, f, d, cc) in segs if cc == c), 2) for c in CUR}
RES["crashes"] = {"2008-08_2009-02": round(sum(mon.get(k, 0) for k in range(mi(2008, 8), mi(2009, 2) + 1)), 2),
                  "2020-02_2020-04": round(sum(mon.get(k, 0) for k in range(mi(2020, 2), mi(2020, 4) + 1)), 2),
                  "1992-09_1992-10": round(sum(mon.get(k, 0) for k in range(mi(1992, 9), mi(1992, 10) + 1)), 2)}
smon, _, _ = run(dict(smult=1.5, slip=1.0, markup_mult=2.0))
RES["stress"] = {"1976_2009": per(smon, 1976, 2009), "2010_2024": per(smon, 2010, 2024)}
gmon, _, _ = run(dict(smult=0.0, slip=0.0, markup_mult=0.0))
RES["no_costs_diagnostic"] = {"1976_2009": per(gmon, 1976, 2009)["net"], "2010_2024": per(gmon, 2010, 2024)["net"]}
RES["single_signal_diagnostic"] = {}
for sgl in ("carry", "mom", "value"):
    m1, _, _ = run(only=sgl)
    RES["single_signal_diagnostic"][sgl] = {"1976_2009": per(m1, 1976, 2009)["net"], "2010_2024": per(m1, 2010, 2024)["net"]}
dmon, _, _ = run(delay=1)            # DIAGNOSTIC ONLY (not in the decision): enter one trading day after the signal close
RES["diagnostic_entry_delay_1day"] = {"1976_2009": per(dmon, 1976, 2009), "2010_2024": per(dmon, 2010, 2024)}
RES["amendments"] = ["RA1 2026-11-26: carry accrual set to 0 when a rate is missing (as-run v1 treated a missing rate as 0%); as-run v1 kept in cvm_long_results_ASRUN_v1_bug_missing_rate_as_zero.json",
                     "Diagnostic added after the first run: 1-day entry delay; reported only, never a decision input"]
c1 = RES["decisive"]["1976_2009"]["net"] > 0; c2 = RES["decisive"]["2010_2024"]["net"] > 0; c3 = RES["twin"]["p_RC"] < 0.01
RES["decision"] = dict(replication_positive=c1, post_publication_positive=c2, twin_ok=c3, verdict="PASS" if (c1 and c2 and c3) else "REJECT")
json.dump(RES, open(os.path.join(O, "cvm_long_results.json"), "w"), indent=1)
print(json.dumps({k: RES[k] for k in ("decisive", "twin", "decision", "trades", "by_currency", "crashes", "no_costs_diagnostic", "single_signal_diagnostic", "markup_pips_per_night")}, indent=1))
print("stress", json.dumps(RES["stress"]))
print("boot", json.dumps(RES["bootstrap"]))
