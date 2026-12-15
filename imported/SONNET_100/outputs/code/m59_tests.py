"""Unit tests for m59_lib (run BEFORE the frozen test). Writes outputs/m59_unit_tests.txt"""
import os, sys, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import m59_lib as L
res = []
def check(name, cond, detail=''):
    res.append(('PASS ' if cond else 'FAIL ') + name + ' ' + str(detail)); assert cond, name
D = dt.date; T = dt.datetime
# fixed-time anchors: 09:00 server = 08:00 Frankfurt, 15:15 = 14:15 Frankfurt, 18:00 = 16:00 London, winter and summer
for d in (D(2016, 1, 13), D(2016, 7, 13), D(2016, 3, 16), D(2016, 11, 2)):
    u = L.server_to_utc(T.combine(d, dt.time(18))); london = u + (L.H if L.eu_summer(u) else dt.timedelta(0))
    check(f'18:00 server is 16:00 London on {d}', london.time() == dt.time(16), london)
    u2 = L.server_to_utc(T.combine(d, dt.time(15, 15))); fr = u2 + (2 * L.H if L.eu_summer(u2) else L.H)
    check(f'15:15 server is 14:15 Frankfurt (ECB fix) on {d}', fr.time() == dt.time(14, 15), fr)
# leg L exit bar: normal weeks 23:45, US/EU mismatch weeks 22:45 (2015-2017 calendars)
cases = {D(2015, 3, 10): 22, D(2015, 3, 27): 22, D(2015, 3, 30): 23, D(2015, 10, 27): 22, D(2015, 11, 2): 23, D(2016, 3, 14): 22, D(2016, 3, 25): 22, D(2016, 3, 28): 23,
         D(2016, 10, 31): 22, D(2016, 11, 4): 22, D(2016, 11, 7): 23, D(2017, 3, 13): 22, D(2017, 3, 24): 22, D(2017, 3, 27): 23, D(2017, 10, 30): 22, D(2017, 11, 3): 22,
         D(2017, 11, 6): 23, D(2017, 1, 10): 23, D(2017, 7, 10): 23}
for d, h in cases.items():
    t = L.leg_l_exit_bar(d)
    check(f'leg L exit bar on {d} is {h}:45', t == T.combine(d, dt.time(h, 45)), t)
check('NY time of 23:45-bar close in January is 17:00', L.utc_to_ny(L.server_to_utc(T(2016, 1, 13, 0, 0) + dt.timedelta(days=1))).time() == dt.time(17))
# fail-closed rules on synthetic bars
def mk(times):
    bars = {t: (1.1, 1.1, 1.1, 1.1) for t in times}; ts = sorted(bars); return bars, ts, {t: i for i, t in enumerate(ts)}
d = D(2016, 1, 13); full = [T.combine(d, dt.time(9)) + k * L.M15 for k in range(25)]
check('complete window gives a leg', L.leg(mk(full), 'EURUSD', full[0], full[24], 'SELL')[0] is not None)
check('missing entry bar -> no leg (fail closed)', L.leg(mk(full[1:]), 'EURUSD', full[0], full[24], 'SELL')[1] == 'entry_missing')
lg, _ = L.leg(mk(full[:24] + [full[24] + L.M15]), 'EURUSD', full[0], full[24], 'SELL')
check('missing exit bar -> first later bar open, flagged late', lg['exit_late'] and lg['exit_t'] == full[24] + L.M15)
check('gap > 1h inside window -> dropped', L.leg(mk(full[:5] + full[10:]), 'EURUSD', full[0], full[24], 'SELL')[1] == 'window_gap')
# costs
b = {T(2016, 1, 13, 18): (1.1000, 1.1, 1.1, 1.1), T(2016, 1, 13, 18, 15): (1.1, 1.1, 1.1, 1.1010)}
data = (b, sorted(b), {t: i for i, t in enumerate(sorted(b))})
lg, _ = L.leg(data, 'EURUSD', T(2016, 1, 13, 18), T(2016, 1, 13, 18, 15), 'BUY')
check('BUY gross +10.0 pips; C14 cost = 0.8 + 0.2 + 1.4 = 2.4', abs(lg['gross'] - 10.0) < 1e-6 and abs(L.leg_costs(lg, 'C14') - 2.4) < 1e-9, (lg['gross'], L.leg_costs(lg, 'C14')))
check('stress cost = 1.2 + 0.6 + 1.4 = 3.2', abs(L.leg_costs(lg, 'STRESS') - 3.2) < 1e-9)
open(os.path.join(L.ROOT, 'm59_unit_tests.txt'), 'w').write('\n'.join(res) + '\n'); print('\n'.join(res)); print(len(res), 'checks passed')
