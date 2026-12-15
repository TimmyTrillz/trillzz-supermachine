"""Generic MDE grid: events per year per pair x holding bars (4 pairs, random non-overlapping starts, week-cluster SE). -> phase4_data/power_grid.csv"""
import sys, os, csv, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import strategies1, power_lib as P
OUT = os.path.join(ROOT, 'outputs'); scr = json.load(open(os.path.join(OUT, 'phase4_data', 'screen.json')))
raw = {s: load(s) for s in SYMS}; ctx = strategies1.prep(raw); rows = []
for nb in (4, 24, 96):
    for per in (12, 25, 50, 100, 250, 500, 1000):
        sm = P.summarize_events(P.build_random(ctx, per, nb, SYMS, seed=40 + nb + per))
        rows.append({'hold_bars': nb, 'events_per_year_per_pair': per, 'N': sm['n'], 'clusters': sm['clusters'], 'n_effective': round(sm['n_eff']), 'sd_pips': round(sm['sd'], 1), 'cost_base_pips': round(sm['mean_cost_base'], 2),
                     'MDE80_alpha_adj': round(P.mde(sm['se_cr'], scr['alpha_adj'], .8), 2), 'MDE90_alpha_adj': round(P.mde(sm['se_cr'], scr['alpha_adj'], .9), 2), 'MDE80_alpha_0.05': round(P.mde(sm['se_cr'], .05, .8), 2)})
with open(os.path.join(OUT, 'phase4_data', 'power_grid.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for r in rows: print(r['hold_bars'], r['events_per_year_per_pair'], r['N'], r['MDE80_alpha_adj'], r['cost_base_pips'])
