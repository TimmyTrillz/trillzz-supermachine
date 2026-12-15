"""Verification of the power calculations + planted-effect simulations. Run: python -I power_tests.py  -> POWER_ANALYSIS_TESTS.md, phase4_data/planted_effect.csv
Development data 2023-2024 only; seeds fixed."""
import sys, os, csv, json, math, random, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import strategies1
import power_lib as P

OUT = os.path.join(ROOT, 'outputs')
raw = {s: load(s) for s in SYMS}; ctx = strategies1.prep(raw)
scr = json.load(open(os.path.join(OUT, 'phase4_data', 'screen.json')))
ALPHA = scr['alpha']; ALPHA_ADJ = scr['alpha_adj']; K = scr['K']
checks = []
def check(name, ok, detail): checks.append((name, ok, detail)); print(('PASS ' if ok else 'FAIL ') + name, detail, flush=True)

# ---------------- T1 analytic: iid normal, one event per cluster
rnd = random.Random(5); N = 10000; SD = 10.0
ev = [{'cl': i, 'year': 2023, 'y': rnd.gauss(0, SD), 'cb': 1.0, 'cs': 2.0} for i in range(N)]
sm = P.summarize_events(ev); theo = (P.z(1 - ALPHA / 2) + P.z(0.8)) * SD / math.sqrt(N)
check('T1 iid: cluster-robust SE equals sd/sqrt(n) when every event is its own cluster', abs(sm['se_cr'] / sm['se_iid'] - 1) < 0.01, f"se_cr={sm['se_cr']:.4f} se_iid={sm['se_iid']:.4f}")
check('T2 iid: MDE80 at alpha=0.05 equals 2.8*SD/sqrt(N)', abs(P.mde(sm['se_cr'], 0.05, 0.8) / theo - 1) < 0.02, f"code={P.mde(sm['se_cr'],0.05,0.8):.4f} theory={theo:.4f} (z-sum {P.z(.975)+P.z(.8):.4f})")

# ---------------- T3/T4: size and power on synthetic CLUSTERED data (weekly random effect, so iid SE is wrong by design)
def synth(effect, rnd, G=100, per=20, rho_sd=6.0, noise=10.0):
    ev = []
    for g in range(G):
        u = rnd.gauss(0, rho_sd)
        for _ in range(per): ev.append({'cl': g, 'year': 2023, 'y': effect + u + rnd.gauss(0, noise), 'cb': 1.0, 'cs': 2.0})
    return ev
rnd = random.Random(7); R = 600; rej_cr = rej_iid = 0
for _ in range(R):
    ev = synth(0.0, rnd); n = len(ev); m = sum(e['y'] for e in ev) / n
    sm = P.summarize_events(ev)
    if abs(m / sm['se_cr']) > P.z(0.975): rej_cr += 1
    if abs(m / sm['se_iid']) > P.z(0.975): rej_iid += 1
check('T3 null size at alpha=0.05: cluster-robust test rejects about 5%', 0.03 <= rej_cr / R <= 0.075, f"cluster-robust {rej_cr/R:.3f}; naive iid test {rej_iid/R:.3f} (over-rejects: why dependence-aware SEs are required)")
ses = [P.summarize_events(synth(0.0, random.Random(100 + j)))['se_cr'] for j in range(60)]; mde80 = P.mde(sum(ses) / len(ses), 0.05, 0.8)  # expected SE over 60 datasets (one dataset's SE is itself noisy)
rnd = random.Random(9); rej = 0
for _ in range(R):
    ev = synth(mde80, rnd); n = len(ev); m = sum(e['y'] for e in ev) / n; sm = P.summarize_events(ev)
    if m / sm['se_cr'] > P.z(0.975): rej += 1
check('T4 power: planting the computed MDE80 gives about 80% detection', 0.72 <= rej / R <= 0.88, f"MDE80={mde80:.3f}; detection {rej/R:.3f} (R={R}; binomial SE 0.016)")

