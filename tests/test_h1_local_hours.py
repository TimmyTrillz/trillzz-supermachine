from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from io import BytesIO
import json
from zipfile import ZipFile
import unittest

from research.h1_local_hours import (Bar, SPEC, SYMBOLS, exit_trade, read_bars,
                                      reserve_usd, run, usd_pnl)


class H1LocalHoursTests(unittest.TestCase):
    def test_usd_base_quote_currency_conversion_is_side_correct(self):
        self.assertEqual(usd_pnl('USDJPY', D(150), D(149), D(150)), D(1))
        self.assertEqual(usd_pnl('USDJPY', D(-149), D(149), D(150)), D(-1))
        self.assertEqual(usd_pnl('AUDUSD', D(-10), D('.70'), D('.71')), D(-10))
        self.assertEqual(reserve_usd('AUDUSD', D('.70'), -1, D('.70'), 1, D(0)), D('6.1'))

    def test_d1_archive_layout_rejected(self):
        stream = BytesIO()
        with ZipFile(stream, 'w') as archive:
            archive.writestr('AUDUSD/D1/2017.json.gz', b'')
        with self.assertRaisesRegex(ValueError, 'exactly 12 H1'):
            read_bars(stream.getvalue(), {})

    def test_gap_stop_and_extreme_case_use_opposite_side(self):
        ts = datetime(2017, 1, 3, tzinfo=UTC)
        quote = Bar(ts, D('149'), D('148'), D('149'), D('149.01'), D('150'), D('149.01'))
        threshold = exit_trade('USDJPY', [quote], 1, D('149.5'), 1, False)
        adverse = exit_trade('USDJPY', [quote], 1, D('149.5'), 1, True)
        self.assertEqual(threshold[:2], (D('148.99'), ts + timedelta(hours=1)))
        self.assertEqual(adverse[0], D('147.99'))

    def test_synthetic_local_open_and_missing_hour_block(self):
        spec = json.loads(SPEC.read_bytes())
        ts = datetime(2017, 6, 5, 0, tzinfo=UTC)  # 09:00 in Tokyo
        bars = {symbol: {} for symbol in SYMBOLS}
        for i in range(3):
            start = ts + timedelta(hours=i)
            bars['USDJPY'][start] = Bar(start, D(110), D('109.9'), D(110),
                                         D('110.01'), D('110.11'), D('110.01'))
        terms = dict(risk_timezone='UTC', reset_local='17:00',
                     round_trip_commission_usd_per_1000={'USDJPY': '.10'},
                     margin_usd_per_1000={'USDJPY': '100'})
        result = run(bars, terms, spec, stress=False, adverse=True, reversal=False)
        trade, = result['trades']
        self.assertEqual(trade['exit'], ts + timedelta(hours=3))
        self.assertLess(trade['pnl_usd'], 0)
        bars['USDJPY'].pop(ts + timedelta(hours=2))
        with self.assertRaisesRegex(ValueError, 'missing held H1 bar'):
            run(bars, terms, spec, stress=False, adverse=True, reversal=False)
