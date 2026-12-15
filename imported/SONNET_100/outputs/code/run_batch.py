"""Usage: python -I run_batch.py <module> <batch_name> [cumulative_prior_trials]
Runs every pre-declared variant of every strategy in <module>.STRATS, logs ALL variants, selects ONE variant per strategy using 2023 only,
writes outputs/signals/Sxxx.csv for the selected variant, runs a truncation (look-ahead) audit, and saves outputs/batches/<batch>_results.json.
"""
import sys, os, csv, json, math, importlib, datetime as dt, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import engine
from engine import run_signals, stats

OUT = os.path.join(ROOT, 'outputs')
mod = importlib.import_module(sys.argv[1]); batch = sys.argv[2]
prior_trials = int(sys.argv[3]) if len(sys.argv) > 3 else 0
raw = {s: load(s) for s in SYMS}
ctx = mod.prep(raw)
total_trials = prior_trials + sum(len(g) for _, g in mod.STRATS.values())


def norm_p(t): return math.erfc(abs(t) / math.sqrt(2))


def write_signals(path, sid, sigs):
    with open(path, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['strategy_id', 'symbol', 'signal_bar_open', 'side', 'stop_pips', 'target_pips', 'max_hold_bars'])
        for (s, i, side, st, tg, h) in sorted(sigs, key=lambda x: (ctx[x[0]]['t'][x[1]], x[0])):
            w.writerow([sid, s, ctx[s]['t'][i], side, st, tg, h])


def sigkey(c, sigs, n_lim=None):
    return {(s, c[s]['t'][i], side, st, tg, h) for (s, i, side, st, tg, h) in sigs}


