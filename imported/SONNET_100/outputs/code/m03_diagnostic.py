"""M03 round-number event study - DIAGNOSTIC ONLY. Implements exactly the analyses listed in M03_FROZEN_REGISTER.md (hash-guarded).
Writes M03_EVENT_RESULTS.csv, phase5_data/m03_events_primary.csv, phase5_data/m03_dash.json.  Run: python -I m03_diagnostic.py"""
import sys, os, csv, json, math, random, hashlib, statistics, datetime as dt
from operator import itemgetter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import strategies1, m03_lib as M

OUT = os.path.join(ROOT, 'outputs'); os.makedirs(os.path.join(OUT, 'phase5_data'), exist_ok=True)
reg = hashlib.sha256(open(os.path.join(OUT, 'M03_FROZEN_REGISTER.md'), 'rb').read()).hexdigest()
assert reg == open(os.path.join(OUT, 'M03_FROZEN_REGISTER.sha256')).read().split()[0], 'M03 register changed after freezing!'
raw = {s: load(s) for s in SYMS}; ctx = strategies1.prep(raw)
B = 4000; SEED = 20261120; ALPHA_ADJ = 0.005
CONTROL_OFFSETS = (14, 26, 39)

def pooled(offsets, only_class, tol=1.0, hours=(16, 23), spacing=50, hold=8, nonoverlap=True, gaps=False, rel_tol=False):
    ev = []; sk = {'overlap': 0, 'window_gap': 0, 'ambiguous_prior': 0}
    for s in SYMS:
        t = (0.0001 * statistics.mean(ctx[s]['c'][i] for i in range(ctx[s]['start'], ctx[s]['n'])) / PIP) if rel_tol else tol   # 0.01% of price, in pips
        for off in offsets:
            e, k = M.find_events(ctx, s, off, t, hours, spacing, hold, nonoverlap, include_gap_windows=gaps, only_class=only_class)
            ev += e
            for kk in sk: sk[kk] += k[kk]
    M.add_outcomes(ctx, ev, hold); ev = [e for e in ev if e.get('gross') is not None]
    return ev, sk

def clusters(ev, key):
    c = {}
    for e in ev: b = c.setdefault(e['week'], [0.0, 0]); b[0] += e[key]; b[1] += 1
    return c

def boot_stats(rnd_ev, ctl_ev, ctl_weight_mode='pooled'):
    """block bootstrap over calendar weeks. Returns dict of (lo95,hi95,lo995,hi995) for round net mean, round gross mean, control gross mean, excess gross (round - control)."""
    weeks = sorted(set(e['week'] for e in rnd_ev) | set(e['week'] for e in ctl_ev)); idx = {w: i for i, w in enumerate(weeks)}; G = len(weeks)
    arr = {k: [0.0] * G for k in ('rn', 'rg', 'rc', 'cg', 'cc')}
    for e in rnd_ev: j = idx[e['week']]; arr['rn'][j] += e['net']; arr['rg'][j] += e['gross']; arr['rc'][j] += 1
    for e in ctl_ev: j = idx[e['week']]; arr['cg'][j] += e['gross']; arr['cc'][j] += 1
    rnd = random.Random(SEED); res = {'net': [], 'gross': [], 'cgross': [], 'excess': []}
    g = [itemgetter(*range(G))] if False else None
    for _ in range(B):
        ix = [rnd.randrange(G) for _ in range(G)]; pick = itemgetter(*ix)
        rc = sum(pick(arr['rc'])); cc = sum(pick(arr['cc']))
        if rc == 0: continue
        rg = sum(pick(arr['rg'])) / rc; res['gross'].append(rg); res['net'].append(sum(pick(arr['rn'])) / rc)
        if cc: cg = sum(pick(arr['cg'])) / cc; res['cgross'].append(cg); res['excess'].append(rg - cg)
    out = {}
    for k, v in res.items():
        v.sort(); n = len(v)
        out[k] = (v[int(0.025 * n)], v[int(0.975 * n) - 1], v[int(0.0025 * n)], v[int(0.9975 * n) - 1]) if n > 50 else (float('nan'),) * 4
    return out

def mean(x): return sum(x) / len(x) if x else float('nan')

