"""Tests for execspec + accountsim. Run: python -I test_execution.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd
import execspec as E
import accountsim as A

def close(a, b, tol=1e-6, msg=''):
    assert abs(a - b) <= tol, f'{msg}: {a} != {b}'

def test_pip_and_notional():
    close(E.usd_per_pip('AUDUSD', 0.65, 0.01), 0.10, msg='AUD pip')
    close(E.usd_per_pip('USDJPY', 112.17, 0.01), 10 / 112.17, msg='JPY pip = 10 JPY / price')
    close(E.notional_usd('AUDUSD', 0.65, 0.01), 650.0, msg='AUD notional')
    close(E.notional_usd('USDJPY', 150.0, 0.01), 1000.0, msg='USDJPY notional is USD units')
    close(E.notional_usd('EURUSD', 1.10, 0.01), 1100.0, msg='EUR notional')

def test_commission_scenarios():
    close(E.commission_usd(0.01, 'C07'), 0.07, msg='C07 round trip')
    close(E.commission_usd(0.01, 'C14'), 0.14, msg='C14 round trip')
    close(E.commission_usd(0.02, 'C14', sides=1), 0.14, msg='0.02 lot one side')

def test_caps_P0():
    assert E.P0.approved and E.P0.max_gross_notional_usd == 1000 and E.P0.max_nominal_stop_risk_usd == 12.5
    assert E.max_lots('EURUSD', 1.10, 20, 10) == 0.0, 'EURUSD 0.01 breaches $1,000 notional'
    assert E.max_lots('AUDUSD', 0.65, 20, 10) == 0.01, 'AUD: only 0.01 fits (0.02 = $1,300)'
    assert E.max_lots('USDJPY', 150.0, 20, 2) == 0.01, 'USDJPY 0.01 = exactly $1,000: fits alone'
    assert E.max_lots('USDJPY', 150.0, 20, 2, open_gross_notional_usd=1.0) == 0.0, 'not with anything else open'
    assert E.max_lots('AUDUSD', 0.65, 125, 10) == 0.0, '125-pip stop + costs > $12.50'
    h = E.hypothetical_policy('H', max_gross_notional_usd=5000)
    assert not h.approved and h.name.endswith('NOT_APPROVED')

def test_round_trip_cost_itemised():
    c = E.round_trip_cost('AUDUSD', 0.65, 0.01, 10, 'C14', spread_constant=1.0)
    close(c['spread_usd'], 0.10, msg='1 pip spread'); close(c['slippage_usd'], 0.02, msg='2 x 0.1 pip'); close(c['commission_usd'], 0.14, msg='C14')
    close(c['total_pips'], 2.6, msg='total pips: 1.0 spread + 0.2 slippage + 1.4 commission')

def bars(rows, start='2024-01-03 10:00'):
    idx = pd.date_range(start, periods=len(rows), freq='15min')
    return pd.DataFrame(rows, columns=['open', 'high', 'low', 'close'], index=idx).assign(spread_pips=1.0)

def test_sim_stop_first_and_costs():
    b = {'AUDUSD': bars([(0.6500, 0.6501, 0.6499, 0.6500), (0.6500, 0.6530, 0.6470, 0.6500), (0.65, 0.65, 0.65, 0.65)])}
    it = A.Intent('t1', 'AUDUSD', 1, 0.01, b['AUDUSD'].index[0], b['AUDUSD'].index[2], 20, 20)
    log, curve, ev = A.simulate(b, [it])
    r = log.iloc[0]
    assert r.exit_reason == 'stop_ambiguous', 'stop-first when both touched'
    close(r.commission_usd, 0.14, msg='C14 open+close')
    # entry 0.6500+1.0 spread+0.1 slip = 0.65011; stop 20 pips below = 0.64811; stop slip 0.3 -> 0.64808
    close(r.net_usd, (0.64808 - 0.65011) / 0.0001 * 0.10 - 0.14, 1e-6, 'net')

def test_sim_notional_cap_shared():
    b = {'AUDUSD': bars([(0.65, 0.65, 0.65, 0.65)] * 4), 'NZDUSD': bars([(0.60, 0.60, 0.60, 0.60)] * 4)}
    t0 = b['AUDUSD'].index[0]
    its = [A.Intent('a', 'AUDUSD', 1, 0.01, t0, b['AUDUSD'].index[3], 20, 20), A.Intent('n', 'NZDUSD', 1, 0.01, t0, b['AUDUSD'].index[3], 20, 20)]
    log, curve, ev = A.simulate(b, its)
    assert (ev.event == 'rejected_notional_cap').sum() == 1, '$650 + $600 > $1,000'

def test_sim_daily_pause_on_floating():
    # one position, floating loss beyond $50 inside a bar triggers liquidation and pause (hypothetical policy w/ big risk cap)
    pol = E.hypothetical_policy('TEST', max_nominal_stop_risk_usd=1000, max_gross_notional_usd=10000)
    b = {'AUDUSD': bars([(0.65, 0.65, 0.65, 0.65), (0.65, 0.65, 0.6400, 0.645), (0.645, 0.645, 0.645, 0.645)])}
    it = A.Intent('big', 'AUDUSD', 1, 0.06, b['AUDUSD'].index[0], b['AUDUSD'].index[2], 500, 500)
    log, curve, ev = A.simulate(b, [it], policy=pol)
    assert 'daily_pause' in set(ev.event), 'floating worst-case loss must trigger the pause'
    assert log.iloc[0].exit_reason == 'liquidated_daily_pause'

def test_triple_swap_wednesday():
    idx = pd.to_datetime(['2024-01-03 23:45', '2024-01-04 00:00', '2024-01-04 00:15'])   # Wed -> Thu
    b = {'AUDUSD': pd.DataFrame({'open': .65, 'high': .65, 'low': .65, 'close': .65, 'spread_pips': 1.0}, index=idx)}
    it = A.Intent('s', 'AUDUSD', 1, 0.01, idx[0], idx[2], 20, 20)
    log, *_ = A.simulate(b, [it], swap_pips_per_night=-0.5)
    close(log.iloc[0].swap_usd, -1.5 * 0.10, 1e-6, 'triple swap Wednesday')

if __name__ == '__main__':
    for f in [test_pip_and_notional, test_commission_scenarios, test_caps_P0, test_round_trip_cost_itemised, test_sim_stop_first_and_costs,
              test_sim_notional_cap_shared, test_sim_daily_pause_on_floating, test_triple_swap_wednesday]:
        f(); print('PASS', f.__name__)
    print('ALL EXECUTION TESTS PASSED')
