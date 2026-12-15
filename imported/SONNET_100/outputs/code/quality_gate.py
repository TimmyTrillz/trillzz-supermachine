"""Quality-gate rebuild. READ-ONLY with respect to earlier results: it re-runs every variant of every strategy from source and writes NEW files:
COMPLETE_RESULTS.csv, DISTINCTNESS_AUDIT.csv, audit/pnl_correlation_matrix.csv, audit/FEASIBILITY.csv. Nothing in batches/, TRIAL_LEDGER.csv or signals/ is modified.
Run: python -I quality_gate.py   (about 2 minutes)"""
import sys, os, csv, json, math, glob, statistics
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import engine, strategies1, strategies2
from engine import run_signals, stats, USD_PER_PIP, START_BAL

OUT = os.path.join(ROOT, 'outputs'); os.makedirs(os.path.join(OUT, 'audit'), exist_ok=True)
raw = {s: load(s) for s in SYMS}
ctx = strategies1.prep(raw)
MODS = [strategies1, strategies2]
TOTAL_TRIALS = sum(len(g) for m in MODS for _, g in m.STRATS.values())

# ---- research/evidence classification (judgement; documented in RESEARCH_EVIDENCE.md)
EVID = {  # id: (cluster, sources, evidence_class, confidence)
 'S001': ('C1 daily trend', 'R02;R05', 'LITERATURE_DIFFERENT_HORIZON_AND_ASSET (monthly futures); contradicted by R05', 'LOW'),
 'S002': ('C5 intraday mean reversion', 'R11 (equities, analogy only)', 'HYPOTHESIS_WITH_WEAK_ANALOGY', 'LOW'),
 'S003': ('C6 fixing reversal', 'R03;R15;R14', 'FX_LITERATURE_INSTITUTIONAL_SCALE (abstract-level); closest to a sourced FX mechanism', 'LOW-MEDIUM'),
 'S004': ('C4 compression/breakout', 'R08 (volatility only)', 'GENERIC_INDICATOR; source supports vol clustering, not direction', 'LOW'),
 'S005': ('C4 compression/breakout', 'R01;R09 (volatility pattern only)', 'GENERIC_RETAIL_RULE; sources support session volatility, not breakout direction', 'LOW'),
 'S006': ('C10 cross-pair lead-lag', 'none', 'HYPOTHESIS_ONLY', 'LOW'),
 'S007': ('C8 vol shock', 'R08;R09 (volatility only)', 'HYPOTHESIS; direction unsupported (both directions logged)', 'LOW'),
 'S008': ('C9 time-of-day seasonality', 'R11 (equities)', 'ANALOGY_TO_EQUITY_FINDING; FX schedule-driven flow not shown', 'LOW'),
 'S009': ('C5 intraday mean reversion', 'none', 'HYPOTHESIS_ONLY', 'LOW'),
 'S010': ('C7 weekend open', 'none', 'HYPOTHESIS_ONLY', 'LOW'),
 'S011': ('C1 daily trend', 'R05 (contradicts)', 'GENERIC_INDICATOR (Donchian)', 'LOW'),
 'S012': ('C3 intraday trend persistence', 'R05 (contradicts)', 'GENERIC_INDICATOR', 'LOW'),
 'S013': ('C2 cross-pair momentum', 'R02;R06 (monthly horizon)', 'LITERATURE_DIFFERENT_HORIZON; only 4 pairs', 'LOW'),
 'S014': ('C2 cross-pair momentum', 'R06', 'LITERATURE_DIFFERENT_HORIZON; cross-section of 4 majors', 'LOW'),
 'S015': ('C3 intraday trend persistence', 'R05 (contradicts)', 'GENERIC_INDICATOR (EMA slope)', 'LOW'),
 'S016': ('C7 weekend open', 'none', 'HYPOTHESIS_ONLY', 'LOW'),
 'S017': ('C3 intraday trend persistence', 'R11 (describes short-run REVERSAL; contradicts)', 'GENERIC_INDICATOR', 'LOW'),
 'S018': ('C11 trend pullback', 'R05 (contradicts)', 'GENERIC_INDICATOR', 'LOW'),
 'S019': ('C4 compression/breakout', 'R08 (volatility only)', 'GENERIC_INDICATOR', 'LOW'),
 'S020': ('C4 compression/breakout', 'R05', 'GENERIC_INDICATOR', 'LOW'),
}
MECH = {}
for l in csv.DictReader(open(os.path.join(OUT, 'STRATEGY_CATALOG.csv'), encoding='utf-8')): MECH[l['ID']] = l['name']
sel = {}
for f in glob.glob(os.path.join(OUT, 'batches', '*_ledger.csv')):
    for r in csv.DictReader(open(f)):
        if r['selected'] == 'True': sel[r['strategy_id']] = r['variant']


