"""Synthetic-bar unit tests for engine.sim_trade. Writes outputs/ENGINE_TESTS.txt"""
import os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import PIP, FMT, ROOT
import engine

def mk(rows, start=dt.datetime(2023, 3, 6, 10, 0)):
    d = {k: [] for k in ('t', 'dt', 'o', 'h', 'l', 'c', 'date', 'last_of_day')}
    for k, (o, h, l, c, gap) in enumerate(rows):
        start = start + dt.timedelta(minutes=15 + gap) if k else start
        d['dt'].append(start); d['t'].append(start.strftime(FMT)); d['date'].append(start.date())
        for key, v in zip('ohlc', (o, h, l, c)): d[key].append(v)
    n = len(rows); d['last_of_day'] = [i == n - 1 or d['date'][i + 1] != d['date'][i] for i in range(n)]
    return d

res = []
def check(name, cond, extra=''):
    res.append(f"{'PASS' if cond else 'FAIL'}  {name} {extra}"); assert cond, name

sp = engine.SPREAD['EURUSD'] * PIP
# T1: BUY fills at NEXT bar open + spread + slippage (bar0 = signal bar, bar1 = fill bar)
d = mk([(1.1000, 1.1010, 1.0990, 1.1005, 0), (1.1020, 1.1022, 1.1018, 1.1021, 0), (1.1021, 1.1022, 1.1020, 1.1021, 0)])
tr, _ = engine.sim_trade(d, 'EURUSD', 0, 'BUY', 20, 20, 2, 'base')
check('T1 buy entry uses next-bar open (not signal close)', abs(tr['entry'] - (1.1020 + sp + 0.1 * PIP)) < 1e-9, f"entry={tr['entry']}")
# T2: stop and target both inside the same bar -> stop wins (conservative)
d = mk([(1.1, 1.1, 1.1, 1.1, 0), (1.1, 1.1003, 1.1, 1.1, 0), (1.1, 1.1050, 1.0950, 1.1, 0)])
tr, _ = engine.sim_trade(d, 'EURUSD', 0, 'BUY', 20, 20, 3, 'base')
check('T2 stop priority when both hit in one bar', tr['reason'] == 'stop', tr['reason'])
# T3: SELL stop is triggered by ASK (bid high + spread)
d = mk([(1.1, 1.1, 1.1, 1.1, 0), (1.1000, 1.1000, 1.1000, 1.1000, 0), (1.1000, 1.10195, 1.0999, 1.1, 0)])
tr, _ = engine.sim_trade(d, 'EURUSD', 0, 'SELL', 20, 50, 3, 'base')   # entry 1.09999, stop level 1.10199 on ask; bid high 1.10195 alone would NOT hit, +0.8p spread does
check('T3 short stop triggers on ask = bid high + spread', tr['reason'] == 'stop', tr['reason'])
# T4: round-trip cost on flat price: BUY entering/exiting at same bid pays ~ spread + 2 slips
d = mk([(1.1, 1.1, 1.1, 1.1, 0), (1.1, 1.1, 1.1, 1.1, 0), (1.1, 1.1, 1.1, 1.1, 0)])
tr, _ = engine.sim_trade(d, 'EURUSD', 0, 'BUY', 50, 50, 2, 'base')
check('T4 flat-price buy loses spread+2*slip', abs(tr['pips'] + (0.8 + 0.2)) < 1e-6, f"pips={tr['pips']:.3f}")
tr, _ = engine.sim_trade(d, 'EURUSD', 0, 'SELL', 50, 50, 2, 'base')
check('T5 flat-price sell loses spread+2*slip', abs(tr['pips'] + (0.8 + 0.2)) < 1e-6, f"pips={tr['pips']:.3f}")
# T6: hold limit
d = mk([(1.1, 1.1, 1.1, 1.1, 0)] * 6)
tr, _ = engine.sim_trade(d, 'EURUSD', 0, 'BUY', 50, 50, 3, 'base')
check('T6 time exit at close of fill bar + hold-1', tr['reason'] == 'time' and tr['exit_i'] == 3, f"exit_i={tr['exit_i']}")
# T7: gap > 1h forces flat before the gap
rows = [(1.1, 1.1, 1.1, 1.1, 0)] * 3 + [(1.1, 1.1, 1.1, 1.1, 300)] + [(1.1, 1.1, 1.1, 1.1, 0)] * 2
d = mk(rows)
tr, _ = engine.sim_trade(d, 'EURUSD', 0, 'BUY', 50, 50, 5, 'base')
check('T7 flat before >1h gap', tr['reason'] == 'gap_flat' and tr['exit_i'] == 2, str(tr['reason']))
# T8: signal bar followed by gap -> no trade
rows = [(1.1, 1.1, 1.1, 1.1, 0), (1.1, 1.1, 1.1, 1.1, 300), (1.1, 1.1, 1.1, 1.1, 0)]
d = mk(rows)
tr, why = engine.sim_trade(d, 'EURUSD', 0, 'BUY', 50, 50, 1, 'base')
check('T8 no fill when next bar is not the next 15m candle', tr is None and why == 'gap_after_signal_bar', str(why))
# T9: overlap handling: second signal while first open is skipped
ctx = {'EURUSD': mk([(1.1, 1.1, 1.1, 1.1, 0)] * 10)}
trades, skips = engine.run_signals(ctx, [('EURUSD', 0, 'BUY', 50, 50, 4), ('EURUSD', 2, 'BUY', 50, 50, 4), ('EURUSD', 5, 'BUY', 50, 50, 2)], 'base')
check('T9 overlapping signal skipped, later signal taken', len(trades) == 2 and skips.get('overlap') == 1, f"{len(trades)} {skips}")
open(os.path.join(ROOT, 'outputs', 'ENGINE_TESTS.txt'), 'w').write("\n".join(res) + "\n")
print("\n".join(res))
