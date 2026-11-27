"""Executes REGISTER_15Y.md exactly (tests T15A, T15B1, T15B2 + common section C). Verifies the register hash first.
Outputs go to outputs/results_15y/; ledger rows are appended to TRIAL_LEDGER.csv (once). Run from the workspace root with python -I."""
import os, sys, csv, json, math, random, hashlib
from array import array
from datetime import date, datetime, timedelta
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, engine_v2 as V
from engine import stats
ROOT = E.ROOT; OUT = os.path.join(ROOT, "outputs"); R = os.path.join(OUT, "results_15y"); os.makedirs(R, exist_ok=True)
DD = os.path.join(ROOT, "DATA_EXT", "mt5_demo_2010_2024")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
REG = os.path.join(OUT, "REGISTER_15Y.md")
assert sha(REG) == open(REG + ".sha256").read().split()[0], "register hash mismatch"
REG_HASH = sha(REG)
SEED = 20261119; NTWIN = 20000; NBOOT = 5000; BLOCK = 10
C07, C14 = 0.07, 0.14
M_TOTAL = int(open(REG, encoding="utf-8").read().split("+ 3 new = **")[1].split("**")[0])
SYMS8 = ["EURUSD", "GBPUSD", "AUDUSD", "NZDUSD", "USDJPY", "USDCHF", "USDCAD", "EURGBP"]
SPREAD = {"EURUSD": 0.7, "GBPUSD": 1.0, "AUDUSD": 1.0, "NZDUSD": 1.4, "USDJPY": 0.8, "USDCHF": 1.2, "USDCAD": 1.4, "EURGBP": 1.0}
SCEN = {"base": (1.0, 0.0), "stress": (1.5, 0.3)}
SWAPS = {"SW0": 0.0, "SW1": 0.5, "SW2": 1.0}
pipsz = lambda s: 0.01 if s.endswith("JPY") else 0.0001


def read_sym(sym, y0, y1):
    t = []; o, h, l, c, sp = array("d"), array("d"), array("d"), array("d"), array("d"); v = []
    for y in range(y0, y1 + 1):
        with open(os.path.join(DD, f"{sym}_M15_{y}.csv")) as fh:
            next(fh)
            for line in fh:
                a = line.rstrip("\n").split(",")
                t.append(a[0]); o.append(float(a[1])); h.append(float(a[2])); l.append(float(a[3])); c.append(float(a[4]))
                v.append(int(a[5])); sp.append(float(a[6]) / 10.0)
    return t, o, h, l, c, v, sp


# ======================= TEST A =======================
def gbp_daily_close():
    t, o, h, l, c, v, sp = read_sym("GBPUSD", 2010, 2024); out = {}
    for i in range(len(t)): out[t[i][:10]] = c[i]
    return out


