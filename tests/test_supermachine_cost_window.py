"""Check cost attribution and the two new cost-informed mechanisms."""
from datetime import date, timedelta
import unittest

from execution_offline import D
from supermachine_costs import components
from supermachine_cost_window import clock, direction


def quote(mid):
    return b'', D(mid) - D('.00005'), D(mid) + D('.00005')


class CostWindowTests(unittest.TestCase):
    def test_cost_components_reconcile_a_usd_quote_fill(self):
        row = components('AUDUSD', 'buy', (D('.7000'), D('.7002')), (D('.7010'), D('.7012')),
                         D('.70023'), D('.70097'), D(1000), D('.16'), D('.32'))
        self.assertEqual(row['gross_movement'], D('1'))
        self.assertEqual(row['spread'], D('.20'))
        self.assertEqual(row['slippage'], D('.06'))
        self.assertEqual(row['net'], D('.26'))

    def test_usd_base_attribution_uses_the_exit_loss_conversion(self):
        row = components('USDJPY', 'sell', (D('110.1'), D('110.2')), (D('110.4'), D('110.5')),
                         D('110.08'), D('110.52'), D(1000), D('.16'), D(0))
        self.assertAlmostEqual(row['net'], D('-.44') * 1000 / D('110.4') - D('.16'))

    def test_quiet_fade_does_not_trade_the_weekend_gap(self):
        days = [date(2021, 10, 1), date(2021, 10, 4), date(2021, 10, 5)]
        quotes = {'USDCHF': {clock(days[0], 1): quote('1.0000'),
                            clock(days[0], 2): quote('1.0005'),
                            clock(days[1], 0): quote('1.0040'),
                            clock(days[1], 1): quote('1.0000'),
                            clock(days[1], 2): quote('1.0005'),
                            clock(days[2], 0): quote('1.0040')}}
        self.assertIsNone(direction('quiet-fade', 1, days, quotes))
        self.assertEqual(direction('quiet-fade', 2, days, quotes)[3:5], ('USDCHF', 'sell'))

    def test_pullback_needs_an_exact_weekday_path(self):
        first = date(2021, 10, 1)
        days = [first + timedelta(days=i) for i in range(21)
                if (first + timedelta(days=i)).weekday() < 5]
        marks = ('1.0000', '1.0030', '1.0060', '1.0090', '1.0110', '1.0130',
                 '1.0140', '1.0110', '1.0100')
        observed = {'USDCHF': {clock(day, 1): quote(mid) for day, mid in zip(days, marks)}}
        self.assertEqual(direction('pullback', 8, days, observed)[3:5], ('USDCHF', 'buy'))
        observed['USDCHF'].pop(clock(days[4], 1))
        self.assertIsNone(direction('pullback', 8, days, observed))
