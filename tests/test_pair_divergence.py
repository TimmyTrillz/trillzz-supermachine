"""Test cross-pair selection without any historical calibration."""
from datetime import date
import unittest

from execution_offline import D
from pair_divergence import MARKS, choose


class PairDivergenceTests(unittest.TestCase):
    def setUp(self):
        self.day = date(2026, 4, 15)

    def marks(self, aud, nzd):
        def quotes(midpoints):
            return {(self.day, mark): (D(price) - D('.00005'), D(price) + D('.00005'))
                    for mark, price in zip(MARKS, midpoints)}
        return {'AUDUSD': quotes(aud), 'NZDUSD': quotes(nzd)}

    def test_buys_the_laggard_when_both_pairs_rise(self):
        data = self.marks(('.70000', '.70150'), ('.60000', '.60020'))
        self.assertEqual(choose(self.day, data), ('NZDUSD', 'buy', D('.59805')))

    def test_sells_the_leader_when_both_pairs_fall(self):
        data = self.marks(('.70000', '.69980'), ('.60000', '.59850'))
        self.assertEqual(choose(self.day, data), ('AUDUSD', 'sell', D('.70195')))

    def test_opposite_directions_and_missing_quotes_are_skipped(self):
        data = self.marks(('.70000', '.70150'), ('.60000', '.59850'))
        self.assertIsNone(choose(self.day, data))
        del data['NZDUSD'][self.day, MARKS[1]]
        self.assertIsNone(choose(self.day, data))


if __name__ == '__main__':
    unittest.main()