def norm_p(t): return math.erfc(abs(t) / math.sqrt(2))


def daily_equity_changes(trades):
    real = {}; unreal = {}
    for t in trades:
        real[t['date_exit']] = real.get(t['date_exit'], 0.0) + t['usd']
        for (d, u) in t['mtm']: unreal[d] = unreal.get(d, 0.0) + u * USD_PER_PIP
    days = sorted(set(real) | set(unreal)); cum = 0.0; prev = 0.0; ch = []
    for d in days:
        cum += real.get(d, 0.0); eq = cum + unreal.get(d, 0.0); ch.append((d, eq - prev)); prev = eq
    return ch


rows = []; sel_trades = {}; sel_sigs = {}
for m in MODS:
    for sid, (gen, grid) in m.STRATS.items():
        for vi, p in enumerate(grid, 1):
            vname = f'v{vi:02d}'
            sigs = gen(ctx, p)
            res = {sc: run_signals(ctx, sigs, sc)[0] for sc in ('base', 's15', 's20')}
            b = res['base']
            if sel.get(sid) == vname: sel_trades[sid] = b; sel_sigs[sid] = sigs
            allst = stats(ctx, b); p_adj = min(1.0, norm_p(allst['t']) * TOTAL_TRIALS)
            y = {yr: stats(ctx, b, year=yr) for yr in (2023, 2024)}
            s15 = {yr: stats(ctx, res['s15'], year=yr)['usd'] for yr in (2023, 2024)}
            gates = []
            if y[2023]['n'] < 100 or y[2024]['n'] < 100: gates.append(f"n<100/yr ({y[2023]['n']}/{y[2024]['n']})")
            if y[2023]['exp_pips'] <= 0: gates.append('2023 exp<=0')
            if y[2024]['exp_pips'] <= 0: gates.append('2024 exp<=0')
            if s15[2023] + s15[2024] <= 0: gates.append('negative at 1.5x cost')
            if allst['t'] <= 0 or p_adj >= 0.05: gates.append(f"t={allst['t']:.2f} p_adj({TOTAL_TRIALS})={p_adj:.3f}")
            both_pos = y[2023]['usd'] > 0 and y[2024]['usd'] > 0
            status = 'WATCHLIST(not validated)' if both_pos else 'REJECT'
            if not gates: status = 'SURVIVES_DEV'
            reason = ('; '.join(gates) if gates else 'passes all gates') + ('' if not both_pos else ' | watchlist only because base P&L positive in both years; fails: ' + '; '.join(gates))
            for sym in ['ALL'] + SYMS:
                kw = {} if sym == 'ALL' else {'sym': sym}
                r = {'strategy_id': sid, 'variant': vname, 'params': json.dumps(p), 'mechanism': MECH[sid], 'cluster': EVID[sid][0],
                     'research_source': EVID[sid][1], 'evidence_class': EVID[sid][2], 'research_confidence': EVID[sid][3],
                     'symbol': sym, 'selected_by_2023_rule': 'Y' if sel.get(sid) == vname else 'N'}
                for yr in (2023, 2024):
                    st = stats(ctx, b, year=yr, **kw)
                    r[f'trades_{yr}'] = st['n']; r[f'pnl_usd_{yr}'] = round(st['usd'], 2); r[f'win_rate_{yr}'] = round(st['win'], 3)
                    r[f'profit_factor_{yr}'] = round(min(st['pf'], 99), 3); r[f'maxdd_usd_{yr}'] = round(st['maxdd_usd'], 2)
                    r[f'pnl_usd_1.5x_{yr}'] = round(stats(ctx, res['s15'], year=yr, **kw)['usd'], 2)
                    r[f'pnl_usd_2x_{yr}'] = round(stats(ctx, res['s20'], year=yr, **kw)['usd'], 2)
                r['t_stat_variant_all_trades'] = round(allst['t'], 2) if sym == 'ALL' else ''
                r['p_adj_bonferroni_all_variants'] = round(p_adj, 4) if sym == 'ALL' else ''
                r['status_variant_level'] = status; r['reason_variant_level'] = reason
                rows.append(r)
    print('done', m.__name__, flush=True)

