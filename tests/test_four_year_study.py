"""Check publication buffers and directional rules for the macro study."""
from datetime import date, timedelta
import unittest

from execution_offline import D
from four_year_study import crowding_directions, equity_direction, treasury_direction


class FourYearTests(unittest.TestCase):
    def test_crowding_ignores_the_recent_report(self):
        day = date(2026, 4, 6)
        dates = [day - timedelta(days=60 + 7 * offset) for offset in range(26, -1, -1)]
        values = [D(index % 2) / 100 for index in range(26)] + [D('.10')]
        self.assertEqual(crowding_directions(day, {
            'AUDUSD': (dates + [day - timedelta(days=53)], values + [D('-.40')]),
        }), [('AUDUSD', True)])

    def test_treasury_rule_requires_both_a_short_yield_move_and_curve_shift(self):
        before = (D('4.00'), D('3.75'))
        self.assertIs(treasury_direction([before] * 5 + [(D('4.15'), D('3.78'))]), True)
        self.assertIsNone(treasury_direction([before] * 5 + [(D('4.15'), D('3.88'))]))

    def test_equity_rule_waits_for_a_reversal(self):
        values = [(D(5000),)] * 5 + [(D(4800),), (D(4840),)]
        self.assertIs(equity_direction(values), False)
        self.assertIsNone(equity_direction(values[:-1] + [(D(4802),)]))