def analyze(aid, tier, cls, label, rnd_ev, ctl_ev, note='', extra=None):
    r = {'analysis_id': aid, 'tier': tier, 'event_class': cls, 'subset': label, 'n_round': len(rnd_ev), 'n_control': len(ctl_ev), 'note': note}
    if len(rnd_ev) < 20:
        r['note'] = (note + ' too few events').strip(); return r
    r['n_round_2023'] = sum(1 for e in rnd_ev if e['year'] == 2023); r['n_round_2024'] = sum(1 for e in rnd_ev if e['year'] == 2024)
    r['gross_mean'] = mean([e['gross'] for e in rnd_ev]); r['cost_base_mean'] = mean([e['cb'] for e in rnd_ev]); r['net_mean'] = r['gross_mean'] - r['cost_base_mean']
    r['net_stress_mean'] = mean([e['net_s'] for e in rnd_ev]); r['net_2023'] = mean([e['net'] for e in rnd_ev if e['year'] == 2023]) if r['n_round_2023'] else ''; r['net_2024'] = mean([e['net'] for e in rnd_ev if e['year'] == 2024]) if r['n_round_2024'] else ''
    r['gross_2023'] = mean([e['gross'] for e in rnd_ev if e['year'] == 2023]) if r['n_round_2023'] else ''; r['gross_2024'] = mean([e['gross'] for e in rnd_ev if e['year'] == 2024]) if r['n_round_2024'] else ''
    r['share_net_positive'] = mean([1.0 if e['net'] > 0 else 0.0 for e in rnd_ev])
    ys = [e['gross'] for e in rnd_ev]; m = mean(ys); sd = statistics.pstdev(ys) if len(ys) > 1 else float('nan'); r['sd_gross'] = sd
    cl = clusters([{'week': e['week'], 'd': e['gross'] - m} for e in rnd_ev], 'd'); Gc = len(cl)
    se_cr = math.sqrt(sum(b[0] ** 2 for b in cl.values())) / len(ys) * math.sqrt(Gc / (Gc - 1)); se_iid = sd / math.sqrt(len(ys))
    r['clusters_weeks'] = Gc; r['se_cluster'] = se_cr; r['design_effect'] = (se_cr / se_iid) ** 2; r['n_effective_independent'] = min(len(ys), len(ys) / r['design_effect'])  # capped at N: DEFF<1 means no evidence of positive dependence
    if ctl_ev:
        r['control_gross_mean'] = mean([e['gross'] for e in ctl_ev]); r['control_net_mean'] = mean([e['net'] for e in ctl_ev]); r['excess_gross'] = r['gross_mean'] - r['control_gross_mean']
    bs = boot_stats(rnd_ev, ctl_ev)
    for nm, key in (('net', 'net'), ('gross', 'gross'), ('excess', 'excess')):
        lo95, hi95, lo995, hi995 = bs[key]; r[f'{nm}_ci95_lo'] = lo95; r[f'{nm}_ci95_hi'] = hi95; r[f'{nm}_ci995_lo'] = lo995; r[f'{nm}_ci995_hi'] = hi995
    if tier == 'PRIMARY':
        P1 = r['net_mean'] > 0 and r['net_ci995_lo'] > 0 and r['net_2023'] > 0 and r['net_2024'] > 0 and r['n_round_2023'] >= 100 and r['n_round_2024'] >= 100
        P2 = ctl_ev != [] and r['excess_gross'] > 0 and r['excess_ci995_lo'] > 0
        r['P1_net_positive_all_criteria'] = P1; r['P2_excess_over_control'] = P2
    if extra: r.update(extra)
    return r

