"""M59 frozen test runner.  Stage A:  python -I m59_test.py --power-only   (power on the demeaned series; no mean is printed)
Stage B: python -I m59_test.py   (full results, verdict, ledger).  Refuses to run if the spec or any data file differs from the frozen hashes."""
import os, sys, csv, json, hashlib, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m59_lib as L

SPEC = os.path.join(L.ROOT, 'M59_FROZEN_SPEC.md')
assert hashlib.sha256(open(SPEC, 'rb').read()).hexdigest() == open(os.path.join(L.ROOT, 'M59_FROZEN_SPEC.sha256')).read().split()[0], 'SPEC CHANGED'
spec_txt = open(SPEC, encoding='utf-8').read()
for p in ('EURUSD', 'GBPUSD', 'AUDUSD', 'NZDUSD'):
    for y in (2015, 2016, 2017):
        f = f'{p}_M15_{y}.csv'; h = hashlib.sha256(open(os.path.join(L.DATA, f), 'rb').read()).hexdigest()
        assert f'| {f} | {h} |' in spec_txt, 'DATA HASH MISMATCH ' + f
DATA = {p: L.load(p) for p in ('EURUSD', 'GBPUSD', 'AUDUSD', 'NZDUSD')}
PRIM = {}; DROPS = {}
for p in ('EURUSD', 'GBPUSD'):
    PRIM[p], DROPS[p] = L.pair_days(DATA[p], p)
pooled = PRIM['EURUSD'] + PRIM['GBPUSD']
REF = 1.96
def vw(rows, scen, which=('E', 'L')): return [(L.pd_value(r, scen, which), L.week(r['date'])) for r in rows]

if '--power-only' in sys.argv:
    mde80, G = L.calibrated_mde(vw(pooled, 'C14')); mde90, _ = L.calibrated_mde(vw(pooled, 'C14'), power=0.9)
    out = {'stage': 'A_power_before_mean', 'computed_utc': dt.datetime.utcnow().isoformat() + 'Z', 'pair_days': len(pooled), 'weeks': G,
           'pair_days_by_year': {y: sum(1 for r in pooled if r['date'].year == y) for y in (2015, 2016, 2017)},
           'drops': DROPS, 'calibrated_MDE80_net_pips_per_pair_day': mde80, 'calibrated_MDE90': mde90, 'reference_published_net': REF,
           'powered_for_reference': mde80 <= REF}
    json.dump(out, open(os.path.join(L.ROOT, 'm59_power_stageA.json'), 'w'), indent=1, default=str); print(json.dumps(out, indent=1, default=str)); sys.exit(0)

pw = json.load(open(os.path.join(L.ROOT, 'm59_power_stageA.json')))
def summ(rows, scen, which=('E', 'L')):
    v = vw(rows, scen, which); n = len(v)
    if n == 0: return {'n': 0}
    m = sum(x for x, _ in v) / n; ci = L.block_ci(v); se, G = L.cluster_se(v)
    return {'n': n, 'mean': m, 'ci95': ci[0.95], 'ci995': ci[0.995], 'se_cluster': se, 'weeks': G, 'share_positive': sum(1 for x, _ in v if x > 0) / n}
R = {'primary_C14': summ(pooled, 'C14'), 'stress': summ(pooled, 'STRESS'), 'C07': summ(pooled, 'C07'), 'gross': summ(pooled, 'GROSS')}
for y in (2015, 2016, 2017):
    R[f'C14_{y}'] = summ([r for r in pooled if r['date'].year == y], 'C14'); R[f'gross_{y}'] = summ([r for r in pooled if r['date'].year == y], 'GROSS')
for p in ('EURUSD', 'GBPUSD'):
    R[f'C14_{p}'] = summ(PRIM[p], 'C14'); R[f'gross_{p}'] = summ(PRIM[p], 'GROSS')
    for leg in ('E', 'L'): R[f'gross_{p}_leg{leg}'] = summ(PRIM[p], 'GROSS', (leg,)); R[f'C14_{p}_leg{leg}'] = summ(PRIM[p], 'C14', (leg,))
