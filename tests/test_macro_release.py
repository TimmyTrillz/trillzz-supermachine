"""Verify direction normalization across USD-base and USD-quote pairs."""
import unittest

from execution_offline import D
from macro_release import choose_release


def market(before, after, half_spread):
    a, b, spread = map(D, (before, after, half_spread))
    return (a - spread, a + spread), (b - spread, b + spread)


class MacroReleaseTests(unittest.TestCase):
    def test_tightest_aligned_pair_trades_in_consensus_direction(self):
        prices = {
            'AUDUSD': market('.70000', '.69800', '.00002'),
            'NZDUSD': market('.60000', '.59800', '.00003'),
            'USDJPY': market('150.000', '150.400', '.002'),
            'USDCHF': market('.82000', '.81800', '.00001'),
        }
        self.assertEqual(choose_release(prices), ('USDJPY', 'buy', D('150.052')))

    def test_split_signal_is_skipped(self):
        prices = {
            'AUDUSD': market('.70000', '.69800', '.00002'),
            'NZDUSD': market('.60000', '.60200', '.00003'),
            'USDJPY': market('150.000', '150.400', '.002'),
            'USDCHF': market('.82000', '.81800', '.00001'),
        }
        self.assertIsNone(choose_release(prices))
