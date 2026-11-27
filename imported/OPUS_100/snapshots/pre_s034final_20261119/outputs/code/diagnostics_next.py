"""Unconditional event studies / predictive diagnostics for the pre-registered hypotheses S034, S035, S036, S037, S039
(NEXT_BATCH_REGISTER.csv, hash NEXT_BATCH_REGISTER.sha256). No strategy backtest here. Uses only 2023-2024 outcomes
(2022 = look-back warm-up only). Moving-block bootstrap, seed 20261119. Run from workspace root."""
import os, sys, math, json, random, csv, hashlib
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import SYMS, load, PIP, BASE_SPREAD, ROOT, COMMISSION, PIP_USD
OUT = os.path.join(ROOT, "outputs")
REG_HASH = open(os.path.join(OUT, "NEXT_BATCH_REGISTER.sha256")).read().split()[0]
assert hashlib.sha256(open(os.path.join(OUT, "NEXT_BATCH_REGISTER.csv"), "rb").read()).hexdigest() == REG_HASH, "register changed after registration!"
RT_COMM_PIPS = COMMISSION / PIP_USD     # 0.7 pip-equivalent
COST = {s: BASE_SPREAD[s] + RT_COMM_PIPS for s in SYMS}          # base round-trip cost, pips
rng = random.Random(20261119); NBOOT = 5000
RES = {}

def mean(x): return sum(x) / len(x) if x else float("nan")
def sd(x):
    if len(x) < 2: return float("nan")
    m = mean(x); return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1))
def tstat(x): return mean(x) / (sd(x) / math.sqrt(len(x))) if len(x) > 1 and sd(x) > 0 else float("nan")
def block_boot(series, L, stat=mean, nb=NBOOT):
    """moving-block bootstrap of an ordered series; returns sorted list of statistic draws"""
    n = len(series); draws = []
    if n == 0: return draws
    L = max(1, min(L, n)); starts = n - L + 1
    for _ in range(nb):
        s = []
        while len(s) < n:
            k = rng.randrange(starts); s.extend(series[k:k + L])
        draws.append(stat(s[:n]))
    draws.sort(); return draws
def ci(draws, level):
    a = (1 - level) / 2; return draws[int(a * len(draws))], draws[int((1 - a) * len(draws)) - 1]
def summarize(series, L, label=None):
    d = block_boot(series, L); lo95, hi95 = ci(d, .95); lo90, hi90 = ci(d, .90)
    return dict(n=len(series), mean=round(mean(series), 3), sd=round(sd(series), 3), t_naive=round(tstat(series), 2), effect_size_mean_over_sd=round(mean(series) / sd(series), 3) if sd(series) > 0 else None,
                share_pos=round(sum(1 for v in series if v > 0) / len(series), 3), ci95=[round(lo95, 3), round(hi95, 3)], ci90=[round(lo90, 3), round(hi90, 3)])
def yr(d): return d[:4]

# ============ H1 / S034: home-hours time-of-day, daily ============
def day_legs(sym, asia=False):
    b = load(sym); out = []   # (date, legA_pips, legB_pips)
    dates = sorted({d for d in b.date if "2023.01.01" <= d <= "2024.12.31"})
    a0, a1, a2 = ("02:00:00", "08:00:00", "15:00:00") if asia else ("09:00:00", "15:00:00", "23:00:00")
    for d in dates:
        if datetime.strptime(d, "%Y.%m.%d").weekday() >= 5: continue
        i0, i1, i2 = b.idx.get(d + " " + a0), b.idx.get(d + " " + a1), b.idx.get(d + " " + a2)
        if i0 is None or i1 is None or i2 is None: continue
        out.append((d, (b.o[i1] - b.o[i0]) / PIP, (b.o[i2] - b.o[i1]) / PIP))
    return out