R['gross_pooled_legE'] = summ(pooled, 'GROSS', ('E',)); R['gross_pooled_legL'] = summ(pooled, 'GROSS', ('L',))
SEC = {}
for p in ('AUDUSD', 'NZDUSD'):
    rows, dr = L.pair_days(DATA[p], p, legs=('L',)); SEC[p] = rows; DROPS[p + '_legL'] = dr
    R[f'secondary_{p}_legL_gross'] = summ(rows, 'GROSS', ('L',)); R[f'secondary_{p}_legL_C14'] = summ(rows, 'C14', ('L',))
P = R['primary_C14']
crit = {'pooled_net_ci995_lower_gt_0': P['ci995'][0] > 0, 'net_mean_gt_0_each_year': all(R[f'C14_{y}']['mean'] > 0 for y in (2015, 2016, 2017)),
        'stress_net_mean_gt_0': R['stress']['mean'] > 0, 'at_least_200_pair_days_each_year': all(R[f'C14_{y}']['n'] >= 200 for y in (2015, 2016, 2017))}
crit['pooled_net_mean_gt_0'] = P['mean'] > 0
if all(crit.values()): verdict = 'PASS (development only)'
elif pw['calibrated_MDE80_net_pips_per_pair_day'] <= REF: verdict = 'REJECT'
else: verdict = 'INCONCLUSIVE (underpowered)'
out = {'verdict': verdict, 'criteria': crit, 'power_stageA': pw, 'results': R, 'drops': DROPS}
json.dump(out, open(os.path.join(L.ROOT, 'm59_results.json'), 'w'), indent=1, default=str)
with open(os.path.join(L.ROOT, 'M59_LEDGER.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['pair', 'server_date', 'leg', 'side', 'entry_server', 'entry_utc', 'entry_newyork', 'exit_server', 'exit_utc', 'exit_newyork', 'exit_late', 'entry_bid', 'exit_bid', 'gross_pips', 'cost_C14_pips', 'net_C14_pips', 'cost_stress_pips'])
    for r in pooled + SEC['AUDUSD'] + SEC['NZDUSD']:
        for k, lg in sorted(r['legs'].items()):
            eu = L.server_to_utc(lg['entry_t']); xu = L.server_to_utc(lg['exit_t'] + L.M15 if not lg['exit_late'] else lg['exit_t'])
            w.writerow([r['pair'], r['date'], k, lg['side'], lg['entry_t'], eu, L.utc_to_ny(eu), lg['exit_t'], xu, L.utc_to_ny(xu), lg['exit_late'], lg['px_in'], lg['px_out'],
                        round(lg['gross'], 2), round(L.leg_costs(lg, 'C14'), 2), round(lg['gross'] - L.leg_costs(lg, 'C14'), 2), round(L.leg_costs(lg, 'STRESS'), 2)])
print('VERDICT:', verdict); print(json.dumps(crit, indent=1))
for k in ('primary_C14', 'stress', 'C07', 'gross', 'C14_2015', 'C14_2016', 'C14_2017', 'gross_2015', 'gross_2016', 'gross_2017', 'C14_EURUSD', 'C14_GBPUSD', 'gross_pooled_legE', 'gross_pooled_legL',
          'gross_EURUSD_legE', 'gross_EURUSD_legL', 'gross_GBPUSD_legE', 'gross_GBPUSD_legL', 'secondary_AUDUSD_legL_gross', 'secondary_NZDUSD_legL_gross', 'secondary_AUDUSD_legL_C14', 'secondary_NZDUSD_legL_C14'):
    s = R[k]; print(f"{k:32s} n={s['n']:5d} mean={s['mean']:+.3f}  95% [{s['ci95'][0]:+.3f}, {s['ci95'][1]:+.3f}]  99.5% [{s['ci995'][0]:+.3f}, {s['ci995'][1]:+.3f}]")
print('drops', DROPS)