def run_A_symbol(sym, gbp):
    t, o, h, l, c, v, rsp = read_sym(sym, 2010, 2024); n = len(t); P = pipsz(sym)
    hour = [int(s[11:13]) for s in t]; dte = [s[:10] for s in t]
    days = []; s0 = 0
    for i in range(1, n + 1):
        if i == n or dte[i] != dte[s0]: days.append((dte[s0], s0, i - 1)); s0 = i
    Vd = [d for d in days if d[2] - d[1] + 1 >= 32]
    lastbar = {d[2]: k for k, d in enumerate(Vd)}
    H = [max(h[a:b + 1]) for _, a, b in Vd]; L = [min(l[a:b + 1]) for _, a, b in Vd]; C = [c[b] for _, a, b in Vd]
    TR = [H[0] - L[0]] + [max(H[k] - L[k], abs(H[k] - C[k - 1]), abs(L[k] - C[k - 1])) for k in range(1, len(Vd))]
    def entry_bar(k):
        if k >= len(Vd): return None
        for i in range(Vd[k][1], Vd[k][2] + 1):
            if hour[i] >= 1: return i
        return None
    def pipval(i):
        if sym.endswith("USD") and not sym.startswith("USD"):
            return 0.10 if sym != "EURGBP" else 0.10 * gbp.get(dte[i], 1.3)
        if sym == "EURGBP": return 0.10 * gbp.get(dte[i], 1.3)
        return (1000 * P) / c[i]
    def notional(i, px):
        if sym.startswith("USD"): return 1000.0
        if sym == "EURGBP": return 1000.0 * px * gbp.get(dte[i], 1.3)
        return 1000.0 * px
    res = {}
    for scen in ("base", "stress"):
        for mode in ("fixed", "recorded"):
            mult, slp = SCEN[scen]; slip = slp * P
            def spr(i):
                s = SPREAD[sym] * (2.0 if hour[i] in (23, 0) else 1.0)
                if mode == "recorded": s = max(s, rsp[i])
                return s * mult * P
            trades = []; k = 20
            while k < len(Vd) - 1:
                hh = max(H[k - 20:k]); ll = min(L[k - 20:k])
                side = "BUY" if C[k] > hh else ("SELL" if C[k] < ll else None)
                if side is None: k += 1; continue
                e = entry_bar(k + 1)
                if e is None: k += 1; continue
                atr = sum(TR[k - 19:k + 1]) / 20.0; D = 2.0 * atr
                eb = o[e]
                if side == "BUY": entry = eb + spr(e) + slip; stop_px = entry - D
                else: entry = eb - slip; stop_px = entry + D
                pend = None; ek = k + 1; x = None; reason = None; exit_bid = None
                j = e
                while j < n:
                    if pend is not None and j == pend:
                        x = j; exit_bid = o[j]; reason = preason; break
                    s_ = spr(j)
                    if side == "BUY":
                        if o[j] <= stop_px and j > e: x, exit_bid, reason = j, o[j], "stop_gap"; break
                        if l[j] <= stop_px: x, exit_bid, reason = j, stop_px, "stop"; break
                    else:
                        if o[j] + s_ >= stop_px and j > e: x, exit_bid, reason = j, o[j], "stop_gap"; break
                        if h[j] + s_ >= stop_px: x, exit_bid, reason = j, stop_px - s_, "stop"; break
                    if pend is None and j in lastbar:
                        kk = lastbar[j]
                        if kk >= ek:
                            trig = None
                            if kk - ek + 1 >= 60: trig = "time"
                            elif kk >= 10 and side == "BUY" and C[kk] < min(L[kk - 10:kk]): trig = "channel"
                            elif kk >= 10 and side == "SELL" and C[kk] > max(H[kk - 10:kk]): trig = "channel"
                            if trig:
                                nb = entry_bar(kk + 1)
                                if nb is None: x, exit_bid, reason = j, c[j], "data_end"; break
                                pend, preason = nb, trig
                    if j == n - 1: x, exit_bid, reason = j, c[j], "data_end"; break
                    j += 1
                nights = 0; trip = 0
                for q in range(e + 1, x + 1):
                    if dte[q] != dte[q - 1]:
                        nights += 1
                        if datetime.strptime(dte[q], "%Y.%m.%d").weekday() == 3: trip += 2
                sx = spr(x)
                pl_long = ((exit_bid - slip) - (eb + spr(e) + slip)) / P
                pl_short = ((eb - slip) - (exit_bid + sx + slip)) / P
                pv = pipval(x)
                trades.append(dict(sym=sym, side=side, sig_day=Vd[k][0], entry_t=t[e], exit_t=t[x], exit_year=t[x][:4], reason=reason,
                                   pips=pl_long if side == "BUY" else pl_short, pips_long=pl_long, pips_short=pl_short, pipval=pv,
                                   swap_units=nights + trip, nights=nights, stop_pips=D / P, risk_usd=D / P * pipval(e),
                                   notional=notional(e, eb), held_days=x and None))
                kx = None
                for q in range(x, n):
                    if q in lastbar: kx = lastbar[q]; break
                k = (kx + 1) if kx is not None else len(Vd)
            res[(scen, mode)] = trades
    return res


