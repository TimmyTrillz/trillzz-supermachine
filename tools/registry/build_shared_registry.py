"""TRILLZZ shared research registry builder (stdlib only).  Run:  python -I build_shared_registry.py
1. Copies every input file (read-only) from the three projects into ./inputs/ and hashes it (a frozen snapshot: True Opus is still running).
2. Builds SHARED_REGISTRY.csv (one row per test / gate / screened idea, all projects), MECHANISMS.csv, FAMILIES.csv,
   COUNTS.json and DO_NOT_RETEST.csv, using ONE master vocabulary (the arena v18 mechanism/family IDs, extended for
   ideas only Sonnet or the latest True Opus gates examined).
EXCLUDED BY OWNER INSTRUCTION: the first Opus duel workspace (TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119/.../OPUS_100). Nothing is read from it;
the build aborts if any input path points there.
No input project file is modified.
FIX 2026-11-27: manually added DO_NOT_RETEST.csv rows are preserved across rebuilds (see the DNR block)."""
import os, sys, csv, json, shutil, hashlib, datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__)); IN = os.path.join(HERE, 'inputs')
DL = 'C:/Users/joshp/Downloads'
SON = DL + '/TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119/TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119/SONNET_100/outputs'
TOP = DL + '/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/outputs'
ARN = DL + '/workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a'
SOURCES = {
 'SONNET/STRATEGY_CATALOG.csv': SON + '/STRATEGY_CATALOG.csv', 'SONNET/batch1_results.json': SON + '/batches/batch1_results.json',
 'SONNET/batch2_results.json': SON + '/batches/batch2_results.json', 'SONNET/NEXT_BATCH_RESULTS.csv': SON + '/NEXT_BATCH_RESULTS.csv',
 'SONNET/M03_EVENT_RESULTS.csv': SON + '/M03_EVENT_RESULTS.csv', 'SONNET/screen.json': SON + '/phase4_data/screen.json', 'SONNET/POWER_SCREEN.csv': SON + '/POWER_SCREEN.csv',
 'ARENA/mechanism_registry_v18.csv': ARN + '/trillzz_v18/registry/mechanism_registry_v18.csv', 'ARENA/discovery_counts_v18.json': ARN + '/trillzz_v18/registry/discovery_counts_v18.json',
 'TRUE_OPUS/EXPANDED_UNIVERSE_RESEARCH_RESULTS.csv': TOP + '/EXPANDED_UNIVERSE_RESEARCH_RESULTS.csv', 'TRUE_OPUS/next_gates.json': TOP + '/mt5/next_gates.json',
 'TRUE_OPUS/UPDATED_FINAL_STATUS.md': TOP + '/UPDATED_FINAL_STATUS.md', 'TRUE_OPUS/VALUE_FINAL_GATE.md': TOP + '/VALUE_FINAL_GATE.md', 'TRUE_OPUS/S004_FINAL_VERDICT.md': TOP + '/S004_FINAL_VERDICT.md',
}
for p in SOURCES.values():
    assert 'CLAUDE_DUEL_PRO_STARTER_20261119/TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119/OPUS_100' not in p.replace('\\', '/'), 'excluded workspace'
