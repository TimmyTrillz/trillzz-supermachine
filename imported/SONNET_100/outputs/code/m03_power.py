"""Corrected (simulation-calibrated) minimum detectable effect. Run: python -I m03_power.py -> phase5_data/power_corrected.csv, phase5_data/m03_power.json
Why the phase-4 formula MDE gave ~77% instead of 80% detection: it assumes the standard error is KNOWN and uses a normal critical value; in the real test the cluster-robust SE is ESTIMATED from ~105 weekly clusters (noisy, correlated with the estimated mean)
and the proper reference is t(G-1). The calibrated MDE finds, by bisection on week-block resamples of the real series, the planted effect at which the SAME test (t critical value, alpha_adj) detects with probability 80% / 90%."""
import sys, os, csv, json, math, random
from operator import itemgetter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import strategies1, power_lib as P

OUT = os.path.join(ROOT, 'outputs'); ALPHA = 0.05; ALPHA_ADJ = 0.005
raw = {s: load(s) for s in SYMS}; ctx = strategies1.prep(raw)

def tq(p, nu):
    """Student-t quantile via Cornish-Fisher expansion (accurate to ~1e-3 for nu >= 20)"""
    z = P.z(p)
    return z + (z ** 3 + z) / (4 * nu) + (5 * z ** 5 + 16 * z ** 3 + 3 * z) / (96 * nu ** 2) + (3 * z ** 7 + 19 * z ** 5 + 17 * z ** 3 - 15 * z) / (384 * nu ** 3)

def one_sample_resamples(cs, R, seed):
    G = len(cs); rnd = random.Random(seed); S_ = [b[0] for b in cs]; n_ = [b[1] for b in cs]; SS = [b[0] * b[0] for b in cs]; Sn = [b[0] * b[1] for b in cs]; nn = [b[1] * b[1] for b in cs]
    out = []
    for _ in range(R):
        pick = itemgetter(*[rnd.randrange(G) for _ in range(G)])
        out.append((sum(pick(n_)), sum(pick(S_)), sum(pick(SS)), sum(pick(Sn)), sum(pick(nn))))
    return out

def detect_rate(rs, G, delta, alpha, crit='t'):
    nu = G - 1; c = tq(1 - alpha / 2, nu) if crit == 't' else P.z(1 - alpha / 2); adj = math.sqrt(G / (G - 1)); hit = 0
    for (N, S, A, B, C) in rs:
        m = (S + delta * N) / N; ss = A + 2 * (delta - m) * B + (delta - m) ** 2 * C
        se = math.sqrt(max(ss, 0)) / N * adj
        if se > 0 and m / se > c: hit += 1
    return hit / len(rs)

def calibrate(rs, G, alpha, power, hi):
    lo_, hi_ = 0.0, hi
    while detect_rate(rs, G, hi_, alpha) < power: hi_ *= 1.5
    for _ in range(25):
        mid = (lo_ + hi_) / 2
        if detect_rate(rs, G, mid, alpha) < power: lo_ = mid
        else: hi_ = mid
    return (lo_ + hi_) / 2