results = {}
ledger_rows = []
t0 = time.time()
for sid, (gen, grid) in mod.STRATS.items():
    variants = []
    for vi, p in enumerate(grid, 1):
        sigs = gen(ctx, p)
        res = {}
        for sc in ('base', 's15', 's20'):
            trades, skips = run_signals(ctx, sigs, sc)
            res[sc] = {'trades': trades, 'skips': skips}
        b = res['base']['trades']
        row = {'strategy_id': sid, 'variant': f'v{vi:02d}', 'params': json.dumps(p), 'n_signals': len(sigs),
               'n_trades_base': len(b), 'skips': json.dumps(res['base']['skips'])}
        for y in (2023, 2024):
            st = stats(ctx, b, year=y)
            row[f'n_{y}'] = st['n']; row[f'net_usd_{y}'] = round(st['usd'], 2); row[f'exp_pips_{y}'] = round(st['exp_pips'], 3)
            row[f'win_{y}'] = round(st['win'], 3); row[f'pf_{y}'] = round(min(st['pf'], 99), 3); row[f'maxdd_usd_{y}'] = round(st['maxdd_usd'], 2)
        sa = stats(ctx, b)
        row['t_all'] = round(sa['t'], 2); row['exp_pips_all'] = round(sa['exp_pips'], 3)
        row['net_usd_s15'] = round(stats(ctx, res['s15']['trades'])['usd'], 2); row['net_usd_s20'] = round(stats(ctx, res['s20']['trades'])['usd'], 2)
        row['_sigs'] = sigs; row['_res'] = res; row['_p'] = p; row['_vi'] = vi
        variants.append(row)
        write_signals(os.path.join(OUT, 'attempts', f'{sid}_v{vi:02d}_signals.csv'), sid, sigs)
    # selection uses 2023 ONLY: best expectancy among variants with >=60 trades in 2023; fallback best total 2023 $
    elig = [v for v in variants if v['n_2023'] >= 60]
    sel = max(elig, key=lambda v: v['exp_pips_2023']) if elig else max(variants, key=lambda v: v['net_usd_2023'])
    sel_rule = 'max 2023 base expectancy among variants with >=60 trades in 2023' if elig else 'fallback: max 2023 net USD (no variant had >=60 trades in 2023)'
    # decision
    b = sel['_res']['base']['trades']; sa = stats(ctx, b)
    p_adj = min(1.0, norm_p(sa['t']) * total_trials)
    reasons = []
    if sel['n_2023'] < 100 or sel['n_2024'] < 100: reasons.append(f"sample<100/yr (n2023={sel['n_2023']}, n2024={sel['n_2024']})")
    if sel['exp_pips_2023'] <= 0: reasons.append('2023 base expectancy<=0')
    if sel['exp_pips_2024'] <= 0: reasons.append('2024 base expectancy<=0')
    if sel['net_usd_s15'] <= 0: reasons.append('negative at 1.5x cost stress')
    if sa['t'] <= 0 or p_adj >= 0.05: reasons.append(f"not significant after multiple-test adj (t={sa['t']:.2f}, p_adj={p_adj:.3f}, trials={total_trials})")
    decision = 'REJECT: ' + '; '.join(reasons) if reasons else 'SURVIVES_DEV (candidate for frozen list; still needs referee)'
    # truncation (look-ahead) audit on the selected config
    gen_p = sel['_p']; audit = []
    for cut in (dt.datetime(2023, 7, 3, 12, 0), dt.datetime(2024, 4, 2, 12, 0)):
        c2 = mod.prep(raw, cut=cut)
        s2 = sigkey(c2, gen(c2, gen_p))
        full = {k for k in sigkey(ctx, sel['_sigs']) if dt.datetime.strptime(k[1], FMT) <= cut}
        audit.append({'cut': str(cut), 'n_trunc': len(s2), 'n_full_upto_cut': len(full), 'identical': s2 == full})
    write_signals(os.path.join(OUT, 'signals', f'{sid}.csv'), sid, sel['_sigs'])
    for v in variants:
        v['selected'] = (v is sel)
        ledger_rows.append({k: v[k] for k in v if not k.startswith('_')} | {'selection_rule': sel_rule if v is sel else '', 'decision': decision if v is sel else 'not selected (variant logged; selection by 2023 only)'})
    # detailed stats for the selected variant
    det = {'params': gen_p, 'variant': sel['variant'], 'decision': decision, 'p_adj': p_adj, 'audit': audit, 'total_trials': total_trials, 'by_year': {}, 'by_sym': {}, 'by_q2024': {}, 'scen': {}}
    for y in (2023, 2024): det['by_year'][y] = stats(ctx, b, year=y)
    for s in SYMS:
        det['by_sym'][s] = {y: stats(ctx, b, year=y, sym=s) for y in (2023, 2024)}
    for q in (1, 2, 3, 4): det['by_q2024'][q] = stats(ctx, b, year=2024, quarter=q)
    for sc in ('base', 's15', 's20'):
        det['scen'][sc] = {y: stats(ctx, sel['_res'][sc]['trades'], year=y) for y in (2023, 2024)}
    det['reasons_count'] = {}
    for t in b: det['reasons_count'][t['reason']] = det['reasons_count'].get(t['reason'], 0) + 1
    det['skips'] = sel['_res']['base']['skips']
    results[sid] = det
    with open(os.path.join(OUT, 'trades_' + sid + '_selected_base.csv'), 'w', newline='') as f:
        w = csv.writer(f); w.writerow(['sym', 'side', 'fill_time', 'exit_time', 'entry', 'exit', 'reason', 'pips_net', 'usd_net'])
        for t in b: w.writerow([t['sym'], t['side'], t['fill_time'], t['exit_time'], round(t['entry'], 5), round(t['exit'], 5), t['reason'], round(t['pips'], 3), round(t['usd'], 4)])
    print(sid, sel['variant'], 'n23/24', sel['n_2023'], sel['n_2024'], 'exp', sel['exp_pips_2023'], sel['exp_pips_2024'], 'audit', [a['identical'] for a in audit], f'{time.time()-t0:.0f}s', flush=True)

# ledger (append for batch; rewrite all batches by concatenation in report step)
keys = sorted({k for r in ledger_rows for k in r}, key=lambda k: (k not in ('strategy_id', 'variant', 'params', 'selected'), k))
with open(os.path.join(OUT, 'batches', f'{batch}_ledger.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(ledger_rows)
# benchmarks: passive buy-and-hold 0.01 lot, price change only
bench = {}
for s in SYMS:
    d = ctx[s]
    bench[s] = {}
    for y in (2023, 2024):
        idx = [i for i in range(d['n']) if d['dt'][i].year == y]
        bench[s][y] = round((d['c'][idx[-1]] - d['o'][idx[0]]) / PIP * 0.10, 2)
json.dump({'results': results, 'bench_buyhold_usd': bench}, open(os.path.join(OUT, 'batches', f'{batch}_results.json'), 'w'), indent=1, default=str)
print('done', f'{time.time()-t0:.0f}s')
