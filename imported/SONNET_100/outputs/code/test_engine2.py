"""Second deterministic synthetic-test suite for engine.py (quality gate). Expected values are computed BY HAND in comments, not by the engine.
Writes outputs/audit/engine_tests2.txt"""
import os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PIP, FMT, ROOT
import engine
from engine import sim_trade, run_signals, stats

def mk(rows, start=dt.datetime(2023, 3, 6, 10, 0)):
    d = {k: [] for k in ('t', 'dt', 'o', 'h', 'l', 'c', 'date')}
    t = start
    for k, (o, h, l, c, gap) in enumerate(rows):
        if k: t = t + dt.timedelta(minutes=15 + gap)
        d['dt'].append(t); d['t'].append(t.strftime(FMT)); d['date'].append(t.date())
        for key, v in zip('ohlc', (o, h, l, c)): d[key].append(v)
    n = len(rows); d['last_of_day'] = [i == n - 1 or d['date'][i + 1] != d['date'][i] for i in range(n)]
    return d
F = (1.1, 1.1, 1.1, 1.1, 0)
res = []
def check(name, cond, extra=''):
    res.append(f"{'PASS' if cond else 'FAIL'}  {name} {extra}")
    assert cond, name + ' ' + extra
near = lambda a, b, tol=1e-6: abs(a - b) < tol

