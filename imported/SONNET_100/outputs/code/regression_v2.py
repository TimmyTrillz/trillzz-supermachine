"""Full-data regression: run the 20 frozen-per-strategy signal files (outputs/signals/Sxxx.csv, unchanged) through engine v1 and engine v2; report deltas.
Writes outputs/audit/engine_v2_regression.csv"""
import sys, os, csv, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import strategies1, engine, engine_v2
OUT = os.path.join(ROOT, 'outputs')
raw = {s: load(s) for s in SYMS}; ctx = strategies1.prep(raw)
rows = []; acct = {}
for sid in sorted(f[:-4] for f in os.listdir(os.path.join(OUT, 'signals')) if f.startswith('S') and f.endswith('.csv')):
    sigs = []
    for r in csv.DictReader(open(os.path.join(OUT, 'signals', sid + '.csv'))):
        sigs.append((r['symbol'], ctx[r['symbol']]['tindex'][r['signal_bar_open']], r['side'], float(r['stop_pips']), float(r['target_pips']), int(r['max_hold_bars'])))
    t1, s1 = engine.run_signals(ctx, sigs, 'base'); t2, s2 = engine_v2.run_signals(ctx, sigs, 'base')
    acct[sid] = t2
    row = {'strategy_id': sid, 'n_v1': len(t1), 'n_v2': len(t2)}
    for y in (2023, 2024):
        a = engine.stats(ctx, t1, year=y); b = engine_v2.stats(ctx, t2, year=y)
        row[f'usd_v1_{y}'] = round(a['usd'], 2); row[f'usd_v2_{y}'] = round(b['usd'], 2); row[f'delta_{y}'] = round(b['usd'] - a['usd'], 2)
    row['gap_open_fills_v2'] = sum(1 for t in t2 if 'gap_open_fill' in t['flags']); row['weekend_flats_v2'] = sum(1 for t in t2 if t['reason'] == 'weekend_flat')
    row['v1_gap_flats'] = sum(1 for t in t1 if t['reason'] == 'gap_flat'); row['sign_flip_either_year'] = any((row[f'usd_v1_{y}'] > 0) != (row[f'usd_v2_{y}'] > 0) for y in (2023, 2024))
    rows.append(row)
with open(os.path.join(OUT, 'audit', 'engine_v2_regression.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
a = engine_v2.account_stats(acct, daily_limit_usd=200, max_limit_usd=400)
json.dump(a, open(os.path.join(OUT, 'audit', 'engine_v2_account_all20.json'), 'w'), indent=1, default=str)
print(open(os.path.join(OUT, 'audit', 'engine_v2_regression.csv')).read()); print(a)