H1 = {}
for sym in SYMS:
    asia = sym in ("AUDUSD", "NZDUSD")
    legs = day_legs(sym, asia)
    r = dict(window="Asia 02-08 / US 15-23?" if asia else "EU 09-15 / US 15-23")
    if asia:   # AUD/NZD: local window 02:00-08:00 broker (SELL), then 08:00 -> 15:00 not tested; US leg uses 15:00->23:00
        b = load(sym); legsB = []
        for d, A, _ in legs:
            i1, i2 = b.idx.get(d + " 15:00:00"), b.idx.get(d + " 23:00:00")
            if i1 is not None and i2 is not None: legsB.append((d, A, (b.o[i2] - b.o[i1]) / PIP))
        legs = legsB
    for leg, sgn, name in (("A", -1, "local-session SELL"), ("B", +1, "US-session BUY")):
        k = 1 if leg == "A" else 2
        ser = [sgn * x[k] for x in legs]              # traded-direction pips, gross of costs
        per = {y: [sgn * x[k] for x in legs if yr(x[0]) == y] for y in ("2023", "2024")}
        r[f"leg{leg}_{name}"] = dict(pooled=summarize(ser, 10), y2023=dict(n=len(per["2023"]), mean=round(mean(per["2023"]), 3), t=round(tstat(per["2023"]), 2)),
                                    y2024=dict(n=len(per["2024"]), mean=round(mean(per["2024"]), 3), t=round(tstat(per["2024"]), 2)), break_even_pips=round(COST[sym], 2))
    H1[sym] = r
RES["S034"] = H1
# descriptive hourly profile (exploratory, NOT decisive): mean pips per broker hour (open->open), by year
prof = {}
for sym in SYMS:
    b = load(sym); acc = {y: {h: [] for h in range(24)} for y in ("2023", "2024")}
    for i in range(b.n - 4):
        d = b.date[i]
        if not ("2023.01.01" <= d <= "2024.12.31") or b.minute[i] != 0: continue
        if i + 4 >= b.n or b.hour[i + 4 if False else i] != b.hour[i]: continue
        j = b.idx.get(b.date[i] + " %02d:00:00" % ((b.hour[i] + 1) % 24)) if b.hour[i] < 23 else None
        if j is None: continue
        acc[yr(d)][b.hour[i]].append((b.o[j] - b.o[i]) / PIP)
    prof[sym] = {y: {h: round(mean(v), 3) if v else None for h, v in acc[y].items()} for y in acc}
RES["hourly_profile_pips_open_to_open"] = prof

# ============ weekly machinery ============
def mondays():
    ds = sorted({d for d in load("EURUSD").date if "2023.01.01" <= d <= "2024.12.31"})
    return [d for d in ds if datetime.strptime(d, "%Y.%m.%d").weekday() == 0]
def bar_at(b, d, hm):
    return b.idx.get(d + " " + hm)
def shift(d, days): return (datetime.strptime(d, "%Y.%m.%d") + timedelta(days=days)).strftime("%Y.%m.%d")
SKIPPED = {"missing_boundary": 0}
def week_obs(sym, J):
    """per Monday: (monday, r_J pips (close-to-close), fwd pips (Mon 01:00 open -> Fri 22:45 close), trailing 4w vol pips)"""
    b = load(sym); out = {}
    for m in mondays():
        i_now = bar_at(b, m, "00:45:00"); i_then = bar_at(b, shift(m, -7 * J), "00:45:00")
        i_in = bar_at(b, m, "01:00:00"); i_out = bar_at(b, shift(m, 4), "22:45:00")
        if None in (i_now, i_then, i_in, i_out): SKIPPED["missing_boundary"] += 1; continue
        out[m] = ((b.c[i_now] - b.c[i_then]) / PIP, (b.c[i_out] - b.o[i_in]) / PIP, i_now)
    return out
def vol4(sym, i_now):
    b = load(sym); j = i_now - 4 * 480
    if j < 1: return None
    return math.sqrt(sum(((b.c[k] - b.c[k - 1]) / PIP) ** 2 for k in range(j + 1, i_now + 1)))

# ============ H2 / S035 weekly TSMOM (and sensitivity J) ============
def tsmom_stats(J):
    W = {s: week_obs(s, J) for s in SYMS}
    weeks = sorted({m for s in SYMS for m in W[s]})
    wk_series = []; obs = []   # weekly pooled mean x ; and per pair-week obs
    for m in weeks:
        xs = [(1 if W[s][m][0] > 0 else -1) * W[s][m][1] for s in SYMS if m in W[s] and W[s][m][0] != 0]
        if xs: wk_series.append((m, mean(xs)))
        for s in SYMS:
            if m in W[s] and W[s][m][0] != 0: obs.append((m, s, (1 if W[s][m][0] > 0 else -1) * W[s][m][1]))
    return wk_series, obs, W