RES = []; DASH = {}
# ======================================================================= PRIMARY + SECONDARY (frozen)
prim_r, sk_r = pooled((0,), 'TOUCH'); prim_c, sk_c = pooled(CONTROL_OFFSETS, 'TOUCH')
# control events: each of 3 grids contributes events; pooled mean over events; bootstrap weights = events
r = analyze('P0', 'PRIMARY', 'TOUCH (fade)', 'NY hours 16-22:45 broker, tol 1 pip, 8-bar hold, 4 pairs pooled', prim_r, prim_c, f"skipped(round): {sk_r}; control events pooled over offsets 14/26/39 ({len(prim_c)} events)")
RES.append(r); print('PRIMARY', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items() if k in ('n_round', 'gross_mean', 'cost_base_mean', 'net_mean', 'net_2023', 'net_2024', 'net_ci995_lo', 'net_ci995_hi', 'excess_gross', 'excess_ci995_lo', 'excess_ci995_hi', 'control_gross_mean', 'P1_net_positive_all_criteria', 'P2_excess_over_control')}, flush=True)
# per-pair and per-year, per approach, for the primary (descriptive; part of 'Splits by pair and by year' in the register's exploratory list)
for cls, dr in (('BREAK', 'continuation'), ('FAILED_BREAK', 'fade of the break (toward approach side)')):
    er, _ = pooled((0,), cls); ec, _ = pooled(CONTROL_OFFSETS, cls)
    RES.append(analyze('S_' + cls, 'SECONDARY_DESCRIPTIVE', f'{cls} ({dr})', 'NY hours, tol 1 pip, 8-bar hold, 4 pairs pooled', er, ec, 'pre-assigned direction; descriptive only'))
# ======================================================================= EXPLORATORY (all listed in the register)
def ex(aid, label, er, ec, cls='TOUCH (fade)', note=''): RES.append(analyze(aid, 'EXPLORATORY', cls, label, er, ec, note))
# 1 sessions (all-hours event sets then bucketed by signal-bar broker hour)
all_r, _ = pooled((0,), 'TOUCH', hours=None); all_c, _ = pooled(CONTROL_OFFSETS, 'TOUCH', hours=None)
ex('E1_all', 'all hours pooled', all_r, all_c)
for nm, (h0, h1) in {'00-07 Asia': (0, 8), '08-14 Europe': (8, 15), '15-18 overlap': (15, 19), '19-23 late': (19, 24)}.items():
    ex('E1_' + nm.split()[0], 'session ' + nm, [e for e in all_r if h0 <= e['hour'] < h1], [e for e in all_c if h0 <= e['hour'] < h1])