def sha(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()
# ---------------------------------------------------------------- 1. snapshot
if '--rebuild-only' not in sys.argv:
    os.makedirs(IN, exist_ok=True); rows = []
    for k, src in SOURCES.items():
        dst = os.path.join(IN, k); os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy2(src, dst)
        rows.append({'snapshot_file': 'inputs/' + k, 'original_path': src, 'sha256': sha(dst), 'bytes': os.path.getsize(dst), 'copied_utc': dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')})
        assert sha(dst) == sha(src), 'source changed during copy: ' + src
    with open(os.path.join(HERE, 'INPUT_HASHES.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
def inp(k): return os.path.join(IN, k)

# ---------------------------------------------------------------- master vocabulary
FAM = {  # arena v18 families + extensions (F25+)
 'F01': 'Trend / time-series momentum', 'F02': 'Cross-sectional currency momentum', 'F03': 'Benchmark-fix and month-end flow pressure', 'F04': 'Session compression / breakout',
 'F05': 'Close-substitute relative value', 'F06': 'Time-of-day market segmentation', 'F07': 'Order clustering at price levels', 'F08': 'Monetary-policy announcement premium',
 'F09': 'Scheduled macro-news transmission', 'F10': 'Interest-rate level / differential / shock', 'F11': 'Commodity terms of trade', 'F12': 'Risk sentiment / safe-haven USD',
 'F13': 'Liquidity provision / short-horizon reversal', 'F14': 'Futures positioning (CFTC COT)', 'F15': 'Dollar funding stress', 'F18': 'Cross-market delayed information diffusion (lead-lag)',
 'F19': 'Option positioning', 'F20': 'Treasury auction flow', 'F21': 'Signed customer order flow', 'F22': 'Long-horizon currency value', 'F24': 'Japanese settlement-day USD demand',
 'F25': 'Volatility-shock reaction', 'F26': 'Regime gating (statistical)', 'F27': 'Tick-level microstructure', 'F28': 'News / text sentiment', 'F99': 'Unknown (source missing)', 'F00': 'Overlay / method, not a market mechanism',
}
MECH_EXT = {  # new master mechanisms for ideas not in the arena v18 vocabulary
 'M42': ('Generic range-compression / prior-extreme breakout (any session)', 'F04'), 'M43': ('Large-range shock-bar continuation or fade', 'F25'),
 'M44': ('Same-time-of-day return persistence', 'F06'), 'M45': ('Daily-range (ADR) exhaustion fade', 'F13'), 'M47': ('Intraday trend persistence (efficiency ratio, H4 EMA slope, hourly runs)', 'F01'),
 'M48': ('USD-factor (basket) time-series momentum', 'F01'), 'M49': ('Weekly-open early-session momentum', 'F01'), 'M50': ('Trend pullback to moving average', 'F01'),
 'M51': ('Variance-ratio regime switching (momentum vs reversal)', 'F26'), 'M52': ('Activity (tick-volume) spike reversal', 'F13'), 'M53': ('Failed break of prior-day extreme reverses', 'F07'),
 'M54': ('Option risk-reversal / skew signal', 'F19'), 'M55': ('Bid/ask tick microstructure and spread regimes', 'F27'), 'M56': ('News / sentiment text', 'F28'),
 'M57': ('Dealer-published support/resistance levels', 'F07'), 'M58': ('Weekly USD-factor reversal after extreme week', 'F13'), 'M59': ('Intraday W-pattern around ECB and London fixes (full Krohn windows incl. pre-ECB leg)', 'F03'),
 'M60': ('Safe-haven (JPY/CHF) appreciation vs commodity currencies (AUD/NZD/CAD) after equity stress', 'F12'),
 'M98': ('Overlay / execution timing (not a directional mechanism)', 'F00'), 'M97': ('Generic OHLC microstructure proxies (wick asymmetry, close location, Amihud-style)', 'F13'),
 'M96': ('Calendar seasonality (day-of-week, Friday squaring)', 'F06'), 'M95': ('Machine-learning / meta-labelling / sizing wrapper', 'F00'),
}
arena = list(csv.DictReader(open(inp('ARENA/mechanism_registry_v18.csv'), encoding='utf-8')))
MECH = {}
for r in arena:
    if r['family_id'] == 'F??': r['family_id'] = 'F99'
    FAM.setdefault(r['family_id'], r['family'])
    MECH.setdefault(r['mechanism_id'], (r['mechanism'], r['family_id']))
for k, v in MECH_EXT.items(): MECH[k] = v
def fam_of(m): return MECH[m][1]

REG = []
def add(gid, project, src_id, name, mech, executed, status, closed, cost_model='', trades='', net_base='', net_stress='', gross_note='', relation='', related='', evidence='', note=''):
    REG.append({'global_id': gid, 'project': project, 'source_id': src_id, 'name': name, 'master_mechanism_id': mech, 'mechanism': MECH[mech][0], 'family_id': fam_of(mech), 'family': FAM[fam_of(mech)],
                'executed': executed, 'status': status, 'closed_do_not_retest': closed, 'independently_validated': 'NO', 'cost_model': cost_model, 'trades': trades,
                'net_base_usd': net_base, 'net_stress_usd': net_stress, 'gross_or_gate_numbers': gross_note, 'relation': relation, 'related_ids': related, 'evidence_file': evidence, 'note': note})

# ---------------------------------------------------------------- ARENA + TRUE OPUS (as consolidated by arena v18; lineage OPUS = True Opus workspace)
LINE = {'OPUS': ('TRUE_OPUS', 'TOP-'), 'ARENA': ('ARENA', 'ARN-'), 'V13': ('ARENA', 'ARN-'), 'V15-V18': ('ARENA', 'ARN-'), 'V18': ('ARENA', 'ARN-'), 'UNKNOWN': ('UNKNOWN_SOURCE', 'UNK-')}
CLOSED_STATUS = {'REJECT_DEV', 'REJECT_VAL', 'REJECTED', 'REJECTED_NO_GROSS_PREDICTABILITY', 'CLOSED_GATE_FAILED_COST', 'POWER_GATE_FAILED'}
for r in arena:
    proj, pre = LINE[r['lineage']]
    closed = 'YES' if r['status'] in CLOSED_STATUS else ('NO (blocked by data)' if 'BLOCKED' in r['status'] else 'NO')
    cm = 'C07 base / stress (arena v15 correction: C14 adds $0.07 per round trip)' if r['executed'] in ('Y', 'DIAG') else ''
    add(pre + r['id'], proj, r['id'], r['name'], r['mechanism_id'], r['executed'], r['status'], closed, cm, r['trades'], r['base_net_usd'], r['stress_net_usd'], '', r['relation'], r['related_ids'], r['source'], r['note'])

# ---------------------------------------------------------------- TRUE OPUS gates after the arena v18 snapshot
ng = json.load(open(inp('TRUE_OPUS/next_gates.json')))
g1 = ng['G1_weekend_reopen_regate']; g2 = ng['G2_tokyo_fix']; g3 = ng['G3_weekly_dollar_reversal']
add('TOP-G1', 'TRUE_OPUS', 'G1 (H1 re-gate)', 'Weekend-reopen reversal re-gate, 2015-2024, 4 pairs', 'M27', 'N', 'POWER_GATE_FAILED', 'YES', 'C14 ($0.14 per 0.01-lot round trip)', g1['events'], '', '',
    f"4h: required gross {g1['A_4h']['required_gross']:.2f} vs allowed ceiling {g1['A_4h']['ceiling']:.2f} pips; 20h: {g1['B_20h']['required_gross']:.2f} vs {g1['B_20h']['ceiling']:.2f}", 'REGATE_OF', 'TOP-H1_WEEKEND_REOPEN;ARN-D1-C;SON-S010', 'TRILLZZ_TRUE_OPUS_100/outputs/mt5/next_gates.json', 'No returns computed')
add('TOP-G2', 'TRUE_OPUS', 'G2', 'Tokyo-fix USD demand spillover to AUDUSD/NZDUSD, 2015-2024', 'M41', 'N', 'CLOSED_GATE_FAILED_COST', 'YES', 'C14 ($0.14 per 0.01-lot round trip)', g2['days'], '', '',
    f"AUD required {g2['AUDUSD']['required_gross']:.2f} vs ceiling {g2['AUDUSD']['ceiling_0.15_rms']:.2f}; NZD {g2['NZDUSD']['required_gross']:.2f} vs {g2['NZDUSD']['ceiling_0.15_rms']:.2f} pips", 'SAME_MECHANISM', 'ARN-X1;TOP-X1;SON-SCR-M02', 'TRILLZZ_TRUE_OPUS_100/outputs/mt5/next_gates.json', 'No returns computed')
add('TOP-G3', 'TRUE_OPUS', 'G3', 'Weekly USD-factor reversal after extreme week, 2010-2024', 'M58', 'N', 'POWER_GATE_FAILED', 'YES', 'C14 ($0.14 per 0.01-lot round trip)', g3['weeks'], '', '',
    f"required per-trade Sharpe {g3['required_per_trade_sharpe']:.3f} vs 0.15 limit (missed narrowly; still a fail)", '', 'SON-S013', 'TRILLZZ_TRUE_OPUS_100/outputs/mt5/next_gates.json', 'No returns computed')
for r in csv.DictReader(open(inp('TRUE_OPUS/EXPANDED_UNIVERSE_RESEARCH_RESULTS.csv'), encoding='utf-8')):
    m = {'X1_TOKYO_FIX_USDJPY': ('M41', 'Tokyo-fix USD demand, USDJPY 2015-2024 (True Opus X1; NOT the arena X1)', 'SAME_MECHANISM', 'ARN-X1'),
         'X2_G7_CARRY': ('M19', 'Dollar-neutral G7 carry, 2010-2024 (True Opus X2)', 'SAME_MECHANISM', 'TOP-S014;TOP-S019;SON-SCR-M08'),
         'X3_SAFE_HAVEN': ('M60', 'Safe-haven rotation JPY/CHF vs AUD/NZD/CAD (True Opus X3; NOT the arena X3)', 'SAME_FAMILY', 'TOP-S016;ARN-D2-03')}[r['gate']]
    st = 'CLOSED_GATE_FAILED_COST' if 'cost' in r['failure_type'] else ('POWER_GATE_FAILED' if 'power' in r['failure_type'] else 'BLOCKED_DATA')   # True Opus confirmed X1 failed on cost (cost alone 3.28 > 2.41 allowed)
    add('TOP-' + r['gate'].split('_')[0] + 'E', 'TRUE_OPUS', r['gate'], m[1], m[0], 'N', st, 'YES' if st in ('POWER_GATE_FAILED', 'CLOSED_GATE_FAILED_COST') else 'NO (blocked by data)', 'C14 ($0.14 per 0.01-lot round trip; USDJPY converted at each event price)' if r['needed'] else '', r['n_events'], '', '',
        (f"needed {r['needed']} vs allowed {r['allowed']} {r['unit']}; cost {r['cost']}" if r['needed'] else r['failure_type']), m[2], m[3], 'TRILLZZ_TRUE_OPUS_100/outputs/EXPANDED_UNIVERSE_RESEARCH_RESULTS.csv', 'No returns computed')
add('TOP-B8-VALUE', 'TRUE_OPUS', 'Batch 8 currency value', 'Currency value (Menkhoff et al. 2017) feasibility gate', 'M38', 'N', 'POWER_GATE_FAILED', 'YES', '', '', '', '', 'verdict B (insufficient power) and C (economically incompatible with account)', 'SAME_MECHANISM', 'ARN-N7', 'TRILLZZ_TRUE_OPUS_100/outputs/VALUE_FINAL_GATE.md', 'No returns computed')
add('TOP-B6-S004', 'TRUE_OPUS', 'Batch 6-7 S004 re-gate', 'Month-end equity hedging (Melvin-Prins) data and power gate', 'M06', 'N', 'BLOCKED_DATA', 'NO (blocked by data)', '', 84, '', '', 'expected t about 1.35 vs 3.3 needed; 4 of 5 daily equity inputs not legally free', 'REGATE_OF', 'TOP-S004;SON-SCR-M06', 'TRILLZZ_TRUE_OPUS_100/outputs/S004_FINAL_VERDICT.md', '')

# ---------------------------------------------------------------- SONNET executed strategies S001-S020 (selected configs; engine v1)
SMAP = {'S001': ('M01', ''), 'S002': ('M08', ''), 'S003': ('M04', 'misspecified short windows vs Krohn et al.; see SON-H1'), 'S004': ('M42', ''), 'S005': ('M07', ''), 'S006': ('M14', ''),
        'S007': ('M43', ''), 'S008': ('M44', ''), 'S009': ('M45', ''), 'S010': ('M27', ''), 'S011': ('M01', 'Donchian version of daily trend (near-duplicate of SON-S001)'), 'S012': ('M47', ''),
        'S013': ('M48', ''), 'S014': ('M03', ''), 'S015': ('M47', ''), 'S016': ('M49', ''), 'S017': ('M47', ''), 'S018': ('M50', ''), 'S019': ('M42', ''), 'S020': ('M42', '')}
res = {}
for f in ('batch1_results.json', 'batch2_results.json'): res.update(json.load(open(inp('SONNET/' + f)))['results'])
cat = {r['ID']: r for r in csv.DictReader(open(inp('SONNET/STRATEGY_CATALOG.csv'), encoding='utf-8'))}
for sid, (mech, note) in SMAP.items():
    r = res[sid]; y = r['by_year']; s15 = r['scen']['s15']
    n = y['2023']['n'] + y['2024']['n']; nb = y['2023']['usd'] + y['2024']['usd']; ns = s15['2023']['usd'] + s15['2024']['usd']
    add('SON-' + sid, 'SONNET', sid, cat[sid]['name'], mech, 'Y', 'REJECTED', 'YES', 'C00 spread-only base; stress = spread x1.5 + $0.07 commission (both below C14: results are optimistic)', n, round(nb, 2), round(ns, 2),
        f"2023 {y['2023']['usd']:+.2f}, 2024 {y['2024']['usd']:+.2f} USD; selected config {json.dumps(r['params'])} of {r['total_trials'] if sid in ('S001','S002','S003','S004','S005','S006','S007','S008','S009','S010') else 89} cumulative variants", '', '', 'SONNET_100/outputs/STRATEGY_CATALOG.csv; batches/*_results.json', note)
# Sonnet phase-3 diagnostics H1-H5 and phase-5 M03
NBL = list(csv.DictReader(open(inp('SONNET/NEXT_BATCH_RESULTS.csv'), encoding='utf-8')))
class _NB:
    def items(self): return [((r['hypothesis'], r['test']), r) for r in NBL]
nb = _NB()
def row(h, frag): return [v for k, v in nb.items() if k[0] == h and frag in k[1]][0]
e = row('H1', 'LegE'); l = row('H1', 'LegL long 18:00-24:00')
pe = [v for k, v in nb.items() if k[0] == 'H1' and 'LegE' in k[1] and v['subset'].startswith('EURUSD+GBPUSD')][0]; pl = [v for k, v in nb.items() if k[0] == 'H1' and 'LegL' in k[1] and v['subset'] == 'all 4 pooled'][0]
add('SON-H1', 'SONNET', 'H1', 'Intraday W-pattern at ECB/London fixes (Krohn windows): short EUR+GBP 09:00-15:15, long 4 pairs 18:00-24:00', 'M59', 'DIAG', 'REJECTED', 'YES (needs longer history to judge published size)', 'engine-v2 base (spread-only) + stress',
    int(pe['n_total']) + int(pl['n_total']), '', '', f"leg E gross {pe['mean_gross_pips']} net {pe['mean_post_cost_pips']} pips; leg L gross {pl['mean_gross_pips']} net {pl['mean_post_cost_pips']}; published EUR 2.95-3.81 pips", 'RELATED', 'TOP-S003;ARN-D2-06;TOP-S009;ARN-X3', 'SONNET_100/outputs/NEXT_BATCH_RESULTS.csv', 'MDE80 about 2.9 / 4.5 pips equals published size: unresolved, not refuted')
h2 = [v for k, v in nb.items() if k[0] == 'H2' and v['subset'] == 'pooled'][0]
add('SON-H2', 'SONNET', 'H2', 'Cost-aware overlap-hours timing overlay', 'M98', 'DIAG', 'REJECTED', 'YES', '', h2['n_total'], '', '', f"overlap minus other hours {h2['mean_gross_pips']} pips/trade, CI99 [{h2['post_ci99_low']}, {h2['post_ci99_high']}]", '', '', 'SONNET_100/outputs/NEXT_BATCH_RESULTS.csv', 'overlay, not a mechanism')
h3 = [v for k, v in nb.items() if k[0] == 'H3' and 'regime-matched' in k[1]][0]
add('SON-H3', 'SONNET', 'H3', 'Variance-ratio regime: momentum if VR>1, fade if VR<1 (hourly)', 'M51', 'DIAG', 'REJECTED', 'YES', 'engine-v2 base', h3['n_total'], '', '', f"gross {h3['mean_gross_pips']} net {h3['mean_post_cost_pips']} pips/trade; predictive difference wrong sign", '', '', 'SONNET_100/outputs/NEXT_BATCH_RESULTS.csv', '')
h4 = [v for k, v in nb.items() if k[0] == 'H4' and 'PRIMARY' in v['subset']][0]
add('SON-H4', 'SONNET', 'H4', 'Tick-volume spike exhaustion fade', 'M52', 'DIAG', 'REJECTED', 'YES', 'engine-v2 base', h4['n_total'], '', '', f"gross {h4['mean_gross_pips']} net {h4['mean_post_cost_pips']}; volume adds nothing vs range-matched control", '', '', 'SONNET_100/outputs/NEXT_BATCH_RESULTS.csv', '')
h5 = [v for k, v in nb.items() if k[0] == 'H5' and 'PRIMARY' in v['subset']][0]
add('SON-H5', 'SONNET', 'H5', 'Failed break of prior-day extreme: fade', 'M53', 'DIAG', 'REJECTED', 'YES', 'engine-v2 base', h5['n_total'], '', '', f"gross {h5['mean_gross_pips']} net {h5['mean_post_cost_pips']} pips (loses before costs)", 'RELATED', 'TOP-S010;SON-M03', 'SONNET_100/outputs/NEXT_BATCH_RESULTS.csv', '')
m3 = {r['analysis_id']: r for r in csv.DictReader(open(inp('SONNET/M03_EVENT_RESULTS.csv'), encoding='utf-8'))}['P0']
add('SON-M03', 'SONNET', 'M03 (phase 5)', 'Round-number (00/50) first-touch fade, NY hours, frozen diagnostic with controls', 'M11', 'DIAG', 'REJECTED', 'YES', 'engine-v2 base',
    m3['n_round'], '', '', f"gross {float(m3['gross_mean']):.2f} net {float(m3['net_mean']):.2f} pips; excess vs non-round {float(m3['excess_gross']):.2f}; corrected MDE80 1.23 < cost 1.45 (adequately powered)", 'SAME_MECHANISM', 'TOP-S010', 'SONNET_100/outputs/M03_EVENT_RESULTS.csv', 'independent re-implementation matched exactly')
add('SON-M59-SPEC', 'SONNET', 'M59 frozen spec', 'European fixing-window reversal (short EUR/GBP 09:00-15:15, long 18:00-17:00 ET), MetaQuotes M15 2015-2017', 'M59', 'Y', 'INCONCLUSIVE_UNDERPOWERED', 'NO', 'C14 primary; C07 and stress as sensitivities', 1551, '', '',
    'per pair-day: gross +5.05 (99.5% CI +0.42 to +9.85), net C14 -0.05, C07 +1.35, stress -1.80; by year net +4.25/-0.38/-4.00; EUR leg E gross +3.76 vs paper 3.81; MDE80 6.20 > reference 1.96; AUD/NZD leg L negative gross', 'FOLLOW_UP_OF', 'SON-H1', 'SONNET_100/outputs/M59_FROZEN_SPEC.md (+ .sha256)', 'run 2026-11-26 (SONNET_100/outputs/M59_RESULTS.md); independent re-implementation matched; 2018-2022 NOT opened (no PASS); gross effect real but consumed by C14 costs and fading')
# Sonnet phase-4 screened (not executed) mechanisms
scr = json.load(open(inp('SONNET/screen.json')))['mechanisms']
SCRMAP = {'M01': ('M59', 'tested as SON-H1'), 'M02': ('M41', ''), 'M03': ('M11', 'later tested as SON-M03'), 'M04': ('M26', ''), 'M05': ('M09', ''), 'M06': ('M06', ''), 'M07': ('M36', ''),
          'M08': ('M19', ''), 'M09': ('M29', ''), 'M10': ('M37', ''), 'M11': ('M54', ''), 'M12': ('M55', ''), 'M13': ('M56', ''), 'M14': ('M22', ''), 'M15': ('M57', ''), 'M16': ('M98', 'tested as SON-H2'),
          'M17': ('M51', 'tested as SON-H3'), 'M18': ('M52', 'tested as SON-H4'), 'M19': ('M53', 'tested as SON-H5'), 'M20': ('M01', 'monthly-horizon TSMOM/XS momentum'), 'M21': ('M42', ''), 'M22': ('M08', ''),
          'M23': ('M02', ''), 'M24': ('M96', ''), 'M25': ('M14', ''), 'M26': ('M04', ''), 'M27': ('M43', ''), 'M28': ('M42', ''), 'M29': ('M97', ''), 'M30': ('M95', '')}
pscr = list(csv.DictReader(open(inp('SONNET/POWER_SCREEN.csv'), encoding='utf-8')))
for sm, (mm, note) in SCRMAP.items():
    s = scr[sm]; ids = ';'.join(r['idea_id'] for r in pscr if r['mechanism_id'] == sm)
    st = {'A': 'SCREEN_CLASS_A', 'B': 'SCREEN_CLASS_B_NEEDS_DATA', 'C': 'BLOCKED_DATA', 'D': 'SCREEN_CLASS_D_BELOW_COST', 'E': 'SCREEN_CLASS_E_UNSUPPORTED_OR_DUPLICATE'}[s['class']]
    if sm == 'M03': st = 'SCREEN_CLASS_B_THEN_TESTED_REJECTED'
    closed = 'YES' if s['class'] in ('D', 'E') or sm == 'M03' else ('NO (blocked by data)' if s['class'] == 'C' else 'NO')
    add('SON-SCR-' + sm, 'SONNET', f'screen {sm} (ideas {ids})', s['name'], mm, 'N', st, closed, '', s.get('N_usable', ''), '', '',
        f"published gross {s['expected_gross_pips']}; MDE80 {s.get('MDE80_alpha_adj', 'n/a')}; cost {s.get('cost_base_pips', 'n/a')}", '', '', 'SONNET_100/outputs/POWER_SCREEN.csv', (note + '; ' if note else '') + s['class_reason'][:160])

# ---------------------------------------------------------------- outputs
cols = list(REG[0].keys())
with open(os.path.join(HERE, 'SHARED_REGISTRY.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); w.writerows(REG)
# mechanism table
mt = {}
for r in REG:
    m = mt.setdefault(r['master_mechanism_id'], {'master_mechanism_id': r['master_mechanism_id'], 'mechanism': r['mechanism'], 'family_id': r['family_id'], 'family': r['family'],
                                                 'projects': set(), 'rows': 0, 'executed_tests': 0, 'gates_or_screens': 0, 'statuses': set(), 'ids': []})
    m['projects'].add(r['project']); m['rows'] += 1; m['ids'].append(r['global_id']); m['statuses'].add(r['status'])
    if r['executed'] in ('Y', 'DIAG'): m['executed_tests'] += 1
    else: m['gates_or_screens'] += 1
def verdict(m):
    st = m['statuses']
    if any(s.startswith('RESEARCH_ONLY') or s.startswith('UNDERPOWERED') for s in st): return 'OPEN: research only (no validated edge)'
    inc = any(s.startswith('INCONCLUSIVE') or s == 'INSUFFICIENT_EVENTS' for s in st)
    hard = any(s in CLOSED_STATUS for s in st)
    if inc and hard: return 'CONTESTED: some tests rejected, others small-sample inconclusive (not on do-not-retest list; needs owner judgement)'
    if inc: return 'OPEN: inconclusive (small samples)'
    if m['executed_tests'] > 0 and all(s in CLOSED_STATUS or s.startswith('SCREEN_CLASS_E') or s.startswith('SCREEN_CLASS_B_THEN') or s.startswith('SCREEN_CLASS_D') for s in st): return 'CLOSED: rejected'
    if any('BLOCKED' in s for s in st) and m['executed_tests'] == 0: return 'BLOCKED: data missing'
    if all(s in CLOSED_STATUS or s.startswith('SCREEN_CLASS_D') or s.startswith('SCREEN_CLASS_E') for s in st): return 'CLOSED: failed gate / below cost / unsupported'
    if any(s.startswith('SCREEN_CLASS_B') for s in st): return 'OPEN: needs more data'
    if any(s == 'SOURCE_MISSING' for s in st): return 'UNKNOWN: source missing'
    if any('BLOCKED' in x for x in st) and any(x in CLOSED_STATUS for x in st): return 'CLOSED: tested variant rejected; other variants blocked by data'
    return 'MIXED: see rows'
mrows = []
for k in sorted(mt):
    m = mt[k]; m['overall_verdict'] = verdict(m)
    mrows.append({**{kk: m[kk] for kk in ('master_mechanism_id', 'mechanism', 'family_id', 'family', 'rows', 'executed_tests', 'gates_or_screens')},
                  'projects': ';'.join(sorted(m['projects'])), 'tested_in_more_than_one_project': 'YES' if len(m['projects'] - {'UNKNOWN_SOURCE'}) > 1 else 'NO',
                  'statuses': ';'.join(sorted(m['statuses'])), 'overall_verdict': m['overall_verdict'], 'ids': ';'.join(m['ids'])})
with open(os.path.join(HERE, 'MECHANISMS.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(mrows[0])); w.writeheader(); w.writerows(mrows)
fr = []
for fid, fname in sorted(FAM.items()):
    ms = [m for m in mrows if m['family_id'] == fid]
    if ms: fr.append({'family_id': fid, 'family': fname, 'mechanisms': len(ms), 'executed_tests': sum(m['executed_tests'] for m in ms), 'projects': ';'.join(sorted(set(';'.join(m['projects'] for m in ms).split(';')))),
                      'any_open': 'YES' if any(m['overall_verdict'].startswith('OPEN') for m in ms) else 'NO'})
with open(os.path.join(HERE, 'FAMILIES.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=list(fr[0])); w.writeheader(); w.writerows(fr)
dnr = [m for m in mrows if m['overall_verdict'].startswith('CLOSED')]
# FIX 2026-11-27 (independent review): keep rows added to DO_NOT_RETEST.csv by hand (e.g. OPUS 1's M01/M59 rows)
# instead of silently dropping them on every rebuild. A kept row is any existing row whose exact content the build
# does not regenerate; it is written back unchanged after the generated rows. Nothing is ever deleted from this list.
DNR_FIELDS = ['master_mechanism_id', 'mechanism', 'family', 'overall_verdict', 'projects', 'ids']
dnr_path = os.path.join(HERE, 'DO_NOT_RETEST.csv')
generated = [{k: str(m[k]) for k in DNR_FIELDS} for m in dnr]
kept_manual = []
if os.path.exists(dnr_path):
    with open(dnr_path, newline='', encoding='utf-8') as f:
        gen_keys = {tuple(r[k] for k in DNR_FIELDS) for r in generated}
        for r in csv.DictReader(f):
            row = {k: (r.get(k) or '') for k in DNR_FIELDS}
            if tuple(row[k] for k in DNR_FIELDS) not in gen_keys and row not in kept_manual:
                kept_manual.append(row)
with open(dnr_path, 'w', newline='', encoding='utf-8') as f:
    w = csv.DictWriter(f, fieldnames=DNR_FIELDS); w.writeheader()
    for r in generated + kept_manual: w.writerow(r)
real = [m for m in mrows if m['master_mechanism_id'] not in ('M99', 'M98', 'M95')]
counts = {'built_utc': dt.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), 'projects_included': ['SONNET_100', 'TRUE_OPUS_100', 'ARENA (workspace-01a1fae7, incl. v13-v18, D1/D2, X1, X3)'],
          'projects_excluded': ['First Opus duel workspace OPUS_100 (owner instruction)'], 'registry_rows': len(REG),
          'executed_tests_all_projects': sum(1 for r in REG if r['executed'] in ('Y', 'DIAG')), 'executed_by_project': {p: sum(1 for r in REG if r['project'] == p and r['executed'] in ('Y', 'DIAG')) for p in ('SONNET', 'TRUE_OPUS', 'ARENA', 'UNKNOWN_SOURCE')},
          'gates_screens_not_executed': sum(1 for r in REG if r['executed'] not in ('Y', 'DIAG')),
          'distinct_master_mechanisms_examined': len(real), 'distinct_master_mechanisms_executed': sum(1 for m in real if m['executed_tests'] > 0),
          'families_examined': len({m['family_id'] for m in real}), 'families_executed': len({m['family_id'] for m in real if m['executed_tests'] > 0}),
          'mechanisms_tested_in_more_than_one_project': [m['master_mechanism_id'] + ' ' + m['mechanism'] for m in real if m['tested_in_more_than_one_project'] == 'YES'],
          'mechanisms_closed_do_not_retest': len(dnr), 'do_not_retest_manual_rows_kept': len(kept_manual), 'mechanisms_open': [m['master_mechanism_id'] + ' ' + m['mechanism'] + ' [' + m['overall_verdict'] + ']' for m in real if m['overall_verdict'].startswith('OPEN')],
          'mechanisms_blocked_by_data': len([m for m in real if m['overall_verdict'].startswith('BLOCKED')]),
          'independently_validated_candidates': 0,
          'id_collisions_resolved_by_prefix': ['S001-S020 exist in SONNET and TRUE_OPUS with different meanings', 'X1 and X3 exist in ARENA and TRUE_OPUS with different meanings', 'Sonnet screen M01-M30 are NOT master mechanism IDs (prefixed SON-SCR-)']}
json.dump(counts, open(os.path.join(HERE, 'COUNTS.json'), 'w'), indent=1)
print(json.dumps({k: v for k, v in counts.items() if not isinstance(v, list) or len(v) < 8}, indent=1))
print('mechanisms open:', counts['mechanisms_open'])
