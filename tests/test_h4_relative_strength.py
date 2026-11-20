from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
import unittest

from research.h1_local_hours import Bar, HOUR, SYMBOLS
from research.h4_relative_strength import replay, winner_at


def mark(ts, price):
    return Bar(ts, price, price, price, price + D('.0001'),
               price + D('.0001'), price + D('.0001'))


class RelativeStrengthTests(unittest.TestCase):
    def test_currency_orientation_and_signal_causality(self):
        start = datetime(2017, 1, 2, tzinfo=UTC)
        blocks = [start + i * 4 * HOUR for i in range(21)]
        opening = blocks[-1]
        bars = {symbol: {start: mark(start, D(1)), opening - HOUR: mark(opening - HOUR, D(1))}
                for symbol in SYMBOLS}
        bars['AUDUSD'][opening - HOUR] = mark(opening - HOUR, D('1.05'))
        bars['USDJPY'][opening - HOUR] = mark(opening - HOUR, D('.90'))
        signal = winner_at(bars, blocks, opening)
        self.assertEqual(signal[0], 'USDJPY')
        self.assertEqual(signal[2], opening)
        bars['USDCHF'][opening] = mark(opening, D('.01'))
        self.assertEqual(winner_at(bars, blocks, opening), signal)
        self.assertIsNone(winner_at(bars, blocks, blocks[19]))

    def test_adverse_stop_settles_full_loss_and_blocks_next_signal(self):
        first = datetime(2017, 1, 2, tzinfo=UTC)
        second = first + timedelta(days=1)
        bars = {'AUDUSD': {first + i * HOUR: mark(first + i * HOUR, D('.70'))
                           for i in range(12)}}
        bars['AUDUSD'][first] = replace(bars['AUDUSD'][first], bid_low=D('.69'))
        bars['AUDUSD'][second] = mark(second, D('.70'))
        signals = [(ts, 'AUDUSD', ts - 80 * HOUR, ts, D('.01')) for ts in (first, second)]
        result = replay(bars, signals, (2017, 2018), 'rule', stressed=False, adverse=True)
        trade, = result['trades']
        self.assertIn('reserved_loss_exceeded', trade['breach'])
        self.assertEqual(result['rejected_counts'], {'halted': 1})
        self.assertEqual(result['annual']['2018']['final_equity_usd'], trade['equity_usd'])