# 2 volatility terciles (96-bar mean range at signal time; thresholds from PRIMARY round events)
def vol(e): d = ctx[e['sym']]; return d['atr96'][e['i']] if d['atr96'][e['i']] is not None else float('nan')
vs = sorted(vol(e) for e in prim_r if not math.isnan(vol(e))); t1, t2 = vs[len(vs) // 3], vs[2 * len(vs) // 3]
for nm, lo, hi in (('low', -1, t1), ('mid', t1, t2), ('high', t2, 1e9)):
    ex('E2_vol_' + nm, f'volatility tercile {nm} (96-bar mean range {lo if lo>0 else 0:.1f}-{hi if hi<1e8 else 99:.1f} pips)', [e for e in prim_r if lo <= vol(e) < hi], [e for e in prim_c if lo <= vol(e) < hi])
# 3 price precision
for tol in (0.5, 2.0):
    er, _ = pooled((0,), 'TOUCH', tol=tol); ec, _ = pooled(CONTROL_OFFSETS, 'TOUCH', tol=tol); ex(f'E3_tol{tol}', f'tolerance {tol} pip', er, ec)
er, _ = pooled((0,), 'TOUCH', rel_tol=True); ec, _ = pooled(CONTROL_OFFSETS, 'TOUCH', rel_tol=True); ex('E3_reltol', 'Osler-style relative tolerance 0.01% of price (about 0.6-1.3 pips)', er, ec)
er, _ = pooled((0,), 'TOUCH', spacing=100); ec, _ = pooled(tuple(o for o in (14, 26, 39)), 'TOUCH', spacing=100); ex('E3_lvl00', 'level class "00" only (spacing 100 pips)', er, ec, note='control = offsets 14/26/39 on a 100-pip grid')
er, _ = pooled((50,), 'TOUCH', spacing=100); ex('E3_lvl50', 'level class "50" only (spacing 100 pips, offset 50)', er, ec, note='same 100-pip-grid control')
# 4 gap treatment
er, _ = pooled((0,), 'TOUCH', gaps=True); ec, _ = pooled(CONTROL_OFFSETS, 'TOUCH', gaps=True); ex('E4_gapwin', 'windows containing gaps included (raw prices)', er, ec)
er, _ = pooled((0,), 'GAP_THROUGH'); ec, _ = pooled(CONTROL_OFFSETS, 'GAP_THROUGH'); ex('E4_gapthru', 'GAP_THROUGH class (whole bar beyond level), continuation direction', er, ec, cls='GAP_THROUGH (continuation)')
# 5 overlap
er, _ = pooled((0,), 'TOUCH', nonoverlap=False); ec, _ = pooled(CONTROL_OFFSETS, 'TOUCH', nonoverlap=False); ex('E5_overlap', 'overlapping holds allowed (not independent; events clustered)', er, ec)
# 6 splits
for s in SYMS: ex('E6_' + s, 'pair ' + s, [e for e in prim_r if e['sym'] == s], [e for e in prim_c if e['sym'] == s])
for y in (2023, 2024): ex(f'E6_{y}', f'year {y}', [e for e in prim_r if e['year'] == y], [e for e in prim_c if e['year'] == y])
for ap in ('up', 'down'): ex('E6_' + ap, 'approach ' + ('from below (resistance, SELL)' if ap == 'up' else 'from above (support, BUY)'), [e for e in prim_r if e['approach'] == ap], [e for e in prim_c if e['approach'] == ap])
# 7 phase-4 template continuity (N and SD only; no direction)
sj = json.load(open(os.path.join(OUT, 'phase4_data', 'screen.json')))['templates']['M03']
RES.append({'analysis_id': 'E7_phase4', 'tier': 'EXPLORATORY', 'event_class': 'all touches, no direction', 'subset': 'phase-4 screening template (all hours, any class, 8-bar)', 'n_round': sj['n'], 'sd_gross': sj['sd'], 'se_cluster': sj['se_cr'], 'clusters_weeks': sj['clusters'],
            'n_effective_independent': sj['n_eff'], 'note': 'continuity with POWER_SCREEN.csv: N, SD and SE only; no return statistic'})
# ======================================================================= write
keys = []
for r in RES:
    for k in r:
        if k not in keys: keys.append(k)
with open(os.path.join(OUT, 'M03_EVENT_RESULTS.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader()
    for r in RES: w.writerow({k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items()})
with open(os.path.join(OUT, 'phase5_data', 'm03_events_primary.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['group', 'sym', 'time', 'approach', 'level_pips', 'offset', 'side', 'gross', 'cost_base', 'net', 'year', 'week'])
    for grp, evs in (('round', prim_r), ('control', prim_c)):
        for e in evs: w.writerow([grp, e['sym'], e['time'], e['approach'], e['level_pips'], e['offset'], e['side'], round(e['gross'], 4), round(e['cb'], 4), round(e['net'], 4), e['year'], e['week']])
# dashboard data
def hist(vals, lo, hi, nb):
    h = [0] * nb
    for v in vals: h[min(nb - 1, max(0, int((v - lo) / (hi - lo) * nb)))] += 1
    return h
DASH['hist_round'] = hist([e['net'] for e in prim_r], -40, 40, 40); DASH['hist_control'] = hist([e['net'] for e in prim_c], -40, 40, 40)
ordr = sorted(prim_r, key=lambda e: e['time']); cum = 0; curve = []
for k, e in enumerate(ordr, 1): cum += e['net']; curve.append(round(cum / k, 3) if k % 20 == 0 or k == len(ordr) else None)
DASH['running_mean_net'] = [(k + 1, v) for k, v in enumerate(curve) if v is not None]
DASH['rows'] = [{k: v for k, v in r.items()} for r in RES]
json.dump(DASH, open(os.path.join(OUT, 'phase5_data', 'm03_dash.json'), 'w'), default=str)
print('rows', len(RES))
for r in RES: print(r['analysis_id'], r['n_round'], round(r.get('gross_mean', float('nan')), 3) if r.get('gross_mean') != None else None, round(r.get('net_mean', float('nan')), 3) if r.get('net_mean') != None else None, '| excess', round(r.get('excess_gross', float('nan')), 3) if r.get('excess_gross') != None else None)
