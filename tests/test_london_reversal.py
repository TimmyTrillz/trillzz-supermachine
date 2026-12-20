"""Synthetic signal and execution checks for the fixed EURUSD candidate."""
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
import json
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from strategy_london_reversal import LondonReversal
from test_backtest import SETTINGS


ROOT = Path(__file__).resolve().parents[1]
WINTER_OPEN = datetime(2026, 11, 19, 8, tzinfo=UTC)
SUMMER_OPEN = datetime(2026, 7, 16, 7, tzinfo=UTC)


def opening_range(start):
    for minute in range(30):
        mid = D('1.1000') if minute % 2 == 0 else D('1.1010')
        yield start + timedelta(minutes=minute), mid - D('0.00005'), mid + D('0.00005')


class LondonReversalTests(unittest.TestCase):
    def test_cli_signals_replay_on_next_quotes(self):
        quotes = [*opening_range(WINTER_OPEN),
                  (WINTER_OPEN + timedelta(minutes=30), D('1.09965'), D('1.09975')),
                  (WINTER_OPEN + timedelta(minutes=31), D('1.10015'), D('1.10025')),
                  (WINTER_OPEN + timedelta(minutes=31, milliseconds=200),
                   D('1.10035'), D('1.10045')),
                  (WINTER_OPEN + timedelta(minutes=90, milliseconds=200),
                   D('1.1010'), D('1.1011'))]
        with TemporaryDirectory() as directory:
            folder = Path(directory)
            quote_file = folder / 'quotes.csv'
            settings_file = folder / 'settings.json'
            signals_file = folder / 'signals.csv'
            quote_file.write_text('timestamp,bid,ask\n' + ''.join(
                f'{stamp.isoformat()},{bid},{ask}\n' for stamp, bid, ask in quotes),
                encoding='utf-8')
            settings_file.write_text(json.dumps(SETTINGS), encoding='utf-8')
            inputs = ['--quotes', str(quote_file), '--settings', str(settings_file)]
            signal_command = [sys.executable, '-B', str(ROOT / 'strategy_london_reversal.py'),
                              *inputs, '--output', str(signals_file)]
            generated = subprocess.run(signal_command, capture_output=True, text=True)
            self.assertEqual(generated.returncode, 0, generated.stderr)
            self.assertEqual(signals_file.read_text(encoding='utf-8').splitlines(), [
                'timestamp,action,stop', '2026-11-19T08:31:00+00:00,buy,1.0994',
                '2026-11-19T09:30:00+00:00,close,',
            ])
            duplicate = subprocess.run(signal_command, capture_output=True, text=True)
            self.assertEqual(duplicate.returncode, 2, duplicate.stderr)
            replay = subprocess.run([sys.executable, '-B', str(ROOT / 'backtest_offline.py'),
                                     *inputs, '--signals', str(signals_file)],
                                    capture_output=True, text=True)
            self.assertEqual(replay.returncode, 0, replay.stderr)
            result = json.loads(replay.stdout)
            self.assertEqual(result['closed_trades'], 1)
            trade, = result['trades']
            self.assertEqual(trade['entry_quote']['time'], '2026-11-19T08:31:00.200000+00:00')
            self.assertEqual(D(trade['net_pnl']), D('0.25'))

    def test_short_uses_london_summer_time(self):
        strategy = LondonReversal(D('0.0001'))
        for quote in opening_range(SUMMER_OPEN):
            strategy.on_quote(*quote)
        strategy.on_quote(SUMMER_OPEN + timedelta(minutes=30), D('1.10125'), D('1.10135'))
        strategy.on_quote(SUMMER_OPEN + timedelta(minutes=31), D('1.10075'), D('1.10085'))
        self.assertEqual(strategy.signals, [
            ('2026-07-16T07:31:00+00:00', 'sell', '1.1016'),
            ('2026-07-16T08:30:00+00:00', 'close', ''),
        ])

    def test_double_sweep_or_gap_blocks_entry(self):
        for offset, bid, ask in ((30.5, D('1.10125'), D('1.10135')),
                                 (32, D('1.10015'), D('1.10025'))):
            with self.subTest(offset=offset):
                strategy = LondonReversal(D('0.0001'))
                for quote in opening_range(WINTER_OPEN):
                    strategy.on_quote(*quote)
                strategy.on_quote(WINTER_OPEN + timedelta(minutes=30),
                                  D('1.09965'), D('1.09975'))
                strategy.on_quote(WINTER_OPEN + timedelta(minutes=offset), bid, ask)
                strategy.on_quote(WINTER_OPEN + timedelta(minutes=33),
                                  D('1.10015'), D('1.10025'))
                self.assertEqual(strategy.signals, [])


if __name__ == '__main__':
    unittest.main()