def net_of(tr, comm, sw, pips_key="pips"):
    return (tr[pips_key] - SWAPS[sw] * tr["swap_units"]) * tr["pipval"] - comm


# ======================= TEST B =======================
def nth_sunday(y, m, k):
    d = date(y, m, 1)
    while d.weekday() != 6: d += timedelta(days=1)
    return d + timedelta(days=7 * (k - 1))
def last_sunday(y, m):
    d = date(y, m + 1, 1) - timedelta(days=1)
    while d.weekday() != 6: d -= timedelta(days=1)
    return d
def us_dst(d): return nth_sunday(d.year, 3, 2) <= d < nth_sunday(d.year, 11, 1)
def eu_dst(d): return last_sunday(d.year, 3) <= d < last_sunday(d.year, 10)
EU = lambda d: 3 if eu_dst(d) else 2
def ny_to_broker(d, hh): return hh + (4 if us_dst(d) else 5) + EU(d)
def london_to_broker(d, hh): return hh - (1 if eu_dst(d) else 0) + EU(d)
pdate = lambda s: datetime.strptime(s, "%Y.%m.%d").date()


def make_bars(sym, y0, y1):
    t, o, h, l, c, v, sp = read_sym(sym, y0, y1)
    b = E.Bars.__new__(E.Bars); b.sym = sym
    b.t = [s + ":00" for s in t]; b.o, b.h, b.l, b.c, b.v = list(o), list(h), list(l), list(c), v; b.n = len(t)
    b.dt = [datetime.strptime(s, E.FMT) for s in b.t]; b.hour = [d.hour for d in b.dt]; b.minute = [d.minute for d in b.dt]
    b.wd = [d.weekday() for d in b.dt]; b.date = [s[:10] for s in b.t]; b.idx = {s: i for i, s in enumerate(b.t)}
    b.pre_gap = [False] * b.n
    for i in range(b.n - 1):
        if (b.dt[i + 1] - b.dt[i]).total_seconds() > 3600: b.pre_gap[i] = True
    b.pre_gap[-1] = True
    return b


def schedule_rows(b, side, start_fn, end_fn, sid, days):
    em = E.Emitter(sid); out = []
    for d in days:
        dd = pdate(d); h0, h1 = start_fn(dd), end_fn(dd)
        sig_t = (datetime.strptime(d + " %02d:00:00" % h0, E.FMT) - timedelta(minutes=15)).strftime(E.FMT)
        i = b.idx.get(sig_t)
        if i is None or i + 1 >= b.n or b.t[i + 1][11:16] != "%02d:00" % h0: continue
        if em.emit(b, i, side, 50, 100, (h1 - h0) * 4): out.append(em.rows[-1])
    return out


def b_trades_with_twins(rows, scen, comm):
    tr = V.simulate_v2(rows, scen, commission=comm); slip = E.SCEN[scen][1] * E.PIP
    for x in tr:
        b = E.load(x["sym"]); e, j = x["entry_i"], x["exit_i"]
        spe = E.spread_pips(x["sym"], b.hour[e], scen) * E.PIP; spx = E.spread_pips(x["sym"], b.hour[j], scen) * E.PIP
        exit_bid = x["exit_px"] + slip if x["side"] == "BUY" else x["exit_px"] - slip - spx
        x["pips_long"] = ((exit_bid - slip) - (b.o[e] + spe + slip)) / E.PIP
        x["pips_short"] = ((b.o[e] - slip) - (exit_bid + spx + slip)) / E.PIP
        x["pipval"] = E.PIP_USD; x["swap_units"] = 0; x["exit_year"] = x["sig_t"][:4]; x["notional"] = 1000 * b.o[e]; x["risk_usd"] = x["risk"]
        x["exit_t"] = x["exit_t"][:16]; x["entry_t"] = x["entry_t"][:16]
        assert abs((x["pips_long"] if x["side"] == "BUY" else x["pips_short"]) - x["pips"]) < 1e-6, "twin reconstruction mismatch"
    return tr