# ----------------------------------------------------------------- phase-4 templates (same definitions as power_screen.py)
TEMPL = {
 'M01L': lambda: P.build_daily(ctx, 72, 24, SYMS, side='BUY'), 'M01E': lambda: P.build_daily(ctx, 36, 25, ['EURUSD', 'GBPUSD'], side='SELL'), 'M02': lambda: P.build_daily(ctx, 0, 16, ['AUDUSD', 'NZDUSD'], side='SELL'),
 'M03': lambda: P.build_round_numbers(ctx, 8, SYMS), 'M04': lambda: P.build_daily(ctx, 1, 24, SYMS), 'M05': lambda: P.build_rv(ctx, 120, 24),
 'M06': lambda: P.build_daily(ctx, 72, 24, SYMS, kind='month', month_end=True, side='BUY'), 'M17': lambda: P.build_hourly_all(ctx, 4, SYMS),
 'M18': lambda: P.build_random(ctx, 137, 4, SYMS, seed=11), 'M19': lambda: P.build_random(ctx, 217, 8, SYMS, seed=12), 'M20': lambda: P.build_monthly_horizon(ctx, SYMS),
 'G250x16': lambda: P.build_random(ctx, 250, 16, SYMS, seed=21), 'G250x8': lambda: P.build_random(ctx, 250, 8, SYMS, seed=22), 'G100x8': lambda: P.build_random(ctx, 100, 8, SYMS, seed=23),
 'G300x24': lambda: P.build_random(ctx, 300, 24, SYMS, seed=24), 'G500x4': lambda: P.build_random(ctx, 500, 4, SYMS, seed=25), 'G200x8': lambda: P.build_random(ctx, 200, 8, SYMS, seed=26),
}
# M03 PRIMARY (frozen design) as a template: demeaned gross series of primary round TOUCH events
import m03_lib as M
prim = []
for s in SYMS:
    e, _ = M.find_events(ctx, s, 0, 1.0, (16, 23), 50, 8, True, only_class='TOUCH'); prim += e
M.add_outcomes(ctx, prim, 8)
TEMPL['M03_PRIMARY'] = lambda: [{'cl': e['week'], 'year': e['year'], 'y': e['gross'], 'cb': e['cb'], 'cs': e['cs']} for e in prim]

rows = []; R = 4000
for k, fn in TEMPL.items():
    sm = P.summarize_events(fn()); cs = sm['cluster_sums']; G = len(cs)
    rs = one_sample_resamples(cs, R, 777)
    f80 = P.mde(sm['se_cr'], ALPHA_ADJ, 0.8); f90 = P.mde(sm['se_cr'], ALPHA_ADJ, 0.9)
    c80 = calibrate(rs, G, ALPHA_ADJ, 0.8, f80); c90 = calibrate(rs, G, ALPHA_ADJ, 0.9, f90); c80_05 = calibrate(rs, G, ALPHA, 0.8, P.mde(sm['se_cr'], ALPHA, 0.8))
    rs2 = one_sample_resamples(cs, R, 4242)   # fresh resamples: out-of-calibration verification
    rows.append({'template': k, 'N': sm['n'], 'clusters': G, 'se_cluster': round(sm['se_cr'], 4), 'mean_cost_base': round(sm['mean_cost_base'], 3),
                 'formula_MDE80_adj': round(f80, 3), 'calibrated_MDE80_adj': round(c80, 3), 'ratio_cal_over_formula_80': round(c80 / f80, 3),
                 'formula_MDE90_adj': round(f90, 3), 'calibrated_MDE90_adj': round(c90, 3), 'calibrated_MDE80_alpha0.05': round(c80_05, 3),
                 'power_at_formula_MDE80_zcrit': round(detect_rate(rs2, G, f80, ALPHA_ADJ, 'z'), 3), 'power_at_formula_MDE80_tcrit': round(detect_rate(rs2, G, f80, ALPHA_ADJ, 't'), 3),
                 'power_at_calibrated_MDE80_fresh_resamples': round(detect_rate(rs2, G, c80, ALPHA_ADJ), 3), 'power_at_calibrated_MDE90_fresh_resamples': round(detect_rate(rs2, G, c90, ALPHA_ADJ), 3),
                 'cost_sized_effect_detectable_80': 'YES' if c80 <= sm['mean_cost_base'] else 'NO'})
    print(k, rows[-1]['formula_MDE80_adj'], rows[-1]['calibrated_MDE80_adj'], rows[-1]['power_at_formula_MDE80_zcrit'], rows[-1]['power_at_calibrated_MDE80_fresh_resamples'], flush=True)