def report_weekly(wk_series, be):
    ser = [v for _, v in wk_series]
    pooled = summarize(ser, 4)
    per = {y: [v for m, v in wk_series if yr(m) == y] for y in ("2023", "2024")}
    return dict(pooled=pooled, y2023=dict(n=len(per["2023"]), mean=round(mean(per["2023"]), 3), t=round(tstat(per["2023"]), 2)), y2024=dict(n=len(per["2024"]), mean=round(mean(per["2024"]), 3), t=round(tstat(per["2024"]), 2)), break_even_pips=round(be, 2))
BE_AVG = mean([COST[s] for s in SYMS])
H2 = {}
for J in (8, 1, 4, 12):
    wk, obs, W = tsmom_stats(J)
    H2[f"J={J}w"] = dict(report_weekly(wk, BE_AVG), decisive=(J == 8), per_pair={s: dict(n=len([o for o in obs if o[1] == s]), mean=round(mean([o[2] for o in obs if o[1] == s]), 3), t=round(tstat([o[2] for o in obs if o[1] == s]), 2)) for s in SYMS})
    if J == 8: WK8, OBS8 = wk, obs
RES["S035"] = H2

# ============ H3 / S036 vol-gate diagnostic on J=8 ============
W8 = {s: week_obs(s, 8) for s in SYMS}
volhist = {s: [] for s in SYMS}; tobs = []   # (monday, sym, x, tercile)
allmon = sorted({d for d in load("EURUSD").date if "2022.11.28" <= d <= "2024.12.31" and datetime.strptime(d, "%Y.%m.%d").weekday() == 0})
for m in allmon:
    for s in SYMS:
        b = load(s); i_now = bar_at(b, m, "00:45:00")
        if i_now is None: continue
        v = vol4(s, i_now)
        if v is None: continue
        if m >= "2023.01.01" and m in W8[s] and W8[s][m][0] != 0 and len(volhist[s]) >= 20:
            h = sorted(volhist[s]); lo, hi = h[len(h) // 3], h[(2 * len(h)) // 3]
            ter = "low" if v <= lo else ("high" if v > hi else "mid")
            tobs.append((m, s, (1 if W8[s][m][0] > 0 else -1) * W8[s][m][1], ter))
        volhist[s].append(v)             # appended AFTER use (causal)
H3 = {}
for ter in ("low", "mid", "high"):
    xs = [o[2] for o in tobs if o[3] == ter]; H3[ter] = dict(n=len(xs), mean=round(mean(xs), 3), sd=round(sd(xs), 3))
    for y in ("2023", "2024"):
        xy = [o[2] for o in tobs if o[3] == ter and yr(o[0]) == y]; H3[ter][y] = dict(n=len(xy), mean=round(mean(xy), 3) if xy else None)
# CI of (low+mid) - high via block bootstrap over weeks
wk_order = sorted({o[0] for o in tobs})
byw = {m: [o for o in tobs if o[0] == m] for m in wk_order}
def diff_stat(weeks_list):
    a = [o[2] for m in weeks_list for o in byw[m] if o[3] != "high"]; c = [o[2] for m in weeks_list for o in byw[m] if o[3] == "high"]
    return mean(a) - mean(c) if a and c else 0.0
L = 4; ds = []
for _ in range(NBOOT):
    s = []
    while len(s) < len(wk_order):
        k = rng.randrange(len(wk_order) - L + 1); s.extend(wk_order[k:k + L])
    ds.append(diff_stat(s[:len(wk_order)]))
ds.sort()
H3["diff_lowmid_minus_high"] = dict(point=round(diff_stat(wk_order), 3), ci90=[round(ds[int(.05 * NBOOT)], 3), round(ds[int(.95 * NBOOT) - 1], 3)], warmup="min 20 prior weeks per pair -> 2023 coverage partial", n_pairweeks=len(tobs))
for y in ("2023", "2024"):
    wy = [m for m in wk_order if yr(m) == y]
    H3["diff_" + y] = round(diff_stat(wy), 3) if wy else None
RES["S036"] = H3

# ============ H4 / S037 dollar-factor trend (J=4) ============
def factor_obs(J=4):
    W = {s: week_obs(s, J) for s in SYMS}; out = []
    for m in mondays():
        if not all(m in W[s] for s in SYMS): continue
        # factor trailing return: mean of log returns approximated by mean of pip returns scaled by price (use log of closes)
        fs = []
        for s in SYMS:
            b = load(s); i_now = bar_at(b, m, "00:45:00"); i_then = bar_at(b, shift(m, -7 * J), "00:45:00")
            fs.append(math.log(b.c[i_now] / b.c[i_then]))
        f = mean(fs)
        if f == 0: continue
        out.append((m, mean([(1 if f > 0 else -1) * W[s][m][1] for s in SYMS])))
    return out
f4 = factor_obs(4)
RES["S037"] = dict(report_weekly(f4, BE_AVG), note="source states factor explains contemporaneous variation only")
# ============ H5 / S039 cross-sectional momentum (J=4) ============
W4 = {s: week_obs(s, 4) for s in SYMS}; cs = []
for m in mondays():
    if not all(m in W4[s] for s in SYMS): continue
    # rank by log return over J (use pips return / price to normalise)
    sc = []
    for s in SYMS:
        b = load(s); i_now = bar_at(b, m, "00:45:00"); i_then = bar_at(b, shift(m, -28), "00:45:00")
        sc.append((math.log(b.c[i_now] / b.c[i_then]), s))
    sc.sort(); bot, top = sc[0][1], sc[-1][1]
    cs.append((m, W4[top][m][1] - W4[bot][m][1], COST[top] + COST[bot]))
ser = [x[1] for x in cs]
rep = dict(pooled=summarize(ser, 4), y2023=dict(n=len([1 for x in cs if yr(x[0]) == "2023"]), mean=round(mean([x[1] for x in cs if yr(x[0]) == "2023"]), 3), t=round(tstat([x[1] for x in cs if yr(x[0]) == "2023"]), 2)),
           y2024=dict(n=len([1 for x in cs if yr(x[0]) == "2024"]), mean=round(mean([x[1] for x in cs if yr(x[0]) == "2024"]), 3), t=round(tstat([x[1] for x in cs if yr(x[0]) == "2024"]), 2)), break_even_pips=round(mean([x[2] for x in cs]), 2))
RES["S039"] = rep
RES["skipped_weeks"] = SKIPPED

# ============ pre-registered verdicts ============
def verdict_weekly(r, one_sided90=True):
    p = r["pooled"]; ok = [p["mean"] > 0, r["y2023"]["mean"] > 0, r["y2024"]["mean"] > 0, p["mean"] >= r["break_even_pips"], p["ci90"][0] > 0]
    return dict(criteria=["pooled>0", "2023>0", "2024>0", "mean>=break_even", "90%CI_lower>0"], passed=ok, SUPPORTED=all(ok))
V = {"S035": verdict_weekly(H2["J=8w"]), "S037": verdict_weekly(RES["S037"]), "S039": verdict_weekly(RES["S039"])}
V["S034"] = {}
for sym in ("EURUSD",):
    for leg in ("legA_local-session SELL", "legB_US-session BUY"):
        r = H1[sym][leg]; p = r["pooled"]
        ok = [r["y2023"]["mean"] > 0, r["y2024"]["mean"] > 0, p["ci95"][0] > 0, p["mean"] >= r["break_even_pips"]]
        V["S034"][f"{sym} {leg}"] = dict(criteria=["2023>0", "2024>0", "95%CI_lower>0", "mean>=break_even"], passed=ok, SUPPORTED=all(ok))
d = H3["diff_lowmid_minus_high"]; V["S036"] = dict(criteria=["diff>0 both years", "90%CI lower>0"], passed=[(H3.get("diff_2023") or 0) > 0 and (H3.get("diff_2024") or 0) > 0, d["ci90"][0] > 0], SUPPORTED=((H3.get("diff_2023") or 0) > 0 and (H3.get("diff_2024") or 0) > 0 and d["ci90"][0] > 0), note="overlay: never a standalone strategy")
RES["VERDICTS"] = V
json.dump(RES, open(os.path.join(OUT, "data_checks", "diagnostics_next.json"), "w"), indent=1)
print(json.dumps(V, indent=1))
print("S034 EURUSD", json.dumps(H1["EURUSD"], indent=1)[:1500])
print("S035", {k: (v["pooled"]["mean"], v["pooled"]["ci90"], v["y2023"]["mean"], v["y2024"]["mean"]) for k, v in H2.items()})
print("S037", RES["S037"]["pooled"]["mean"], RES["S037"]["pooled"]["ci90"], RES["S037"]["y2023"], RES["S037"]["y2024"])
print("S039", rep)
print("S036", H3)