# ======================= COMMON (C) =======================
def twin_null(trades, comm, sw, actual):
    a = [(x["pips_long"] - SWAPS[sw] * x["swap_units"]) * x["pipval"] - comm for x in trades]
    s = [(x["pips_short"] - SWAPS[sw] * x["swap_units"]) * x["pipval"] - comm for x in trades]
    mu = sum((p + q) / 2 for p, q in zip(a, s)); sd = math.sqrt(sum(((p - q) / 2) ** 2 for p, q in zip(a, s)))
    rng = random.Random(SEED); ge = 0; draws = []
    for _ in range(NTWIN):
        tot = 0.0
        for p, q in zip(a, s): tot += p if rng.random() < 0.5 else q
        draws.append(tot)
        if tot >= actual - 1e-9: ge += 1
    p_emp = (ge + 1) / (NTWIN + 1); z = (actual - mu) / sd if sd > 0 else 0.0
    p_norm = 0.5 * math.erfc(z / math.sqrt(2))
    return dict(twin_mean=round(mu, 2), twin_sd=round(sd, 2), z=round(z, 3), p_empirical=p_emp, p_normal=p_norm, p_used=max(p_emp, p_norm),
                p_RC=min(1.0, max(p_emp, p_norm) * M_TOTAL)), [(d - mu) / sd if sd > 0 else 0.0 for d in draws]


def block_boot(trades, nets, all_days):
    daily = {d: 0.0 for d in all_days}
    for x, nv in zip(trades, nets): daily[x["exit_t"][:10]] = daily.get(x["exit_t"][:10], 0.0) + nv
    xs = [daily[d] for d in sorted(daily)]; n = len(xs); rng = random.Random(SEED); tots = []
    for _ in range(NBOOT):
        tot = 0.0; m = 0
        while m < n:
            k = rng.randrange(n - BLOCK + 1); take = min(BLOCK, n - m); tot += sum(xs[k:k + take]); m += take
        tots.append(tot)
    tots.sort()
    return dict(days=n, total=round(sum(xs), 2), ci95=[round(tots[int(0.025 * NBOOT)], 2), round(tots[int(0.975 * NBOOT) - 1], 2)], p_le0=round(sum(1 for v in tots if v <= 0) / NBOOT, 4))


def p0_replay(trades, nets):
    order = sorted(range(len(trades)), key=lambda i: trades[i]["entry_t"])
    open_, adm, rej = [], [], {"notional": 0, "risk": 0, "aggregate": 0, "daily": 0, "shutdown": 0}
    realised_by_day = {}; cum = 0.0; shut = False; eq = []; peak = 0.0; mdd = 0.0
    def settle(upto):
        nonlocal cum, peak, mdd, shut
        still = []
        for (i, nv) in sorted(open_, key=lambda z: trades[z[0]]["exit_t"]):
            if trades[i]["exit_t"] <= upto:
                cum += nv; d = trades[i]["exit_t"][:10]; realised_by_day[d] = realised_by_day.get(d, 0.0) + nv
                peak = max(peak, cum); mdd = max(mdd, peak - cum)
                if cum <= -150: shut = True
            else: still.append((i, nv))
        open_[:] = still
    for i in order:
        x = trades[i]; settle(x["entry_t"])
        if shut: rej["shutdown"] += 1; continue
        if x["notional"] > 1000 + 1e-9 or sum(trades[k]["notional"] for k, _ in open_) + x["notional"] > 1000 + 1e-9: rej["notional"] += 1; continue
        if x["risk_usd"] > 12.5: rej["risk"] += 1; continue
        if sum(trades[k]["risk_usd"] for k, _ in open_) + x["risk_usd"] > 25: rej["aggregate"] += 1; continue
        if realised_by_day.get(x["entry_t"][:10], 0.0) <= -50: rej["daily"] += 1; continue
        open_.append((i, nets[i])); adm.append(i)
    settle("9999")
    return dict(admitted=len(adm), rejected=rej, net=round(cum, 2), max_dd=round(mdd, 2), shutdown_hit=shut,
                feasible=len(adm) >= 30 and not shut and cum > 0), adm


