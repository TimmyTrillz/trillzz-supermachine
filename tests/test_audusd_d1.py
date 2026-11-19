from datetime import date, timedelta
from decimal import Decimal as D
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.audusd_d1 import Bar, MANIFEST, metrics, read_archive, frozen_screen, simulate
from research.monthly_momentum import ClosedSession


class D1Tests(unittest.TestCase):
    def test_digest_gate(self):
        with TemporaryDirectory() as tmp:
            archive = Path(tmp) / 'source.zip'
            archive.write_bytes(b'not the original archive')
            with self.assertRaisesRegex(ValueError, 'checksum'):
                read_archive(archive, json.loads(MANIFEST.read_bytes()))

    def test_stop_scenarios_preserve_causality_and_adverse_bound(self):
        bars = []
        for i in range(23):
            day = date(2018, 1, 1) + timedelta(days=i)
            close = D('.70') if i < 21 else D('.701')
            low = D('.695') if i == 22 else close - D('.0005')
            bars.append(Bar(day, ClosedSession(day, close + D('.0005'), low, close),
                            close, close + D('.0001'), low, close + D('.0006'),
                            close, close + D('.0001')))
        conservative, _ = simulate(bars, 'breakout', D(2), True)
        threshold, _ = simulate(bars, 'breakout', D(2), False)
        actual, = conservative
        ideal, = threshold
        self.assertEqual(actual['signal'], bars[-2].session)
        self.assertEqual(actual['session'], bars[-1].session)
        self.assertTrue(actual['stop'])
        self.assertLess(actual['pnl_usd'], ideal['pnl_usd'])
        self.assertLess(metrics(conservative)['expectancy_usd'], D(0))

    @unittest.skipUnless(os.environ.get('TRILLZZ_EV_D1'), 'private EV archive unavailable')
    def test_original_frozen_screen(self):
        bars, _ = read_archive(os.environ['TRILLZZ_EV_D1'], json.loads(MANIFEST.read_bytes()))
        self.assertEqual(len(bars), 1251)
        screen = frozen_screen(bars)
        self.assertEqual(tuple(screen[key] for key in ('signals', 'risk_only', 'cost_and_gap')), (35, 10, 3))
        trades, _ = simulate(bars, 'shock_fade', D(2), False)
        self.assertEqual(len(trades), 39)
        self.assertLess(metrics(trades)['expectancy_usd'], 0)