with open(os.path.join(OUT, 'phase5_data', 'power_corrected.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# ----------------------------------------------------------------- M03 primary: power of the EXCESS-over-control test (difference of means) by the same calibration
ctl = []
for s in SYMS:
    for off in (14, 26, 39):
        e, _ = M.find_events(ctx, s, off, 1.0, (16, 23), 50, 8, True, only_class='TOUCH'); ctl += e
M.add_outcomes(ctx, ctl, 8)
weeks = sorted(set(e['week'] for e in prim) | set(e['week'] for e in ctl)); ix = {w: i for i, w in enumerate(weeks)}; G = len(weeks)
Sr = [0.0] * G; nr = [0.0] * G; Sc = [0.0] * G; nc = [0.0] * G
mr = sum(e['gross'] for e in prim) / len(prim); mc = sum(e['gross'] for e in ctl) / len(ctl)
for e in prim: Sr[ix[e['week']]] += e['gross'] - mr; nr[ix[e['week']]] += 1
for e in ctl: Sc[ix[e['week']]] += e['gross'] - mc; nc[ix[e['week']]] += 1   # demeaned: SE under no difference
comb = {'Sr2': [x * x for x in Sr], 'Srn': [a * b for a, b in zip(Sr, nr)], 'nr2': [x * x for x in nr], 'Sc2': [x * x for x in Sc], 'Scn': [a * b for a, b in zip(Sc, nc)], 'nc2': [x * x for x in nc],
        'SrSc': [a * b for a, b in zip(Sr, Sc)], 'Srnc': [a * b for a, b in zip(Sr, nc)], 'nrSc': [a * b for a, b in zip(nr, Sc)], 'nrnc': [a * b for a, b in zip(nr, nc)]}
rnd = random.Random(99); samples = []
for _ in range(R):
    pick = itemgetter(*[rnd.randrange(G) for _ in range(G)])
    samples.append({'Nr': sum(pick(nr)), 'Nc': sum(pick(nc)), 'Sr': sum(pick(Sr)), 'Sc': sum(pick(Sc)), **{k: sum(pick(v)) for k, v in comb.items()}})
def det_excess(delta, alpha):
    c = tq(1 - alpha / 2, G - 1); adj = math.sqrt(G / (G - 1)); hit = 0
    for s in samples:
        Nr, Nc = s['Nr'], s['Nc']
        if Nr == 0 or Nc == 0: continue
        m_r = (s['Sr'] + delta * Nr) / Nr; m_c = s['Sc'] / Nc; d_ = delta - m_r   # residual for round cluster: S_r + d_*n_r
        # u_b = (S_rb + d_ n_rb)/Nr - (S_cb - m_c n_cb)/Nc ; here S_c already demeaned so residual = S_cb
        a2 = s['Sr2'] + 2 * d_ * s['Srn'] + d_ ** 2 * s['nr2']; c2 = s['Sc2']; ac = s['SrSc'] + d_ * s['nrSc']
        var = (a2 / Nr ** 2 + c2 / Nc ** 2 - 2 * ac / (Nr * Nc)) * adj ** 2
        if var > 0 and (m_r - m_c) / math.sqrt(var) > c: hit += 1
    return hit / len(samples)
def cal_ex(alpha, power):
    hi_ = 1.0
    while det_excess(hi_, alpha) < power: hi_ *= 1.5
    lo_ = 0.0
    for _ in range(22):
        mid = (lo_ + hi_) / 2
        if det_excess(mid, alpha) < power: lo_ = mid
        else: hi_ = mid
    return (lo_ + hi_) / 2
prim_row = [r for r in rows if r['template'] == 'M03_PRIMARY'][0]
m03p = {'primary_mean_test': prim_row, 'excess_MDE80_adj': cal_ex(ALPHA_ADJ, 0.8), 'excess_MDE90_adj': cal_ex(ALPHA_ADJ, 0.9), 'n_round': len(prim), 'n_control': len(ctl), 'weeks': G}
m03p['excess_power_at_cal80_check'] = det_excess(m03p['excess_MDE80_adj'], ALPHA_ADJ)
json.dump(m03p, open(os.path.join(OUT, 'phase5_data', 'm03_power.json'), 'w'), indent=1, default=str)
print('M03 primary mean-test cal MDE80', prim_row['calibrated_MDE80_adj'], 'cost', prim_row['mean_cost_base'], '| excess MDE80', round(m03p['excess_MDE80_adj'], 3), 'check', m03p['excess_power_at_cal80_check'])