def yearly(trades, nets, years):
    out = {y: 0.0 for y in years}
    for x, nv in zip(trades, nets):
        if x["exit_year"] in out: out[x["exit_year"]] += nv
    return {y: round(v, 2) for y, v in out.items()}


def pf(nets):
    g = sum(v for v in nets if v > 0); b = -sum(v for v in nets if v < 0)
    return round(g / b, 3) if b > 0 else None


# ======================= RUN =======================
RES = {"register_sha256": REG_HASH, "M_total": M_TOTAL}
print("Test A ...", flush=True)
gbp = gbp_daily_close()
A = {}
for s in SYMS8:
    r = run_A_symbol(s, gbp)
    for key, tr in r.items(): A.setdefault(key, []).extend(tr)
    print(" ", s, len(r[("base", "fixed")]), flush=True)
YA = [str(y) for y in range(2010, 2025)]
alldays_A = sorted({x for x in gbp})
grid = {}
for (scen, mode), tr in A.items():
    for cn, cv in (("C07", C07), ("C14", C14)):
        for sw in SWAPS:
            nets = [net_of(x, cv, sw) for x in tr]
            yr = yearly(tr, nets, YA)
            grid[f"{scen}|{mode}|{cn}|{sw}"] = dict(n=len(tr), net=round(sum(nets), 2), pf=pf(nets), pos_years=sum(1 for v in yr.values() if v > 0), years=yr,
                                                   by_sym={s: round(sum(nv for x, nv in zip(tr, nets) if x["sym"] == s), 2) for s in SYMS8})