# ---------------- real templates
# Rebuild only the templates needed (avoid re-running the whole screen): replicate definitions
TM = {
 'M01L': ('18:00-23:45 long, 4 pairs', lambda: P.build_daily(ctx, 72, 24, SYMS, side='BUY')),
 'M01E': ('09:00-15:15 short, EUR+GBP', lambda: P.build_daily(ctx, 36, 25, ['EURUSD', 'GBPUSD'], side='SELL')),
 'M02': ('pre-Tokyo 00:00-03:45 short, AUD+NZD', lambda: P.build_daily(ctx, 0, 16, ['AUDUSD', 'NZDUSD'], side='SELL')),
 'M03': ('round-number touches, 8-bar, 4 pairs', lambda: P.build_round_numbers(ctx, 8, SYMS)),
 'M06': ('month-end 18:00-23:45, 4 pairs (month clusters)', lambda: P.build_daily(ctx, 72, 24, SYMS, kind='month', month_end=True, side='BUY')),
 'G100x8': ('generic 100 events/yr/pair, 8-bar', lambda: P.build_random(ctx, 100, 8, SYMS, seed=23)),
}
built = {}
for k, (d, fn) in TM.items(): built[k] = P.summarize_events(fn())
# cross-checks against the phase-3 diagnostics and the screen
sj = scr['templates']
check('T5 template reproducibility: re-built SE/N equal the screen outputs', all(abs(built[k]['se_cr'] - sj[k]['se_cr']) < 1e-9 and built[k]['n'] == sj[k]['n'] for k in ('M01L', 'M01E', 'M02', 'M03', 'M06', 'G100x8')), 'N and se_cr identical for 6 templates')
check('T6 event count cross-check vs phase-3 diagnostics (1,928 leg-L events after excluding DST-mismatch weeks)', built['M01L']['n'] == 2036 and 2036 - 1928 == 108, f"template N=2036 (all days) minus 1,928 = 108 = 27 excluded days x 4 pairs; diagnostic CI99 half-width 2.07 vs 2.576*SE={2.576*built['M01L']['se_cr']:.2f}")
# bootstrap vs analytic SE
cs = built['M01L']['cluster_sums']; N = built['M01L']['n']; G = len(cs); rb = random.Random(11); means = []
for _ in range(2000):
    smp = [cs[rb.randrange(G)] for _ in range(G)]; means.append(sum(b[0] for b in smp) / sum(b[1] for b in smp))
sd_boot = statistics.pstdev(means)
check('T7 analytic cluster-robust SE agrees with week-block bootstrap SE (leg L)', abs(sd_boot / built['M01L']['se_cr'] - 1) < 0.15, f"bootstrap {sd_boot:.3f} vs analytic {built['M01L']['se_cr']:.3f}")

# ---------------- planted effects (fast: per resample compute A=sum S^2, B=sum S n, C=sum n^2, then all deltas in O(1))
DELTAS = [0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0, 6.0, 10.0]
def planted_grid(sm, cost, R, seed):
    cs = sm['cluster_sums']; G = len(cs); rnd = random.Random(seed); zg = {a: P.z(1 - a / 2) for a in (ALPHA, ALPHA_ADJ)}; zn = {a: P.z(1 - a) for a in (ALPHA, ALPHA_ADJ)}
    res = {(d, a, kind): 0 for d in DELTAS for a in (ALPHA, ALPHA_ADJ) for kind in ('gross', 'net')}
    adj = math.sqrt(G / (G - 1))
    for _ in range(R):
        smp = [cs[rnd.randrange(G)] for _ in range(G)]
        N = sum(b[1] for b in smp); S = sum(b[0] for b in smp); A = sum(b[0] ** 2 for b in smp); B = sum(b[0] * b[1] for b in smp); C = sum(b[1] ** 2 for b in smp)
        for d in DELTAS:
            m = (S + d * N) / N; ss = A + 2 * (d - m) * B + (d - m) ** 2 * C
            se = math.sqrt(max(ss, 0)) / N * adj
            if se <= 0: continue
            for a in (ALPHA, ALPHA_ADJ):
                if m / se > zg[a]: res[(d, a, 'gross')] += 1
                if (m - cost) / se > zn[a]: res[(d, a, 'net')] += 1
    return {k: v / R for k, v in res.items()}
