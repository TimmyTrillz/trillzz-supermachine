"""Synthetic CLI fixtures for the historical replay path."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SETTINGS = {
    'symbol': 'EURUSD', 'account_currency': 'USD', 'source': 'synthetic',
    'quote_zone': 'UTC', 'signal_zone': 'UTC', 'extreme_spread': '0.01',
    'gap_seconds': 1, 'lots': '0.01', 'latency_ms': 100, 'max_wait_ms': 500,
    'contract': {
        'units_per_lot': '100000', 'tick_size': '0.0001', 'min_lot': '0.01',
        'lot_step': '0.01', 'max_lot': '1', 'quote_loss_to_account': '1',
        'quote_gain_to_account': '1', 'base_to_account': '1',
        'margin_per_lot_account': '1000', 'evidence_id': 'synthetic',
    },
    'costs': {
        'slip_ticks': 1, 'commission_per_side_per_lot': '2', 'financing_per_lot': '1',
    },
}
SCRIPT = Path(__file__).resolve().parents[1] / 'backtest_offline.py'


class BacktestTests(unittest.TestCase):
    def run_cli(self, quotes, signals, **settings):
        def csv_source(header, rows):
            return header + '\n' + ''.join(f'2026-11-19T12:00:{time}+00:00,{rest}\n'
                                            for time, rest in rows)

        with TemporaryDirectory() as directory:
            folder = Path(directory)
            files = {
                'quotes': csv_source('timestamp,bid,ask', quotes),
                'signals': csv_source('timestamp,action,stop', signals),
                'settings': json.dumps(SETTINGS | settings),
            }
            args = [sys.executable, '-B', str(SCRIPT)]
            for name, contents in files.items():
                path = folder / name
                path.write_bytes(contents.encode())
                args.extend([f'--{name}', str(path)])
            process = subprocess.run(args, capture_output=True, text=True)
            for name, contents in files.items():
                self.assertEqual((folder / name).read_bytes(), contents.encode())
        hashes = {name: hashlib.sha256(value.encode()).hexdigest()
                  for name, value in files.items()}
        return process, hashes

    def test_quote_sides_latency_zero_spread_and_gap_stop(self):
        process, hashes = self.run_cli([
            ('00.000', '1.1000,1.1002'), ('00.000', '1.1000,1.1002'),
            ('00.050', '1.1000,1.1002'), ('00.100', '1.1000,1.1000'),
            ('00.200', '1.1000,1.1002'), ('02.000', '1.0940,1.0942'),
            ('03.050', '1.0940,1.0942'), ('03.200', '1.0930,1.0932'),
            ('04.200', '1.0910,1.0912'),
        ], [
            ('00.000', 'buy,1.0950'), ('03.000', 'sell,1.0950'), ('04.000', 'close,'),
        ])
        self.assertEqual(process.returncode, 0, process.stderr)
        result = json.loads(process.stdout)
        long, short = result['trades']
        self.assertEqual((long['entry_price'], long['exit_price'], long['exit_reason']),
                         ('1.1003', '1.0939', 'stop'))
        self.assertEqual((short['entry_price'], short['exit_price'], short['exit_reason']),
                         ('1.0929', '1.0913', 'signal'))
        self.assertEqual(result['realized_net_pnl'], '-4.900000')
        self.assertEqual(result['quote_audit']['zero_spread'], 1)
        self.assertEqual(result['quote_audit']['equal_timestamp'], 1)
        self.assertGreater(result['quote_audit']['gaps'], 0)
        self.assertEqual(result['quote_audit']['sha256'], hashes['quotes'])
        self.assertEqual(result['signals_sha256'], hashes['signals'])
        self.assertEqual(result['settings_sha256'], hashes['settings'])

    def test_coverage_timeout_and_open_position(self):
        process, _ = self.run_cli([
            ('01.000', '1.1000,1.1002'), ('02.000', '1.1000,1.1002'),
            ('03.200', '1.1000,1.1002'),
        ], [
            ('00.900', 'buy,1.0950'), ('01.000', 'buy,1.0950'),
            ('03.000', 'buy,1.0950'), ('03.200', 'close,'),
        ])
        self.assertEqual(process.returncode, 0, process.stderr)
        result = json.loads(process.stdout)
        self.assertEqual(result['closed_trades'], 0)
        self.assertEqual(result['open_position']['entry_price'], '1.1003')
        self.assertEqual(result['signal_counts']['before_first_quote'], 1)
        self.assertEqual(result['signal_counts']['expired'], 1)
        self.assertEqual(result['signal_counts']['at_or_after_last_quote'], 1)

    def test_bad_quote_and_lot_grid_fail_without_results(self):
        quotes = [('00', '1.1002,1.1000')]
        signals = [('00', 'buy,1.0950')]
        for settings, message in (({}, 'crossed=1'), ({'lots': '0.005'}, 'off-grid volume')):
            with self.subTest(settings=settings):
                process, _ = self.run_cli(quotes, signals, **settings)
                self.assertEqual(process.returncode, 2)
                self.assertEqual(process.stdout, '')
                self.assertIn(message, process.stderr)


if __name__ == '__main__':
    unittest.main()
