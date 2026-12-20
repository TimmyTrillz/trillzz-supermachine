"""Verify cross-market ranking and the executable gap threshold."""
import unittest

from execution_offline import D
from weekend_gap import choose_gap


class WeekendGapTests(unittest.TestCase):
    def test_ranks_markets_by_percentage_gap_and_uses_pair_pip_size(self):
        friday = {'AUDUSD': (D('.7000'), D('.7002')), 'USDJPY': (D('150.000'), D('150.010'))}
        monday = {'AUDUSD': (D('.6990'), D('.6991')), 'USDJPY': (D('150.250'), D('150.260'))}
        selected = choose_gap(friday, monday)
        self.assertEqual((selected.symbol, selected.action, selected.stop, selected.target),
                         ('USDJPY', 'sell', D('150.500'), D('150.005')))

    def test_a_midpoint_gap_does_not_qualify_if_the_ask_has_already_rebounded(self):
        friday = {'NZDUSD': (D('.6000'), D('.6002'))}
        monday = {'NZDUSD': (D('.5991'), D('.5994'))}
        self.assertIsNone(choose_gap(friday, monday))
