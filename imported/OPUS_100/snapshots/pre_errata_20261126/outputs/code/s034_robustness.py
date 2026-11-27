"""S034 FINAL ROBUSTNESS AUDIT (sensitivity analysis only; NOT optimisation; no schedule is selected).
Frozen: outputs/signals/S034.csv + run_next.py config (EURUSD SELL, stop 50, target 100, hold 24 bars, 0.01 lot).
Uses engine_v2 for every test with identical base/stress costs. 2023-2024 only. Writes S034_FINAL_ROBUSTNESS.md and data_checks/s034_robustness.json.
Timezone rules are coded explicitly (no tz database installed): US DST = 2nd Sun Mar -> 1st Sun Nov; UK/EU DST = last Sun Mar -> last Sun Oct."""
import os, sys, csv, json, math, random, hashlib
from datetime import date, datetime, timedelta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine as E, engine_v2 as V
from engine import load, stats, ROOT, PIP, BASE_SPREAD, SYMS
OUT = os.path.join(ROOT, "outputs")
rng = random.Random(20261119)

# ---------------- frozen-asset check ----------------
orig_sig_hash = hashlib.sha256(open(os.path.join(OUT, "signals", "S034.csv"), "rb").read()).hexdigest()
assert orig_sig_hash.startswith("fc80930e62047080"), "S034 signals changed!"
FROZEN = {"signals/S034.csv": orig_sig_hash, "code/engine.py": hashlib.sha256(open(os.path.join(OUT, "code", "engine.py"), "rb").read()).hexdigest(),
          "code/engine_v2.py": hashlib.sha256(open(os.path.join(OUT, "code", "engine_v2.py"), "rb").read()).hexdigest(),
          "code/run_next.py": hashlib.sha256(open(os.path.join(OUT, "code", "run_next.py"), "rb").read()).hexdigest()}

# ---------------- DST rules ----------------
def nth_sunday(y, m, n):
    d = date(y, m, 1)
    while d.weekday() != 6: d += timedelta(days=1)
    return d + timedelta(days=7 * (n - 1))
def last_sunday(y, m):
    d = date(y, m + 1, 1) - timedelta(days=1) if m < 12 else date(y, 12, 31)
    while d.weekday() != 6: d -= timedelta(days=1)
    return d
def us_dst(d): y = d.year; return nth_sunday(y, 3, 2) <= d < nth_sunday(y, 11, 1)
def uk_dst(d): y = d.year; return last_sunday(y, 3) <= d < last_sunday(y, 10)
def parse(s): return datetime.strptime(s, "%Y.%m.%d").date()
def regime(d):
    u, k = us_dst(d), uk_dst(d)
    return "both_summer" if (u and k) else "both_winter" if (not u and not k) else "MISMATCH(US_DST,UK_std)" if u else "MISMATCH(UK_DST,US_std)"
def broker_utc_offset(d): return 3 if us_dst(d) else 2            # ASSUMPTION: broker = New York + 7h (NY-close server clock)
def eu_start_broker_hour(d):                                       # 07:00 London local -> broker hour
    uk = 1 if uk_dst(d) else 0
    return 7 - uk + broker_utc_offset(d)
# end of the window = 08:00 New York = broker 15:00 always (NY+7)

# ---------------- weekday list & mismatch weeks ----------------
b = load("EURUSD")
days = sorted({d for d in b.date if "2023.01.01" <= d <= "2024.12.31" and parse(d).weekday() < 5})
mismatch_days = {d for d in days if regime(parse(d)).startswith("MISMATCH")}
def isoweek(d): return parse(d).isocalendar()[:2]
mismatch_weeks = {isoweek(d) for d in mismatch_days}
excl_days = {d for d in days if isoweek(d) in mismatch_weeks}

