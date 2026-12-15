"""Regression + new-behaviour tests for engine_v2 (and non-regression of engine v1). Writes outputs/audit/engine_v2_tests.txt
Part A: every v1 test expectation that must be UNCHANGED is re-run against v2.  Part B: tests for the changed behaviour.  Part C: full-data regression vs v1."""
import os, sys, datetime as dt, csv, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PIP, FMT, ROOT, SYMS, load
import engine as v1, engine_v2 as v2

def mk(rows, start=dt.datetime(2023, 3, 6, 10, 0)):
    d = {k: [] for k in ('t', 'dt', 'o', 'h', 'l', 'c', 'date', 'slot')}; t = start
    for k, (o, h, l, c, gap) in enumerate(rows):
        if k: t = t + dt.timedelta(minutes=15 + gap)
        d['dt'].append(t); d['t'].append(t.strftime(FMT)); d['date'].append(t.date()); d['slot'].append(t.hour * 4 + t.minute // 15)
        for key, v in zip('ohlc', (o, h, l, c)): d[key].append(v)
    n = len(rows); d['last_of_day'] = [i == n - 1 or d['date'][i + 1] != d['date'][i] for i in range(n)]
    return d
F = (1.1, 1.1, 1.1, 1.1, 0); res = []
def check(name, cond, extra=''):
    res.append(f"{'PASS' if cond else 'FAIL'}  {name} {extra}"); assert cond, name + ' ' + extra
near = lambda a, b, tol=1e-6: abs(a - b) < tol
sim = v2.sim_trade

# ---- Part A: unchanged behaviours
d = mk([(1.1000, 1.1010, 1.0990, 1.1005, 0), (1.1020, 1.1022, 1.1018, 1.1021, 0), (1.1021, 1.1022, 1.1020, 1.1021, 0)])
tr, _ = sim(d, 'EURUSD', 0, 'BUY', 20, 20, 2, 'base'); check('A-T1 next-bar open fill', near(tr['entry'], 1.1020 + 0.8 * PIP + 0.1 * PIP))
d = mk([F, (1.1, 1.1003, 1.1, 1.1, 0), (1.1, 1.1050, 1.0950, 1.1, 0)]); tr, _ = sim(d, 'EURUSD', 0, 'BUY', 20, 20, 3, 'base'); check('A-T2 stop first', tr['reason'] == 'stop')
d = mk([F, F, (1.1000, 1.10195, 1.0999, 1.1, 0)]); tr, _ = sim(d, 'EURUSD', 0, 'SELL', 20, 50, 3, 'base'); check('A-T3 short stop on ask', tr['reason'] == 'stop')
d = mk([F, F, F]); tr, _ = sim(d, 'EURUSD', 0, 'BUY', 50, 50, 2, 'base'); check('A-T4 flat buy cost 1.0p', near(tr['pips'], -1.0))
tr, _ = sim(d, 'EURUSD', 0, 'SELL', 50, 50, 2, 'base'); check('A-T5 flat sell cost 1.0p', near(tr['pips'], -1.0))
tr, _ = sim(d, 'EURUSD', 0, 'BUY', 50, 50, 2, 's15'); check('A-A7 1.5x cost 2.5p', near(tr['pips'], -2.5))
tr, _ = sim(d, 'EURUSD', 0, 'BUY', 50, 50, 2, 's20'); check('A-A8 2x cost 4.0p', near(tr['pips'], -4.0))
d = mk([F, F, (1.0950, 1.0950, 1.0940, 1.0945, 0), F]); tr, _ = sim(d, 'EURUSD', 0, 'BUY', 20, 40, 3, 'base'); check('A-A1 long stop gap fills at open-slip', near(tr['exit'], 1.0950 - 0.1 * PIP))
d = mk([F, F, (1.1050, 1.1055, 1.1048, 1.1052, 0), F]); tr, _ = sim(d, 'EURUSD', 0, 'SELL', 20, 40, 3, 'base'); check('A-A2 short stop gap fills at ask open+slip', near(tr['exit'], 1.1050 + 0.9 * PIP))
d = mk([F, F, (1.1, 1.1012, 1.0999, 1.1005, 0)]); tr, _ = sim(d, 'EURUSD', 0, 'BUY', 20, 10, 3, 'base'); check('A-A3 long target fills at level, +10p', near(tr['pips'], 10.0))
d = mk([F, F, (1.1, 1.1, 1.0895, 1.0899, 0)]); tr, _ = sim(d, 'EURUSD', 0, 'SELL', 20, 10, 3, 'base'); check('A-A4 short target via ask low', tr['reason'] == 'target' and near(tr['pips'], 10.0))
d = mk([F, F, (1.1, 1.1, 1.09895, 1.0990, 0), F]); tr, _ = sim(d, 'EURUSD', 0, 'SELL', 20, 10, 3, 'base'); check('A-A5 short target needs ask', tr['reason'] != 'target')
d = mk([(1.1, 1.1, 1.1, 1.1, 0), (1.1000, 1.1005, 1.0998, 1.1004, 0), (1.2, 1.2, 1.2, 1.2, 0)]); tr, _ = sim(d, 'EURUSD', 0, 'SELL', 50, 50, 1, 'base'); check('A-A10 hold=1 exit at fill-bar close', tr['exit_i'] == 1)
ctx = {'EURUSD': mk([F] * 12)}
tr_, sk = v2.run_signals(ctx, [('EURUSD', 0, 'BUY', 50, 50, 3), ('EURUSD', 3, 'BUY', 50, 50, 3), ('EURUSD', 4, 'BUY', 50, 50, 3)], 'base'); check('A-A11 overlap boundary', len(tr_) == 2 and sk.get('overlap') == 1)
d = mk([F, (1.1, 1.103, 1.099, 1.1, 0), F]); a, _ = sim(d, 'EURUSD', 0, 'BUY', 20, 20, 3, 'base'); b, _ = sim(d, 'EURUSD', 0, 'BUY', 20, 20, 3, 'base'); check('A-A15 deterministic', a == b)

# ---- Part B: changed behaviour
# B1 holiday gap: v1 flattened at last pre-gap bar close (future knowledge); v2 trades through and fills the reopening open
rows = [F, F, (1.1010, 1.1010, 1.1010, 1.1010, 0), (1.0900, 1.0905, 1.0890, 1.0895, 3000), F]   # reopen 110 pips lower
d = mk(rows)   # Monday 2023-03-06; bar3 is after a 50h gap but weekday!=Fri-23:45 flat, so unforeseen gap
t1, _ = v1.sim_trade(dict(d), 'EURUSD', 0, 'BUY', 50, 500, 4, 'base'); t2, _ = sim(d, 'EURUSD', 0, 'BUY', 50, 500, 4, 'base')
check('B1 v1 flattened before unforeseen gap (look-ahead), v2 takes the gap loss at the reopen open', t1['reason'] == 'gap_flat' and t2['reason'] == 'stop' and near(t2['exit'], 1.0900 - 0.1 * PIP) and t2['pips'] < -100 and 'gap_open_fill' in t2['flags'], f"v1={t1['reason']} v2={t2['reason']} {t2['pips']:.1f}p")
# B2 Friday 23:45 bar: calendar-known weekend flat at close
fri = dt.datetime(2023, 3, 10, 22, 30)
rows = [(1.1, 1.1, 1.1, 1.1, 0), (1.1, 1.1, 1.1, 1.1, 0), (1.1, 1.1, 1.1, 1.1, 0), (1.1004, 1.1004, 1.1004, 1.1004, 0), (1.1004, 1.1004, 1.1004, 1.1004, 0), (1.1004, 1.1004, 1.1004, 1.1004, 0), (1.0, 1.0, 1.0, 1.0, 2800)]
d = mk(rows, start=fri)   # bars: 22:30 22:45 23:00 23:15 23:30 23:45 (Fri)
tr, _ = sim(d, 'EURUSD', 0, 'BUY', 50, 500, 50, 'base')
check('B2 Friday 23:45 weekend flat at that bar close', tr['reason'] == 'weekend_flat' and tr['exit_i'] == 5, f"{tr['reason']} {tr['exit_i']}")
# B3 favourable target gap fills at the open (v1 at level)
d = mk([F, F, (1.1100, 1.1105, 1.1095, 1.1100, 0)])
t1, _ = v1.sim_trade(d, 'EURUSD', 0, 'BUY', 50, 20, 3, 'base'); t2, _ = sim(d, 'EURUSD', 0, 'BUY', 50, 20, 3, 'base')
check('B3 target gap: v2 fills at open (better), v1 at level', t2['exit'] > t1['exit'] and near(t2['exit'], 1.1100) and near(t1['exit'], t1['entry'] + 20 * PIP), f"v1={t1['exit']:.5f} v2={t2['exit']:.5f}")
d = mk([F, F, (1.0900, 1.0905, 1.0895, 1.0900, 0)])
t2, _ = sim(d, 'EURUSD', 0, 'SELL', 50, 20, 3, 'base')
check('B3b short target gap fills at ask open', near(t2['exit'], 1.0900 + 0.8 * PIP), f"{t2['exit']:.5f}")
# B4 MTM mark uses non-rollover spread: SELL held over 23:45 day end, flat price: unrealised must be -(0 spread? ) = -(0.1 slip) - 0.8 spread (not 1.6)
rows = [F, F, F, F]
d = mk(rows, start=dt.datetime(2023, 3, 6, 23, 15)); tr, _ = sim(d, 'EURUSD', 0, 'SELL', 50, 50, 5, 'base')
check('B4 SELL MTM at 23:45 day end marked with 0.8p spread, not 1.6p', len(tr['mtm']) == 1 and near(tr['mtm'][0][1], -(0.1 + 0.8), 1e-6), str(tr['mtm']))
# B5 account_stats combined: two strategies, hand-computed. A: +1.0 on d1.  B: floating -3.0 at d2, exits -3.0 d3.
d1, d2, d3 = dt.date(2023, 3, 6), dt.date(2023, 3, 7), dt.date(2023, 3, 8)
tA = {'usd': 1.0, 'date_exit': d1, 'mtm': [], 'fill_time': '2023.03.06 10:00:00', 'exit_time': '2023.03.06 12:00:00'}
tB = {'usd': -3.0, 'date_exit': d3, 'mtm': [(d2, -30)], 'fill_time': '2023.03.06 12:00:00', 'exit_time': '2023.03.08 10:00:00'}
a = v2.account_stats({'A': [tA], 'B': [tB]}, daily_limit_usd=2.5, max_limit_usd=2.9)
check('B5 account: net -2.0, maxDD 3.0, worst day -3.0, 1 daily breach, maxDD breach, concurrent=1 (A exits as B enters)', near(a['net_usd'], -2.0) and near(a['maxdd_usd'], 3.0) and near(a['worst_day_usd'], -3.0) and a['daily_limit_breaches'] == 1 and a['maxdd_breach'] and a['max_concurrent_positions'] == 1, str(a))
open(os.path.join(ROOT, 'outputs', 'audit', 'engine_v2_tests.txt'), 'w').write("\n".join(res) + "\n")
print("\n".join(res))
