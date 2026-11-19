"""Independent reconciliation of committed evidence/d1-protected-results.json (no raw data)."""
import json, sys
from collections import Counter
from datetime import date
from decimal import Decimal as D
r = json.load(open(sys.argv[1]), parse_float=D)
def check(name, x, cap):
    T = x['trades']; B = x['blocked']
    eq = D(5000); peak = eq; dd = D(0); bad = []
    for t in T:
        pnl = D(t['pnl_usd']); eq += pnl
        if eq != D(t['equity_usd']): bad.append(('equity', t['session']))
        peak = max(peak, eq); dd = max(dd, peak - eq)
        s, g = date.fromisoformat(t['session']), date.fromisoformat(t['signal'])
        if not g < s: bad.append(('signal_not_before_entry', t['session']))
        if s.month != g.month: bad.append(('signal_other_month', t['session']))
        if t['units_aud'] % 1000 or t['units_aud'] > 2000: bad.append(('units', t['session']))
        if cap == 1000 and t['units_aud'] != 1000: bad.append(('units_cap', t['session']))
    m = x['metrics']; net = sum((D(t['pnl_usd']) for t in T), D(0))
    gw = sum((D(t['pnl_usd']) for t in T if D(t['pnl_usd']) > 0), D(0)); gl = -sum((D(t['pnl_usd']) for t in T if D(t['pnl_usd']) < 0), D(0))
    agree = (len(T) == m['trades'] and net == D(m['net_usd']) and dd == D(m['closed_drawdown_usd'])
             and (gl == 0 or abs(gw/gl - D(m['profit_factor'])) < D('1e-20')))
    wk = Counter(date.fromisoformat(t['session']).strftime('%a') for t in T)
    breaches = [(t['session'], t['breach']) for t in T if t['breach']]
    halted_after = None
    if breaches: halted_after = breaches[0][0]
    later = [t for t in T if halted_after and t['session'] > halted_after]
    yrs = Counter(t['session'][:4] for t in T)
    print(f"{name:14} trades={len(T):2} net={net} dd={dd} end={eq} metrics_agree={agree} problems={bad or 'none'}")
    print(f"{'':14} years={dict(yrs)} weekdays={dict(wk)} blocked={len(B)} reasons={dict(Counter(b['reason'] for b in B))}")
    print(f"{'':14} breaches={breaches} trades_after_first_breach={len(later)} signals_total={len(T)+len(B)}")
    return T
mt = r['month_end']
th = check('1000/2/thresh', mt['1000/2/False'], 1000)
ad = check('1000/2/adverse', mt['1000/2/True'], 1000)
for k in ('1000/5/False','1000/5/True','1500/2/False','1500/2/True','2000/2/False','2000/2/True','1500/5/False','2000/5/False'):
    check(k, mt[k], int(k.split('/')[0]))
# matched-path check: adverse vs threshold first trades share signal and pnl unless a stop was hit
same = sum(1 for a, b in zip(th, ad) if a['session'] == b['session'])
diff = [(a['session'], a['pnl_usd'], b['pnl_usd']) for a, b in zip(th, ad) if a['pnl_usd'] != b['pnl_usd']]
print('adverse vs threshold: same sessions', same, 'of', len(ad), '; pnl differs on', diff)
print('2018-19 thresh net', sum(D(t['pnl_usd']) for t in th if t['session'] < '2020'), ' 2020 net', sum(D(t['pnl_usd']) for t in th if t['session'] >= '2020'), 'n2020', sum(1 for t in th if t['session']>='2020'))
x = r['protected_frozen_diagnostic']; check('shock_fade', x, 1000)
print('1500 units 2000AUD count', sum(1 for t in mt['1500/2/False']['trades'] if t['units_aud']==2000))