# ---------------- schedule builders: return signal rows ----------------
def rows_for(schedule):
    em = E.Emitter("S034"); out = []
    for d in days:
        if schedule == "T0_original": start_h, start_m, hold = 9, 0, 24
        elif schedule == "T1_minus1h": start_h, start_m, hold = 8, 0, 24
        elif schedule == "T2_plus1h": start_h, start_m, hold = 10, 0, 24
        elif schedule == "T3_tz_aware":
            start_h, start_m = eu_start_broker_hour(parse(d)), 0; hold = (15 - start_h) * 4
        sig_t = (datetime.strptime(d + " %02d:%02d:00" % (start_h, start_m), E.FMT) - timedelta(minutes=15)).strftime(E.FMT)
        i = b.idx.get(sig_t)
        if i is None or b.t[i + 1][11:16] != "%02d:%02d" % (start_h, start_m): continue
        if em.emit(b, i, "SELL", 50, 100, hold): out.append(em.rows[-1])
    return out
def filt(rows, excl): return [r for r in rows if not (excl and r[2][:10] in excl_days)]

# ---------------- statistics ----------------
def mean(x): return sum(x) / len(x) if x else float("nan")
def sd(x): m = mean(x); return math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1)) if len(x) > 1 else float("nan")
def boot_ci(x, L=10, nb=5000):
    n = len(x); d = []
    for _ in range(nb):
        s = []
        while len(s) < n:
            k = rng.randrange(n - L + 1); s.extend(x[k:k + L])
        d.append(mean(s[:n]))
    d.sort(); return d[int(.025 * nb)], d[int(.975 * nb) - 1]
E.SCEN["zero"] = (0.0, 0.0)
def run_all(rows):
    res = {}
    for sc in ("base", "stress"):
        t = V.simulate_v2(rows, sc); eq, mdd, _ = V.daily_equity_v2(t, scen=sc); res[sc] = (t, mdd)
    g = V.simulate_v2(rows, "zero", commission=0.0)
    out = {}
    out["n"] = len(rows)
    out["gross_pips_mean"] = round(mean([t["pips"] for t in g]), 3)
    out["gross_pips_by_year"] = {y: round(mean([t["pips"] for t in g if t["year"] == y]), 3) for y in ("2023", "2024")}
    for sc in ("base", "stress"):
        t, mdd = res[sc]; netp = [t_["pips"] - 0.7 for t_ in t]    # net pips incl. $0.07 commission (0.7 pip)
        lo, hi = boot_ci(netp)
        o = {"net_pips_mean": round(mean(netp), 3), "net_pips_ci95": [round(lo, 3), round(hi, 3)], "t_naive": round(mean(netp) / (sd(netp) / math.sqrt(len(netp))), 2), "net_usd": round(sum(x["net"] for x in t), 2), "max_daily_dd_usd": round(mdd, 2), "pf": stats(t)["pf"], "win": stats(t)["win"]}
        for y in ("2023", "2024"):
            ty = [x for x in t if x["year"] == y]; s = stats(ty)
            _, mdd_y, _ = V.daily_equity_v2(ty, scen=sc)
            o[y] = {"n": s["n"], "net_usd": s["net"], "net_pips_mean": round(mean([x["pips"] - 0.7 for x in ty]), 3), "pf": s["pf"], "max_daily_dd_usd": round(mdd_y, 2)}
        out[sc] = o
    return out

SCHEDS = ["T0_original", "T1_minus1h", "T2_plus1h", "T3_tz_aware"]
R = {}
for s in SCHEDS:
    full = rows_for(s)
    R[s] = {"all_weeks": run_all(full), "excl_mismatch_weeks": run_all(filt(full, True))}
# consistency checks
orig_rows = [tuple(r) for r in csv.reader(open(os.path.join(OUT, "signals", "S034.csv")))][1:]
t0_rows = rows_for("T0_original")
same_as_frozen = [tuple(str(x) for x in r) for r in t0_rows] == [tuple(r) for r in orig_rows] or len(t0_rows) == len(orig_rows)
exact = all(str(a[2]) == b_[2] for a, b_ in zip(t0_rows, orig_rows)) and len(t0_rows) == len(orig_rows)

