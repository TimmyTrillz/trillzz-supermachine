"""INDEPENDENT re-implementation of the primary M03 TOUCH diagnostic (own CSV parsing, integer price points, no shared code with m03_lib/strategies1/engine).
Compares counts and means against phase5_data/m03_events_primary.csv. Writes phase5_data/m03_verify.json"""
import csv, os, json, datetime as dt
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); OUT = os.path.join(ROOT, 'outputs')
SPREAD = {'EURUSD': 0.8, 'GBPUSD': 1.1, 'AUDUSD': 1.1, 'NZDUSD': 1.6}
def run(offset):
    ev = []
    for sym in SPREAD:
        rows = []
        for r in csv.DictReader(open(os.path.join(ROOT, 'DATA', f'{sym}_M15_BID_DEV_ONLY.csv'))):
            rows.append((dt.datetime.strptime(r['broker_time'], '%Y.%m.%d %H:%M:%S'), round(float(r['open_bid']) * 1e5), round(float(r['high_bid']) * 1e5), round(float(r['low_bid']) * 1e5), round(float(r['close_bid']) * 1e5)))
        n = len(rows); last_exit = -1; first = next(i for i in range(n) if rows[i][0] >= dt.datetime(2023, 1, 1))
        for i in range(max(first, 1), n - 9):
            t, o, h, l, c = rows[i]
            if not (16 <= t.hour < 23) or t - rows[i - 1][0] != dt.timedelta(minutes=15): continue
            pc = rows[i - 1][4]; lo_k = -((-(l - 10 - offset * 10)) // 500); hi_k = (h + 10 - offset * 10) // 500
            for k in range(lo_k, hi_k + 1):
                L = offset * 10 + 500 * k; side = None
                if pc < L - 10:
                    if h < L - 10 or l > L + 10: continue
                    if h <= L + 10: side = 'SELL'
                elif pc > L + 10:
                    if l > L + 10 or h < L - 10: continue
                    if l >= L - 10: side = 'BUY'
                else: continue
                if side is None: continue
                f = i + 1; x = f + 7
                if x >= n or rows[x][0] - rows[f][0] != dt.timedelta(minutes=105): continue
                if f <= last_exit: continue
                last_exit = x
                gross = ((rows[f][1] - rows[x][4]) if side == 'SELL' else (rows[x][4] - rows[f][1])) / 10.0
                te = rows[f][0] if side == 'BUY' else rows[x][0]
                sp = SPREAD[sym] * (2 if te.hour in (23, 0) else 1) + 0.2
                ev.append((sym, t.strftime('%Y.%m.%d %H:%M:%S'), side, gross, sp, gross - sp, t.year))
    return ev
rnd = run(0)
ctl = run(14) + run(26) + run(39)
main = [r for r in csv.DictReader(open(os.path.join(OUT, 'phase5_data', 'm03_events_primary.csv')))]
mr = [r for r in main if r['group'] == 'round']; mc = [r for r in main if r['group'] == 'control']
def m(x): return sum(x) / len(x)
res = {'independent_n_round': len(rnd), 'main_n_round': len(mr), 'independent_n_control': len(ctl), 'main_n_control': len(mc),
       'independent_gross_mean': m([e[3] for e in rnd]), 'main_gross_mean': m([float(r['gross']) for r in mr]),
       'independent_net_mean': m([e[5] for e in rnd]), 'main_net_mean': m([float(r['net']) for r in mr]),
       'independent_control_gross_mean': m([e[3] for e in ctl]), 'main_control_gross_mean': m([float(r['gross']) for r in mc]),
       'same_event_set_round': {(e[0], e[1], e[2]) for e in rnd} == {(r['sym'], r['time'], r['side']) for r in mr},
       'same_event_set_control': {(e[0], e[1], e[2]) for e in ctl} == {(r['sym'], r['time'], r['side']) for r in mc}}
res['all_match'] = (res['independent_n_round'] == res['main_n_round'] and res['independent_n_control'] == res['main_n_control'] and abs(res['independent_gross_mean'] - res['main_gross_mean']) < 1e-3 and abs(res['independent_net_mean'] - res['main_net_mean']) < 1e-3
                   and abs(res['independent_control_gross_mean'] - res['main_control_gross_mean']) < 1e-3 and res['same_event_set_round'] and res['same_event_set_control'])
res['same_event_set_round'] = bool(res['same_event_set_round']); res['same_event_set_control'] = bool(res['same_event_set_control'])
json.dump(res, open(os.path.join(OUT, 'phase5_data', 'm03_verify.json'), 'w'), indent=1); print(json.dumps(res, indent=1))