# A1 BUY stop gap: fill bar flat, next bar OPENS 30 pips below the stop -> exit at that open minus slippage (worse than stop level)
d = mk([F, F, (1.0950, 1.0950, 1.0940, 1.0945, 0), F])   # entry = 1.1 + .8p + .1p = 1.10009 ; stop 20p -> 1.09809 ; open 1.0950 < stop
tr, _ = sim_trade(d, 'EURUSD', 0, 'BUY', 20, 40, 3, 'base')
check('A1 long stop gapped through fills at the worse open (-0.1p slip)', tr['reason'] == 'stop' and near(tr['exit'], 1.0950 - 0.1 * PIP), f"exit={tr['exit']}")
# A2 SELL stop gap on ask: open_bid 1.1050 -> ask open = 1.1050+0.8p ; fill = max(stop, ask open)+slip
d = mk([F, F, (1.1050, 1.1055, 1.1048, 1.1052, 0), F])  # entry = 1.1 - 0.1p = 1.09999 ; stop 20p -> 1.10199
tr, _ = sim_trade(d, 'EURUSD', 0, 'SELL', 20, 40, 3, 'base')
check('A2 short stop gapped through fills at ask open + slip', tr['reason'] == 'stop' and near(tr['exit'], 1.1050 + 0.8 * PIP + 0.1 * PIP), f"exit={tr['exit']}")
# A3 BUY target hit exactly: entry 1.10009, target 10p -> 1.10109; bar high 1.1012 -> exit at level, pips = +10 (no exit slip on limit)
d = mk([F, F, (1.1, 1.1012, 1.0999, 1.1005, 0)])
tr, _ = sim_trade(d, 'EURUSD', 0, 'BUY', 20, 10, 3, 'base')
check('A3 long target fills at limit level, net = +10p', tr['reason'] == 'target' and near(tr['pips'], 10.0, 1e-6), f"pips={tr['pips']}")
# A4 SELL target uses ASK low: entry 1.09999; target 10p -> 1.08999. Bid low 1.0895 + .8p = 1.08958 <= level -> hit; pips = +10
d = mk([F, F, (1.1, 1.1, 1.0895, 1.0899, 0)])
tr, _ = sim_trade(d, 'EURUSD', 0, 'SELL', 20, 10, 3, 'base')
check('A4 short target via ask low, net = +10p', tr['reason'] == 'target' and near(tr['pips'], 10.0, 1e-6), f"pips={tr['pips']}")
# A5 SELL target NOT hit when bid low alone reaches level but ask low does not: bid low 1.09895, ask low 1.09903 > target level 1.09899
d = mk([F, F, (1.1, 1.1, 1.09895, 1.0990, 0), F])
tr, _ = sim_trade(d, 'EURUSD', 0, 'SELL', 20, 10, 3, 'base')
check('A5 short target requires ask (bid+spread) to reach level', tr['reason'] != 'target', tr['reason'])
# A6 rollover spread doubling at broker hour 0 and 23 (and not at 10)
check('A6 spread x2 in hours 23 and 0, x1 otherwise', near(engine.spread_pips('EURUSD', dt.datetime(2023, 3, 6, 0, 15), 1.0), 1.6) and near(engine.spread_pips('EURUSD', dt.datetime(2023, 3, 6, 23, 45), 1.0), 1.6) and near(engine.spread_pips('EURUSD', dt.datetime(2023, 3, 6, 10, 0), 1.0), 0.8))
# A7 stress arithmetic on flat price: s15 BUY costs = 0.8*1.5 spread + 2*0.3 slip + 0.07/0.10 commission pips = 1.2+0.6+0.7 = 2.5
d = mk([F, F, F])
tr, _ = sim_trade(d, 'EURUSD', 0, 'BUY', 50, 50, 2, 's15')
check('A7 1.5x scenario flat-price cost = 2.5 pips', near(tr['pips'], -2.5, 1e-6), f"pips={tr['pips']}")
tr, _ = sim_trade(d, 'EURUSD', 0, 'BUY', 50, 50, 2, 's20')   # 1.6 + 1.0 + 1.4 = 4.0
check('A8 2x scenario flat-price cost = 4.0 pips', near(tr['pips'], -4.0, 1e-6), f"pips={tr['pips']}")
# A9 NZDUSD spread differs by pair: base flat BUY loses 1.6 + 0.2 = 1.8
tr, _ = sim_trade(d, 'NZDUSD', 0, 'BUY', 50, 50, 2, 'base')
check('A9 pair-specific spread (NZD 1.6p)', near(tr['pips'], -1.8, 1e-6), f"pips={tr['pips']}")
# A10 max_hold=1 exits at the CLOSE of the fill bar (never the signal bar)
d = mk([(1.1, 1.1, 1.1, 1.1, 0), (1.1000, 1.1005, 1.0998, 1.1004, 0), (1.2, 1.2, 1.2, 1.2, 0)])
tr, _ = sim_trade(d, 'EURUSD', 0, 'SELL', 50, 50, 1, 'base')   # entry 1.09999 ; exit ask close = 1.1004+.8p+.1p = 1.10049
check('A10 hold=1 exits at fill-bar close (ask+slip for short)', tr['exit_i'] == 1 and near(tr['exit'], 1.1004 + 0.9 * PIP), f"exit={tr['exit']} exit_i={tr['exit_i']}")
# A11 run_signals overlap exactness: fill at exit_i+1 is allowed, fill at exit_i is not
ctx = {'EURUSD': mk([F] * 12)}
tr, sk = run_signals(ctx, [('EURUSD', 0, 'BUY', 50, 50, 3), ('EURUSD', 3, 'BUY', 50, 50, 3), ('EURUSD', 4, 'BUY', 50, 50, 3)], 'base')
# first: fill 1, exit_i 3. signal i=3 -> fill 4 > 3 -> allowed (exit 6). signal i=4 -> fill 5 <= 6 -> skipped.
check('A11 overlap boundary (fill == exit+1 allowed, earlier skipped)', len(tr) == 2 and sk.get('overlap') == 1, f"{len(tr)} {sk}")
# A12 different symbols may be open concurrently
ctx = {'EURUSD': mk([F] * 8), 'GBPUSD': mk([F] * 8)}
tr, sk = run_signals(ctx, [('EURUSD', 0, 'BUY', 50, 50, 5), ('GBPUSD', 0, 'BUY', 50, 50, 5)], 'base')
check('A12 independent per-symbol position limit', len(tr) == 2 and not sk)
# A13 accounting: stats() on two hand-made trades. pips +10 (usd 1.0) and -4 (usd -0.4): net 0.6, PF 2.5, win 50%
def T(p, day, ex): return {'sym': 'EURUSD', 'fill_year': 2023, 'fill_time': '2023.03.06 10:00:00', 'pips': p, 'usd': p * 0.1, 'date_exit': ex, 'mtm': []}
d1, d2 = dt.date(2023, 3, 6), dt.date(2023, 3, 7)
st = stats({}, [T(10, d1, d1), T(-4, d2, d2)])
check('A13 stats net/PF/win', near(st['usd'], 0.6) and near(st['pf'], 2.5) and near(st['win'], 0.5), str({k: st[k] for k in ('usd', 'pf', 'win')}))
# A14 drawdown with floating mtm: realised +1.0 on d1; trade open overnight floating -3.0 USD at d2 end then exits -3.0 on d3.
tA = {'sym': 'EURUSD', 'fill_year': 2023, 'fill_time': '2023.03.06 10:00:00', 'pips': 10, 'usd': 1.0, 'date_exit': d1, 'mtm': []}
d3 = dt.date(2023, 3, 8)
tB = {'sym': 'EURUSD', 'fill_year': 2023, 'fill_time': '2023.03.06 12:00:00', 'pips': -30, 'usd': -3.0, 'date_exit': d3, 'mtm': [(d2, -30)]}
st = stats({}, [tA, tB])   # equity: d1 +1.0 ; d2 = 1.0 + (-3.0 floating) = -2.0 ; d3 = -2.0 => max DD = 3.0 (peak 1.0 -> trough -2.0)
check('A14 daily floating equity drawdown = 3.00 USD', near(st['maxdd_usd'], 3.0), f"dd={st['maxdd_usd']}")
# A15 determinism: same inputs -> identical outputs
d = mk([F, (1.1, 1.103, 1.099, 1.1, 0), (1.1, 1.1, 1.1, 1.1, 0)])
a, _ = sim_trade(d, 'EURUSD', 0, 'BUY', 20, 20, 3, 'base'); b, _ = sim_trade(d, 'EURUSD', 0, 'BUY', 20, 20, 3, 'base')
check('A15 deterministic', a == b)
# A16 weekend/holiday gap: gap_flat exit price is previous bar close (bid), no gap P&L inherited
rows = [F, F, (1.1010, 1.1010, 1.1010, 1.1010, 0), (1.0000, 1.0000, 1.0000, 1.0000, 3000), F]
d = mk(rows)
tr, _ = sim_trade(d, 'EURUSD', 0, 'BUY', 50, 500, 4, 'base')
check('A16 position flattened before gap (gap move not inherited) -- NOTE optimistic for stops (see audit)', tr['reason'] == 'gap_flat' and tr['exit_i'] == 2 and tr['pips'] > 0, f"pips={tr['pips']:.2f}")
open(os.path.join(ROOT, 'outputs', 'audit', 'engine_tests2.txt'), 'w').write("\n".join(res) + "\n")
print("\n".join(res))