keys = list(rows[0].keys())
with open(os.path.join(OUT, 'COMPLETE_RESULTS.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=keys); w.writeheader(); w.writerows(rows)

# ---- consistency check against the ORIGINAL ledger (reproducibility): every variant's n and net USD must match
mism = 0; chk = 0
for f in glob.glob(os.path.join(OUT, 'batches', '*_ledger.csv')):
    for r in csv.DictReader(open(f)):
        m_ = [x for x in rows if x['strategy_id'] == r['strategy_id'] and x['variant'] == r['variant'] and x['symbol'] == 'ALL'][0]
        chk += 1
        if m_['trades_2023'] != int(r['n_2023']) or m_['trades_2024'] != int(r['n_2024']) or abs(m_['pnl_usd_2023'] - float(r['net_usd_2023'])) > 0.011 or abs(m_['pnl_usd_2024'] - float(r['net_usd_2024'])) > 0.011:
            mism += 1
open(os.path.join(OUT, 'audit', 'reproducibility_check.txt'), 'w').write(f"Re-ran {chk} variants from source; mismatches vs original TRIAL_LEDGER values (n trades & net USD per year): {mism}\n")
print('reproducibility mismatches:', mism, 'of', chk)

# ---- distinctness
ids = sorted(sel_trades)
def dpnl(tr):
    d = {}
    for t in tr: d[t['date_exit']] = d.get(t['date_exit'], 0.0) + t['usd']
    return d
dp = {s: dpnl(sel_trades[s]) for s in ids}
alld = sorted({d for s in ids for d in dp[s]})
def corr(a, b):
    xa = [dp[a].get(d, 0.0) for d in alld]; xb = [dp[b].get(d, 0.0) for d in alld]
    ma, mb = sum(xa) / len(xa), sum(xb) / len(xb)
    va = sum((x - ma) ** 2 for x in xa); vb = sum((x - mb) ** 2 for x in xb)
    return sum((x - ma) * (y - mb) for x, y in zip(xa, xb)) / math.sqrt(va * vb) if va > 0 and vb > 0 else 0.0
keyset = {}
for s in ids:
    keyset[s] = {(t['sym'], t['fill_time'][:10]): t['side'] for t in sel_trades[s]}
def overlap(a, b):
    A, B = keyset[a], keyset[b]; inter = set(A) & set(B)
    jac = len(inter) / len(set(A) | set(B)) if (A or B) else 0
    agree = sum(1 for k in inter if A[k] == B[k]) / len(inter) if inter else float('nan')
    return jac, agree, len(inter)
with open(os.path.join(OUT, 'audit', 'pnl_correlation_matrix.csv'), 'w', newline='') as f:
    w = csv.writer(f); w.writerow([''] + ids)
    for a in ids: w.writerow([a] + [round(corr(a, b), 3) for b in ids])
JUDGE = {
 'S001': ('RELATED: same daily-trend idea as S011 (breakout version) and S013/S014 (cross-section versions)', 'Parent of C1'),
 'S011': ('NEAR_DUPLICATE_OF S001 (different entry trigger for the same N-day trend hypothesis, same exits)', 'Not independent of S001'),
 'S013': ('RELATED to S001/S014 (common-factor version of daily momentum)', 'Partly distinct'),
 'S014': ('RELATED to S001/S013 (rank version of daily momentum)', 'Partly distinct'),
 'S012': ('RELATED to S015/S017 (short-horizon trend persistence, different smoothing)', 'Variant of C3'),
 'S015': ('RELATED to S012/S017', 'Variant of C3'),
 'S017': ('RELATED to S012/S015', 'Variant of C3'),
 'S004': ('RELATED to S019/S020/S005 (range-breakout with different range definitions)', 'Variant of C4'),
 'S005': ('RELATED to S004 (Asian-range is the box)', 'Variant of C4'),
 'S019': ('RELATED to S004/S020', 'Variant of C4'),
 'S020': ('RELATED to S019/S011 (higher-timeframe level breakout)', 'Variant of C4'),
 'S002': ('RELATED to S009 (both fade intraday extremes; different time/scale)', 'Variant of C5'),
 'S009': ('RELATED to S002', 'Variant of C5'),
 'S003': ('DISTINCT mechanism (post-fix dealer-inventory reversal) though also a fade', 'C6'),
 'S006': ('DISTINCT (cross-pair lead-lag)', 'C10'),
 'S007': ('DISTINCT (bar-size shock)', 'C8'),
 'S008': ('DISTINCT (same-slot seasonality)', 'C9'),
 'S010': ('DISTINCT from S016 although both use the weekly open (opposite hypotheses)', 'C7'),
 'S016': ('DISTINCT from S010 although both use the weekly open (opposite hypotheses)', 'C7'),
 'S018': ('HYBRID of trend (EMA slope like S015) and mean reversion; related to S015', 'C11'),
}
variants_n = {}
for m in MODS:
    for sid, (_, g) in m.STRATS.items(): variants_n[sid] = len(g)
with open(os.path.join(OUT, 'DISTINCTNESS_AUDIT.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['strategy_id', 'mechanism', 'cluster', 'judgement', 'variants_logged_all_retained', 'nearest_by_daily_pnl_corr', 'corr', 'nearest_by_same_symbol_day_overlap', 'jaccard', 'same_side_agreement_when_overlapping', 'credited_as_independent_discovery'])
    cl_seen = set()
    for s in ids:
        nc = max(((corr(s, o), o) for o in ids if o != s)); no = max(((overlap(s, o)[0], o) for o in ids if o != s))
        ov = overlap(s, no[1]); cl = EVID[s][0]
        credit = 'YES (first of cluster)' if cl not in cl_seen else 'NO (counts within cluster)'
        cl_seen.add(cl)
        w.writerow([s, MECH[s], cl, JUDGE[s][0], variants_n[s], nc[1], round(nc[0], 3), no[1], round(no[0], 3), round(ov[1], 2) if ov[1] == ov[1] else '', credit])
print('clusters:', len({EVID[s][0] for s in ids}))

# ---- funded-account feasibility (PROVISIONAL limits from secondary sources, see DATA/RESEARCH docs)
DAILY_LIM = 0.04 * START_BAL; MAX_LIM = 0.08 * START_BAL; TARGET1 = 0.08 * START_BAL
frow = []
for s in ids:
    tr = sel_trades[s]; sg = sel_sigs[s]
    stops = sorted(x[3] for x in sg); tg = sorted(x[4] for x in sg)
    med_stop = statistics.median(stops); max_stop = max(stops)
    sp = statistics.mean(engine.SPREAD[x[0]] for x in sg) + 0.2
    max_loss = max_stop * USD_PER_PIP + (engine.SPREAD['NZDUSD'] * 2 + 0.5) * USD_PER_PIP
    ch = daily_equity_changes(tr); worst_day = min(c for _, c in ch)
    st = stats(ctx, tr)
    net = st['usd']
    verdict = []
    if net <= 0: verdict.append('INFEASIBLE: negative net expectancy at base cost (cannot reach profit target)')
    if net > 0 and net < TARGET1: verdict.append('net 2yr below 8% phase-1 target')
    if abs(worst_day) > DAILY_LIM: verdict.append('would breach 4% daily limit standalone')
    if st['maxdd_usd'] > MAX_LIM: verdict.append('would breach 8% max-loss limit standalone')
    frow.append({'strategy_id': s, 'min_lot_ok(0.01 used, not increased)': 'YES', 'median_stop_pips': round(med_stop, 1), 'max_stop_pips': round(max_stop, 1),
                 'max_single_trade_loss_usd_incl_cost': round(max_loss, 2), 'max_single_trade_loss_pct_of_5000': round(100 * max_loss / START_BAL, 3),
                 'median_target_pips': round(statistics.median(tg), 1), 'avg_roundtrip_cost_pips_base': round(sp + 0.2, 2),
                 'cost_as_pct_of_median_target': round(100 * (sp + 0.2) / statistics.median(tg), 1),
                 'trades_2yr': st['n'], 'net_usd_2yr_base': round(net, 2), 'worst_day_equity_change_usd': round(worst_day, 2), 'worst_day_pct': round(100 * worst_day / START_BAL, 2),
                 'maxdd_usd_2yr': round(st['maxdd_usd'], 2), 'maxdd_pct_of_5000': round(st['maxdd_pct'], 2), 'verdict': ' | '.join(verdict) if verdict else 'risk limits OK standalone; edge unproven'})
with open(os.path.join(OUT, 'audit', 'FEASIBILITY.csv'), 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(frow[0].keys())); w.writeheader(); w.writerows(frow)
print('written')
