"""Validate the broker intake and emit verified_spec.json. Read-only; never touches v16.

* broker_intake.csv  : MT5 Specification fields per symbol (FundedNext account only).
* account_intake.json: account facts, commission resolution, deal history (volume+commission only), live spread samples.
* historical_ticks/*.csv (optional): MT5 Symbols->Ticks exports.  HARD GUARD: every timestamp must lie in
  2023-01-01..2024-12-31; files with any other date are REFUSED without further reading.  Only spreads are kept.
Output: verified_spec.json with per-field status VERIFIED_ACCOUNT | MISSING and the resolved commission scenario.
"""
import csv, json, glob, hashlib
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
SYMS = ['AUDUSD', 'NZDUSD', 'EURUSD', 'GBPUSD', 'USDJPY']
NUM = ['contract_size', 'digits', 'tick_size', 'tick_value_deposit_ccy', 'volume_min', 'volume_step', 'volume_max', 'margin_initial_rate',
       'swap_long', 'swap_short', 'stops_level_points', 'freeze_level_points']
RANGES = {'contract_size': (1000, 1e7), 'digits': (2, 6), 'volume_min': (0.001, 1), 'volume_step': (0.001, 1)}
SESS = [('Asia', 22, 7), ('London', 7, 12), ('London-NY overlap', 12, 16), ('New York', 16, 21), ('Rollover', 21, 22)]

def session(h):
    for n, a, b in SESS:
        if (a <= h < b) if a < b else (h >= a or h < b):
            return n

def pip_points(digits):
    return 10 if int(digits) in (3, 5) else 1

def main():
    issues, spec = [], {}
    rows = {r['symbol']: r for r in csv.DictReader(open(HERE / 'broker_intake.csv'))}
    for s in SYMS:
        r = rows.get(s, {}); out = {}
        for k, v in r.items():
            if k in ('symbol',): continue
            if v in ('', None): out[k] = {'value': None, 'status': 'MISSING'}; continue
            if k in NUM:
                try: v = float(v)
                except ValueError: issues.append(f'{s}.{k} not numeric'); out[k] = {'value': None, 'status': 'INVALID'}; continue
                lo, hi = RANGES.get(k, (-1e9, 1e9))
                if not lo <= v <= hi: issues.append(f'{s}.{k}={v} outside plausible range')
            out[k] = {'value': v, 'status': 'VERIFIED_ACCOUNT' if r.get('source') == 'MT5_SPECIFICATION_FUNDEDNEXT' else 'UNVERIFIED_SOURCE'}
        spec[s] = out
    acct = json.loads((HERE / 'account_intake.json').read_text())
    # commission resolution
    c = acct.get('C_commission_resolution') or {}; scen = 'UNRESOLVED_KEEP_C07_AND_C14'
    deals = acct.get('C1_history_deals') or []
    per = [abs(d['commission_usd']) / (d['volume_lots'] / 0.01) for d in deals if d.get('volume_lots')]
    if per:
        side = sum(per) / len(per)          # each deal line = one side (open or close)
        scen = 'C14' if abs(side - 0.07) < 0.005 else 'C07' if abs(side - 0.035) < 0.005 else f'OTHER_{side:.4f}_per_side_per_0.01'
        c = dict(c, source='C1_history_deals', usd_per_side_at_0p01=round(side, 4))
    elif c.get('usd_per_side_at_0p01') is not None and c.get('source'):
        v = float(c['usd_per_side_at_0p01']); scen = 'C14' if abs(v - 0.07) < 0.005 else 'C07' if abs(v - 0.035) < 0.005 else f'OTHER_{v:.4f}'
    # live spread samples (points -> pips using verified digits; else MISSING)
    live = {}
    for x in acct.get('P1_live_spread_samples') or []:
        d = spec.get(x['symbol'], {}).get('digits', {}).get('value')
        if d is None: issues.append(f"live sample {x['symbol']} needs digits"); continue
        h = datetime.strptime(x['utc'], '%Y-%m-%d %H:%M').hour
        live.setdefault((x['symbol'], session(h)), []).append(x['spread_points'] / pip_points(d))
    live_stats = {f'{k[0]}|{k[1]}': {'n': len(v), 'median_pips': sorted(v)[len(v) // 2], 'max_pips': max(v), 'label': 'LIVE_SAMPLE'} for k, v in live.items()}
    # optional historical tick exports, date-guarded
    hist = {}; refused = []
    for f in sorted(glob.glob(str(HERE / 'historical_ticks' / '*.csv'))):
        sym = Path(f).name.split('_')[0].upper(); ok = True; sp = {}
        with open(f, encoding='utf-8-sig', errors='replace') as fh:
            header = fh.readline().strip().replace('<', '').replace('>', '').split('\t')
            idx = {h: i for i, h in enumerate(header)}
            for line in fh:
                p = line.rstrip('\n').split('\t')
                try: t = datetime.strptime(p[idx['DATE']] + ' ' + p[idx['TIME']][:8], '%Y.%m.%d %H:%M:%S')
                except Exception: continue
                if not (datetime(2023, 1, 1) <= t <= datetime(2024, 12, 31, 23, 59, 59)):
                    ok = False; break
                try: b, a = float(p[idx['BID']]), float(p[idx['ASK']])
                except Exception: continue
                if b > 0 and a > 0: sp.setdefault(t.hour, []).append(a - b)    # prices discarded immediately
        if not ok:
            refused.append(Path(f).name); continue
        hist[Path(f).name] = {'sha256': hashlib.sha256(Path(f).read_bytes()).hexdigest(), 'symbol': sym,
                              'by_server_hour_median_price_units': {h: sorted(v)[len(v) // 2] for h, v in sorted(sp.items())}, 'label': 'HISTORICAL_BROKER'}
    req = ['contract_size', 'volume_min', 'volume_step', 'digits', 'swap_long', 'swap_short', 'margin_initial_rate']
    missing = [f'{s}.{k}' for s in SYMS for k in req if spec.get(s, {}).get(k, {}).get('status') != 'VERIFIED_ACCOUNT']
    acct_missing = [k for k in ('A1_account_type', 'A3_leverage', 'A4_deposit_currency', 'A5_server_utc_offset_hours') if acct.get(k) in (None, '')]
    gate_ready = not missing and not acct_missing and scen in ('C07', 'C14') and bool(live_stats or hist)
    out = dict(generated_utc=datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ'), gate_inputs_complete=gate_ready, commission_scenario=scen,
               commission_evidence=c, symbol_spec=spec, account={k: v for k, v in acct.items() if not k.startswith('_') and k not in ('C1_history_deals', 'P1_live_spread_samples')},
               live_spread_stats=live_stats, historical_broker_spreads=hist, refused_tick_files_outside_2023_2024=refused,
               missing_symbol_fields=missing, missing_account_fields=acct_missing, issues=issues)
    (HERE / 'verified_spec.json').write_text(json.dumps(out, indent=1, default=str))
    print('gate inputs complete:', gate_ready, '| commission:', scen, '| missing symbol fields:', len(missing), '| missing account fields:', acct_missing,
          '| live samples:', sum(v['n'] for v in live_stats.values()), '| tick files:', len(hist), 'refused:', refused)

if __name__ == '__main__':
    main()
