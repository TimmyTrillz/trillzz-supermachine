from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from hashlib import sha1
import unittest

from research.h1_local_hours import Bar, HOUR
from research.shy_usdjpy import replay, signals


class ShortRateReplayTests(unittest.TestCase):
    def test_next_day_direction_and_friday_skip(self):
        csv = (b'Date,SHY\n2016-12-30,90\n2017-01-03,80\n2017-01-04,79\n'
               b'2017-01-05,81\n2017-01-06,80\n2021-01-04,90\n')
        blob = sha1(f'blob {len(csv)}\0'.encode() + csv).hexdigest()
        result = signals(csv, blob)
        self.assertEqual([(opening.day, side) for _, opening, side in result], [(5, 1), (6, -1)])
        with self.assertRaisesRegex(ValueError, 'blob'):
            signals(csv, '0' * 40)

    def test_missing_held_hour_blocks_without_synthetic_settlement(self):
        ts = datetime(2017, 1, 4, tzinfo=UTC)
        next_day = ts + timedelta(days=1)
        quote = Bar(ts, D(110), D('109.95'), D(110), D('110.01'), D('110.08'), D('110.01'))
        entries = [(day.date() - timedelta(days=1), day, 1) for day in (ts, next_day)]
        result = replay({ts: quote}, entries, range(2017, 2019), 'rule',
                        stress=False, adverse=True)
        self.assertEqual(result['unresolved']['first_invalid_hour'], ts + HOUR)
        self.assertEqual(result['ledger'], [])
        self.assertEqual(result['rejected_counts'], {'unresolved_prior_position': 1})

    def test_stop_overrun_books_full_loss_and_blocks_followup(self):
        ts = datetime(2017, 1, 4, tzinfo=UTC)
        quote = Bar(ts, D(110), D('109'), D(110), D('110.01'), D('110.08'), D('110.01'))
        entries = [(day.date() - timedelta(days=1), day, 1)
                   for day in (ts, ts + timedelta(days=1))]
        result = replay({ts: quote}, entries, range(2017, 2019), 'rule',
                        stress=False, adverse=True)
        trade, = result['ledger']
        self.assertEqual(trade['exit'], ts + HOUR)
        self.assertIn('reserved_loss_exceeded', trade['breach'])
        self.assertEqual(result['rejected_counts'], {'halted': 1})
        self.assertEqual(trade['equity_usd'], D(5000) + trade['pnl_usd'])
