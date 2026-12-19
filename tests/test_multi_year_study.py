"""Verify lagged signals and the fixed model used in the multi-year study."""
from datetime import date, timedelta
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from execution_offline import D
from multi_year_study import copy_window, feature_window, liquidity_decision, ridge, vix_decision


class MultiYearTests(unittest.TestCase):
    def test_vix_uses_a_lagged_observation(self):
        day = date(2026, 4, 8)
        history = [day - timedelta(days=offset) for offset in range(23, 2, -1)]
        values = [D(17)] * 20 + [D(25)]
        eligible = {
            'AUDUSD': {'entry': (D('.70000'), D('.70004'))},
            'NZDUSD': {'entry': (D('.60000'), D('.60009'))},
        }
        self.assertEqual(vix_decision(day, eligible, history + [day - timedelta(days=2)],
                                      values + [D(10)]), ('AUDUSD', 'sell'))

    def test_liquidity_rebound_requires_widening_then_normalization(self):
        row = {'before': (D('.70000'), D('.70010')), 'entry': (D('.70100'), D('.70112')),
               'max_spread': D('.00035')}
        self.assertEqual(liquidity_decision({'AUDUSD': row}), ('AUDUSD', 'sell'))
        row['entry'] = (D('.70100'), D('.70120'))
        self.assertIsNone(liquidity_decision({'AUDUSD': row}))

    def test_ridge_does_not_penalize_the_intercept(self):
        rows = [((1.0, float(i), 0.0, 0.0), 3.0 + 2 * i)
                for i in range(-10, 11)]
        intercept, slope, other, broad = ridge(rows)
        self.assertAlmostEqual(intercept, 3.0)
        self.assertGreater(slope, 1.9)
        self.assertLess(slope, 2.0)
        self.assertEqual((other, broad), (0.0, 0.0))

    def test_feature_window_excludes_ticks_between_entry_and_exit_marks(self):
        header = b'timestamp,bid,ask\n'
        quotes = [f'2026-01-02T{clock}:00.000-05:00,1.0050,1.0051\n'.encode()
                  for clock in ('09:59', '10:14', '10:15', '10:30', '10:59', '11:00')]
        original = header + b''.join(quotes)
        with TemporaryDirectory() as directory:
            source = Path(directory) / 'source.csv'
            subset = Path(directory) / 'subset.csv'
            source.write_bytes(original)
            fingerprint = copy_window(source, subset, feature_window)
            self.assertEqual(subset.read_bytes(), header + quotes[0] + quotes[1] + quotes[4])
            self.assertEqual(fingerprint, hashlib.sha256(original).hexdigest())