trA = A[("base", "fixed")]; netsA = [net_of(x, C14, "SW1") for x in trA]
gross = [x["pips"] * x["pipval"] for x in trA]
twA, zA = twin_null(trA, C14, "SW1", sum(netsA))
bootA = block_boot(trA, netsA, alldays_A)
p0A, admA = p0_replay(trA, netsA)
p0A_years = yearly([trA[i] for i in admA], [netsA[i] for i in admA], YA)
RES["T15A"] = dict(grid=grid, decisive=grid["base|fixed|C14|SW1"], twin=twA, bootstrap=bootA, P0=p0A, P0_years=p0A_years,
                   gross_usd=round(sum(gross), 2), mean_hold_nights=round(sum(x["nights"] for x in trA) / len(trA), 1),
                   win_rate=round(sum(1 for v in netsA if v > 0) / len(netsA), 3), exits={r_: sum(1 for x in trA if x["reason"] == r_) for r_ in ("stop", "stop_gap", "channel", "time", "data_end")},
                   median_stop_pips=sorted(x["stop_pips"] for x in trA)[len(trA) // 2], median_risk_usd=round(sorted(x["risk_usd"] for x in trA)[len(trA) // 2], 2))
with open(os.path.join(R, "T15A_trades_base_fixed.csv"), "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["sym", "side", "signal_day", "entry_t", "exit_t", "reason", "pips", "swap_rollover_units", "pipval_usd", "stop_pips", "risk_usd", "notional_usd", "net_C14_SW1", "P0_admitted"])
    adm_set = set(admA)
    for i, x in enumerate(trA):
        w.writerow([x["sym"], x["side"], x["sig_day"], x["entry_t"], x["exit_t"], x["reason"], round(x["pips"], 2), x["swap_units"], round(x["pipval"], 4), round(x["stop_pips"], 1), round(x["risk_usd"], 2), round(x["notional"], 2), round(netsA[i], 2), int(i in adm_set)])
print("A done", RES["T15A"]["decisive"]["net"], twA, flush=True)

print("Test B ...", flush=True)
E.START_TRADING = "2015.01.01 00:00:00"
E._cache["EURUSD"] = make_bars("EURUSD", 2015, 2022); E._cache["GBPUSD"] = make_bars("GBPUSD", 2015, 2022)
daysB = sorted({d for d in E._cache["EURUSD"].date if "2015.01.01" <= d <= "2022.12.31" and pdate(d).weekday() < 5})
YB = [str(y) for y in range(2015, 2023)]
rowsB = {"T15B1": schedule_rows(E._cache["EURUSD"], "SELL", lambda d: london_to_broker(d, 7), lambda d: ny_to_broker(d, 8), "S034", daysB),
         "T15B2": schedule_rows(E._cache["GBPUSD"], "BUY", lambda d: london_to_broker(d, 16), lambda d: ny_to_broker(d, 16), "S040", daysB)}
zB = {}
for tid, rows in rowsB.items():
    g = {}
    for scen in ("base", "stress"):
        for cn, cv in (("C07", C07), ("C14", C14)):
            tr = b_trades_with_twins(rows, scen, cv); nets = [x["net"] for x in tr]; yr = yearly(tr, nets, YB)
            g[f"{scen}|{cn}"] = dict(n=len(tr), net=round(sum(nets), 2), pf=pf(nets), pos_years=sum(1 for v in yr.values() if v > 0), years=yr,
                                     net_pips_per_trade=round(sum(x["pips"] for x in tr) / len(tr) - cv / 0.10, 3))
    tr = b_trades_with_twins(rows, "base", C14); nets = [x["net"] for x in tr]
    E.SCEN["zero"] = (0.0, 0.0); gz = V.simulate_v2(rows, "zero", commission=0.0)
    tw, zB[tid] = twin_null(tr, C14, "SW0", sum(nets))
    p0, _ = p0_replay(tr, nets)
    RES[tid] = dict(grid=g, decisive=g["base|C14"], twin=tw, bootstrap=block_boot(tr, nets, daysB), P0=p0, signals=len(rows),
                    gross_pips_per_trade=round(sum(x["pips"] for x in gz) / len(gz), 3))
    with open(os.path.join(R, f"{tid}_signals.csv"), "w", newline="") as fh:
        fh.write("strategy_id,symbol,signal_bar_open,side,stop_pips,target_pips,max_hold_bars\n")
        for r_ in rows: fh.write(",".join(str(v) for v in r_) + "\n")
    print(tid, g["base|C14"]["net"], tw, flush=True)

# max-statistic RC across the 3 new tests (same twin index r; independent draws per test)
obs = {"T15A": twA["z"], "T15B1": RES["T15B1"]["twin"]["z"], "T15B2": RES["T15B2"]["twin"]["z"]}
mx = [max(a, b, c) for a, b, c in zip(zA, zB["T15B1"], zB["T15B2"])]
RES["maxstat_RC_new3"] = {k: round((sum(1 for m in mx if m >= z) + 1) / (NTWIN + 1), 5) for k, z in obs.items()}

# ======================= DECISION =======================
def decide(tid, need_years):
    d = RES[tid]; c1 = d["decisive"]["pos_years"] >= need_years; c2 = d["twin"]["p_RC"] < 0.01; c3 = d["P0"]["feasible"]
    d["decision"] = dict(years_ok=c1, need_years=need_years, null_ok=c2, p0_ok=c3, verdict="PASS" if (c1 and c2 and c3) else "REJECT")
decide("T15A", 10); decide("T15B1", 6); decide("T15B2", 6)
json.dump(RES, open(os.path.join(R, "results_15y.json"), "w"), indent=1)
for tid in ("T15A", "T15B1", "T15B2"): print(tid, RES[tid]["decision"])
print("maxstat", RES["maxstat_RC_new3"])