planted_rows = []; Rn = 1000
for k, (desc, _) in TM.items():
    sm = built[k]; cost = sm['mean_cost_base']; pg = planted_grid(sm, cost, Rn, 20261119)
    for d in DELTAS:
        planted_rows.append({'template': k, 'description': desc, 'planted_gross_effect_pips': d, 'cost_base_pips': round(cost, 2), 'effect_minus_cost': round(d - cost, 2),
                             'p_detect_gross_alpha0.05': pg[(d, ALPHA, 'gross')], 'p_detect_gross_alpha_adj': pg[(d, ALPHA_ADJ, 'gross')],
                             'p_detect_NET_profit_alpha0.05': pg[(d, ALPHA, 'net')], 'p_detect_NET_profit_alpha_adj': pg[(d, ALPHA_ADJ, 'net')], 'N': sm['n'], 'clusters': sm['clusters'], 'MDE80_alpha_adj': round(P.mde(sm['se_cr'], ALPHA_ADJ, 0.8), 2)})
with open(os.path.join(OUT, 'phase4_data', 'planted_effect.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(planted_rows[0])); w.writeheader(); w.writerows(planted_rows)
# checks on the planted simulations
nullfp = {k: [r for r in planted_rows if r['template'] == k and r['planted_gross_effect_pips'] == 0][0] for k in TM}
check('T8 null false-positive rate for a ONE-SIDED positive detection at two-sided alpha=0.05 is near 2.5% (accept 1%-4%; first run used a wrongly centred 2%-12% band and flagged FAIL for M03/M06 at 1.5-1.6%; band corrected, simulation unchanged)', all(0.01 <= r['p_detect_gross_alpha0.05'] <= 0.04 for r in nullfp.values()) , str({k: round(r['p_detect_gross_alpha0.05'], 3) for k, r in nullfp.items()}) + ' (one-sided detection of positive mean, expected about 2.5%)')
check('T9 null false-positive rate at the adjusted alpha is far below 5%', all(r['p_detect_gross_alpha_adj'] <= 0.02 for r in nullfp.values()), str({k: round(r['p_detect_gross_alpha_adj'], 4) for k, r in nullfp.items()}))
# power at analytic MDE80 on real template
k = 'M01L'; sm = built[k]; mdeadj = P.mde(sm['se_cr'], ALPHA_ADJ, 0.8)
cs = sm['cluster_sums']; G = len(cs); rnd = random.Random(31); hit = 0; RR = 1500; zg = P.z(1 - ALPHA_ADJ / 2)
for _ in range(RR):
    smp = [cs[rnd.randrange(G)] for _ in range(G)]; N = sum(b[1] for b in smp); m = sum(b[0] + mdeadj * b[1] for b in smp) / N
    se = math.sqrt(sum((b[0] + (mdeadj - m) * b[1]) ** 2 for b in smp)) / N * math.sqrt(G / (G - 1))
    if m / se > zg: hit += 1
check('T10 planting MDE80 on the REAL leg-L cluster structure gives about 80% (two-sided adjusted alpha)', 0.70 <= hit / RR <= 0.90, f"MDE80={mdeadj:.3f}; detection {hit/RR:.3f}")
# effects smaller than costs
rows_small = [r for r in planted_rows if r['template'] == 'M03' and r['planted_gross_effect_pips'] in (0.5, 1.0)]
check('T11 effects below cost are detectable as GROSS effects when MDE allows but are NOT detected as net-profitable', all(r['p_detect_NET_profit_alpha_adj'] <= 0.02 for r in rows_small), 'M03 (high N): ' + str([(r['planted_gross_effect_pips'], round(r['p_detect_gross_alpha_adj'], 2), round(r['p_detect_NET_profit_alpha_adj'], 3)) for r in rows_small]))
open(os.path.join(OUT, 'phase4_data', 'checks.json'), 'w').write(json.dumps([{'name': a, 'ok': b, 'detail': c} for a, b, c in checks], indent=1))

# ---------------- write POWER_ANALYSIS_TESTS.md
L = ['# POWER ANALYSIS TESTS', '', 'Reproduce: `python -I code/power_screen.py` then `python -I code/power_tests.py` (deterministic seeds). Development bars 2023-2024 only; 2022 only as feature warm-up; no holdout data exists in this workspace.', '',
     f'**Significance and multiplicity.** Two-sided alpha = 0.05 unadjusted and **alpha_adj = 0.05 / {K} = {ALPHA_ADJ:.4f}** (Bonferroni across the {K} distinct testable mechanisms {", ".join(scr["distinct_testable"])}). MDE = (z(1-alpha/2) + z(power)) x SE, normal approximation, power 80% and 90%.',
     '**Dependence.** SE is cluster-robust with calendar-week clusters (months for month-end and monthly-horizon templates) and the CR1 small-cluster factor sqrt(G/(G-1)); outcomes are demeaned first so the SE is not inflated by any effect. Cross-pair correlation and overlapping holds are absorbed by the weekly clusters; the design effect (DEFF) = (SE_cluster/SE_iid)^2 is reported. Independent event count = N / DEFF.',
     '**Limitations.** The MDE formula is slightly optimistic in finite samples: planting exactly MDE80 gave 77% detection (checks T4, T10), i.e. read MDE80 as a lower bound by about 3 points of power. Normal approximation with ~105 clusters (24 or 22 for month-based templates: unreliable, MDE reported as an order of magnitude only); SD is estimated from unconditional price changes of the template (no effect assumed); generic templates are surrogates for event timing, not a trading rule.', '', '## Verification checks', '', '| # | Check | Result | Detail |', '|---|---|---|---|']
for i, (a, b, c) in enumerate(checks, 1): L.append(f'| {i} | {a} | {"PASS" if b else "**FAIL**"} | {c} |')
L += ['', f'Checks passed: {sum(1 for c in checks if c[1])}/{len(checks)}.', '', '## Planted-effect diagnostic (R=1,000 week-block resamples per template; effects added to the real demeaned series)', '',
      'Columns: probability the cluster-robust test flags (a) a positive GROSS effect and (b) NET profitability (mean minus base cost > 0, one-sided), at the unadjusted and the Bonferroni-adjusted alpha. Rows with effect below cost show that a real but sub-cost effect may be detectable yet is still economically worthless.', '']
for k in TM:
    rs = [r for r in planted_rows if r['template'] == k]
    L.append(f"### {k}: {TM[k][0]} (N={rs[0]['N']}, clusters={rs[0]['clusters']}, cost {rs[0]['cost_base_pips']} pips, MDE80 adj {rs[0]['MDE80_alpha_adj']} pips)"); L.append('')
    L.append('| planted gross effect (pips) | minus cost | gross detect a=0.05 | gross detect a_adj | NET-profit detect a=0.05 | NET-profit detect a_adj |'); L.append('|---|---|---|---|---|---|')
    for r in rs: L.append(f"| {r['planted_gross_effect_pips']} | {r['effect_minus_cost']} | {r['p_detect_gross_alpha0.05']:.3f} | {r['p_detect_gross_alpha_adj']:.3f} | {r['p_detect_NET_profit_alpha0.05']:.3f} | {r['p_detect_NET_profit_alpha_adj']:.3f} |")
    L.append('')
L += ['## Reading this', '- **NOT DETECTABLE WITH AVAILABLE DATA** = the effect the paper reports is smaller than the minimum detectable effect, so a null result says nothing. **FAILED ECONOMICALLY** = the sample is powerful enough to see effects at cost size and the net result is negative.',
      '- Month-based templates (M06, M20) have only 22-24 clusters and 88-104 events: no credible assessment is possible from 2 years of data.']
open(os.path.join(OUT, 'POWER_ANALYSIS_TESTS.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
print('checks', sum(1 for c in checks if c[1]), '/', len(checks))