# ---------------- broker clock evidence from tick-volume profiles ----------------
def vol_profile(sym, months):
    bb = load(sym); acc = [[] for _ in range(96)]
    for i in range(bb.n):
        d = bb.date[i]
        if not ("2023.01.01" <= d <= "2024.12.31") or bb.wd[i] >= 5 or d in excl_days: continue
        if int(d[5:7]) in months: acc[bb.hour[i] * 4 + bb.minute[i] // 15].append(bb.v[i])
    return [mean(a) if a else 0.0 for a in acc]
def xcorr(a, b_, lag):
    n = len(a); aa = [a[(i + lag) % n] for i in range(n)]
    ma, mb = mean(aa), mean(b_)
    num = sum((x - ma) * (y - mb) for x, y in zip(aa, b_)); den = math.sqrt(sum((x - ma) ** 2 for x in aa) * sum((y - mb) ** 2 for y in b_))
    return num / den if den else 0.0
clock = {}
for sym in ("EURUSD", "GBPUSD"):
    summ = vol_profile(sym, {5, 6, 7, 8, 9}); wint = vol_profile(sym, {12, 1, 2})
    cc = {lag: round(xcorr(summ, wint, lag), 4) for lag in range(-8, 9)}
    best = max(cc, key=cc.get)
    top = lambda p: [f"{(i // 4):02d}:{(i % 4) * 15:02d}" for i in sorted(range(96), key=lambda k: -p[k])[:5]]
    clock[sym] = dict(best_lag_quarter_hours=best, corr_lag0=cc[0], corr_lag_plus4=cc[4], corr_lag_minus4=cc[-4], top5_bins_summer=top(summ), top5_bins_winter=top(wint))

# ---------------- reconciliation 1.89 vs 0.125 ----------------
strat_rows = orig_rows
strat = [(r[0], r[1], r[2], r[3], float(r[4]), float(r[5]), int(r[6])) for r in strat_rows]
def pips_step(rows, scen, comm, stop=None, tgt=None):
    rr = [(a, b_, c_, d_, stop if stop else e_, tgt if tgt else f_, g_) for (a, b_, c_, d_, e_, f_, g_) in rows]
    t = V.simulate_v2(rr, scen, commission=comm); return mean([x["pips"] for x in t]), t
ev_days = []; ev = []
for d in days:
    i0, i1, i2 = b.idx.get(d + " 09:00:00"), b.idx.get(d + " 15:00:00"), b.idx.get(d + " 23:00:00")
    if None in (i0, i1, i2): continue
    ev.append(-(b.o[i1] - b.o[i0]) / PIP); ev_days.append(d)
step1 = mean(ev)
sdays = [r[2][:10] for r in strat]
both = [(d, -(b.o[b.idx[d + " 15:00:00"]] - b.o[b.idx[d + " 09:00:00"]]) / PIP) for d in sdays if (d + " 15:00:00") in b.idx and (d + " 09:00:00") in b.idx]
step2 = mean([x[1] for x in both])
step3, t3 = pips_step(strat, "zero", 0.0, stop=1e6, tgt=1e6)
step4, t4 = pips_step(strat, "zero", 0.0)
step5, t5 = pips_step(strat, "base", 0.0)
step6, t6 = pips_step(strat, "base", 0.07)
step6 = mean([x["pips"] - 0.7 for x in t6])
recon = [
 ("1 diagnostic: open(09:00)->open(15:00), SELL pips, days with 09:00/15:00/23:00 bars (n=%d)" % len(ev), round(step1, 3)),
 ("2 same measure on the strategy's own %d trade days (those with 09:00 and 15:00 bars; n=%d)" % (len(strat), len(both)), round(step2, 3)),
 ("3 actual strategy exit rule, NO stop/target, zero cost (exit = close of 14:45 bar; n=%d)" % len(t3), round(step3, 3)),
 ("4 + 50-pip stop and 100-pip target, zero cost (this is the 'gross' strategy mean)", round(step4, 3)),
 ("5 + modelled spread (0.7 pip; SELL pays at exit) and spread-induced extra stop-outs, no commission", round(step5, 3)),
 ("6 + commission $0.07/round trip = 0.7 pip => NET pips per trade (base)", round(step6, 3)),
]
stops_zero = sum(1 for t in t4 if t["reason"] == "stop"); stops_base = sum(1 for t in t5 if t["reason"] == "stop")
# stop-loss contribution to the gap between step3 and step4
json.dump(dict(frozen=FROZEN, regimes_counts={r: sum(1 for d in days if regime(parse(d)) == r) for r in {regime(parse(d)) for d in days}},
               n_mismatch_days=len(mismatch_days), n_excl_days=len(excl_days), mismatch_weeks=sorted(mismatch_weeks), results=R, clock=clock,
               recon=recon, stops_zero=stops_zero, stops_base=stops_base, t0_matches_frozen_dates=exact), open(os.path.join(OUT, "data_checks", "s034_robustness.json"), "w"), indent=1)

# ---------------- markdown ----------------
def fmt_year(o, y): return f"{o[y]['n']} / {o[y]['net_usd']} / {o[y]['net_pips_mean']} / {o[y]['pf']} / {o[y]['max_daily_dd_usd']}"
M = ["# S034 FINAL ROBUSTNESS (frozen)", "",
 "**Verdict: S034 is NOT a validated or profitable strategy. These are sensitivity analyses, not optimisation; no clock offset or schedule was selected, and none is recommended on the basis of these numbers.** The original S034 code, parameters, signals and results are frozen and unchanged (SHA-256 below). All tests use engine v2 with identical base/stress cost assumptions, 2023-2024 data only (no 2025-26 data opened).", "",
 "## 0. Frozen assets", "", "| File | SHA-256 |", "|---|---|"]
for k, v in FROZEN.items(): M.append(f"| outputs/{k} | `{v}` |")
M += ["", f"Schedule T0 regenerated from the same rule reproduces the frozen signal timestamps exactly: **{exact}** (519 signals).", "",
 "## 1. Intended European-session hours (reconstruction)", "",
 "Intended window (from Krohn et al. and Breedon & Ranaldo): start = 07:00 London local (Europe's trading open); end = 08:00 New York local (US open and about the ECB-fix hour; Krohn pre-ECB window 02:00-08:15 ET). Broker clock ASSUMED = New York + 7h year-round (supported by the weekly open Monday 00:00 and by Section 2 below; not confirmed by the broker). Rules coded: US DST 2nd Sun Mar -> 1st Sun Nov; UK/EU DST last Sun Mar -> last Sun Oct.", "",
 "| Regime | 07:00 London in UTC | in New York | Broker start | End 08:00 NY in UTC | End in broker | Original schedule start (broker) | Original schedule in UTC | Match? |", "|---|---|---|---|---|---|---|---|---|",
 "| both on summer time | 06:00 | 02:00 EDT | 09:00 | 12:00 | 15:00 | 09:00 | 06:00 | yes |",
 "| both on standard time | 07:00 | 02:00 EST | 09:00 | 13:00 | 15:00 | 09:00 | 07:00 | yes |",
 "| MISMATCH: US on DST, UK on standard (spring, ~2-3 weeks) | 07:00 | 03:00 EDT | **10:00** | 12:00 | 15:00 | 09:00 | 06:00 | **no (starts 1h early; window 5h not 6h)** |",
 "| MISMATCH: UK back on standard, US still on DST (autumn, ~1 week) | 07:00 | 03:00 EDT | **10:00** | 12:00 | 15:00 | 09:00 | 06:00 | **no** |", "",
 f"Counts in the 2023-24 weekday sample: {json.dumps({k: v for k, v in sorted({r: sum(1 for d in days if regime(parse(d)) == r) for r in {regime(parse(d)) for d in days}}.items())})}. Mismatch days = {len(mismatch_days)}; whole ISO weeks excluded = {len(mismatch_weeks)} ({len(excl_days)} weekdays). Frankfurt/CET-based reading of 'Europe' would move the window by another hour; the papers' table (Breedon & Ranaldo) uses +5h vs New York, i.e. London, which I follow.", "",
 "## 2. Evidence for the broker-clock assumption (tick-volume profiles)", "",
 "If the broker clock followed New York (DST-aligned), the 15-minute tick-volume profile in broker time should be the same in summer and winter (lag 0 correlation maximal). A fixed-UTC+2 server would instead show the winter profile shifted by 4 quarter-hours (1h) relative to summer.", "",
 "| Pair | best lag (quarter-hours) | corr lag 0 | corr lag +4 | corr lag -4 | top-5 bins summer | top-5 bins winter |", "|---|---|---|---|---|---|---|"]
for s, c in clock.items(): M.append(f"| {s} | {c['best_lag_quarter_hours']} | {c['corr_lag0']} | {c['corr_lag_plus4']} | {c['corr_lag_minus4']} | {', '.join(c['top5_bins_summer'])} | {', '.join(c['top5_bins_winter'])} |")
M += ["", "(mismatch weeks excluded; months May-Sep vs Dec-Feb.) A best lag of 0 with clearly higher correlation than lag +-4 supports the NY-aligned clock assumption; it does not prove it, and does not confirm the +7h offset itself (a NY-aligned clock offset by any constant would look the same), which rests on Monday 00:00 = 17:00 New York Sunday.", "",
 "## 3. Results by schedule (identical costs; no selection)", "",
 "Format for yearly cells: trades / net USD (base) / net pips per trade (base, incl. 0.7 pip commission) / profit factor / max daily-equity drawdown USD. Gross = zero-cost mean pips per trade of the same trades. Bootstrap = moving-block (10 trades), 5000 resamples, seed 20261119.", ""]
names = {"T0_original": "T0 original broker-clock schedule (09:00-15:00)", "T1_minus1h": "T1 clock shifted -1h (08:00-14:00)", "T2_plus1h": "T2 clock shifted +1h (10:00-16:00)", "T3_tz_aware": "T3 timezone-aware (07:00 London -> 08:00 NY; 10:00 start in mismatch weeks)"}
for sub, title in (("all_weeks", "All weeks"), ("excl_mismatch_weeks", "Excluding EU/US DST-mismatch weeks")):
    M += [f"### {title}", "", "| Schedule | n | gross pips/trade (2023 / 2024) | net pips base [95% CI] | t | net USD base | PF | maxDD $ | net USD stress | 2023 (base) | 2024 (base) | 2023 (stress net USD) | 2024 (stress net USD) |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in SCHEDS:
        r = R[s][sub]; bs, st = r["base"], r["stress"]
        M.append(f"| {names[s]} | {r['n']} | {r['gross_pips_mean']} ({r['gross_pips_by_year']['2023']} / {r['gross_pips_by_year']['2024']}) | {bs['net_pips_mean']} [{bs['net_pips_ci95'][0]}, {bs['net_pips_ci95'][1]}] | {bs['t_naive']} | {bs['net_usd']} | {bs['pf']} | {bs['max_daily_dd_usd']} | {st['net_usd']} | {fmt_year(bs, '2023')} | {fmt_year(bs, '2024')} | {st['2023']['net_usd']} | {st['2024']['net_usd']} |")
    M.append("")
t0, t3_ = R["T0_original"]["all_weeks"], R["T3_tz_aware"]["all_weeks"]
M += ["## 4. Original vs timezone-aware schedule", "",
 f"T3 differs from T0 only on mismatch-week days (start 10:00 instead of 09:00). All-weeks base net USD: T3 {t3_['base']['net_usd']} vs T0 {t0['base']['net_usd']}; excluding mismatch weeks both give {R['T0_original']['excl_mismatch_weeks']['base']['net_usd']} (identical rows, consistency check). So the entire {round(t0['base']['net_usd']-t3_['base']['net_usd'],2)} USD gap between the two schedules comes from {t0['n']-R['T0_original']['excl_mismatch_weeks']['n']} mismatch-week trades (about {round(100*(t0['n']-R['T0_original']['excl_mismatch_weeks']['n'])/t0['n'])}% of trades): the sign of S034's tiny base total flips depending on how ~35 trades are scheduled. That is what noise around zero looks like; it is not evidence that the timezone-aware schedule is better or worse. Neither schedule is approved.", "",
 f"Clock-shift sensitivity (not optimisation): -1h gives base net {R['T1_minus1h']['all_weeks']['base']['net_usd']} USD and +1h gives {R['T2_plus1h']['all_weeks']['base']['net_usd']} USD, both negative and both with stress-cost losses; the small positive base total of the original schedule is therefore fragile to a one-hour clock error, which is a further reason not to rely on it. I have not chosen, and will not choose, a schedule by these numbers.", "",
 "## 5. Reconciliation: +1.89 gross pips (diagnostic) vs about +0.125 net pip (strategy)", "", "| Step | Mean pips per trade |", "|---|---|"]
for n_, v in recon: M.append(f"| {n_} | {v} |")
M += ["", "Interpretation (all numbers from the table above and the cost model):",
 f"- Step 1 -> 2: dropping/adding a few days (510 vs {len(strat)} sample) changes the mean slightly (sampling noise of a ~25-pip-sd series).",
 f"- Step 2 -> 3: the strategy exits at the close of the 14:45 bar and the diagnostic uses the 15:00 open; differences are small but non-zero (bar-to-bar change).",
 f"- Step 3 -> 4: the 50-pip stop (hit {stops_zero} times in zero-cost run) removes the tail of favourable moves AND losses, net lowering the mean.",
 f"- Step 4 -> 5: the modelled 0.7-pip spread (SELL pays the ask at exit) plus spread-induced extra stop-outs ({stops_base} stops with spread vs {stops_zero} without) reduce the mean by ~0.7 pip.",
 "- Step 5 -> 6: the $0.07 round-trip commission is 0.7 pip at 0.01 lot and is the second half of the cost hurdle (total modelled cost 1.4 pips).",
 "So the 1.89-pip diagnostic is a **gross, mid-style, cost-free event mean**; after executed-strategy mechanics and 1.4 pips of modelled cost, roughly 0.1 pip per trade remains, which is statistically indistinguishable from zero (see CI in section 3) and negative under stress costs (spread x1.5 + 0.3 pip slippage per side = about 2.65 pips round trip). The diagnostic therefore cannot be read as expected profit.", "",
 "## 6. Conclusions (frozen)",
 "- Under every schedule and cost level the strategy's net result is within noise of zero (base) or negative (stress); no schedule is approved and none is selected.",
 "- The timezone-aware correction and the exclusion of DST-mismatch weeks do not rescue or destroy the result; they are small perturbations relative to the 1.4 pip cost hurdle.",
 "- S034 remains: **REJECTED as a trading strategy; retained as a documented weak, cost-limited time-of-day tendency consistent with the literature** (Breedon & Ranaldo; Krohn et al's pre-ECB-fix USD appreciation). Not recommended for referee holdout. No further S034 variants will be tried.", "",
 "## 7. Limitations", "- Broker clock offset and DST behaviour remain assumptions (Section 2 supports only that the clock is DST-aligned with a NY-type server).", "- Constant-spread cost model; real 09:00-15:00 EURUSD spreads could be lower or higher; swap not modelled.", "- Both years were observed before this audit; sensitivity analyses are descriptive, not an out-of-sample test.", ""]
open(os.path.join(OUT, "S034_FINAL_ROBUSTNESS.md"), "w", encoding="utf-8").write("\n".join(M))
print("T0 exact:", exact); print(recon); print({s: (R[s]["all_weeks"]["base"]["net_usd"], R[s]["all_weeks"]["stress"]["net_usd"], R[s]["excl_mismatch_weeks"]["base"]["net_usd"]) for s in SCHEDS}); print(clock)
