"""Exercise the broker pilot intake without connecting to a terminal."""
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import unittest

from execution_offline import D, Quote
from supermachine_broker_pilot import EVIDENCE, PAIRS, load_ticks, sha256, side_report, validate


DAY = date(2022, 4, 6)
SPEC = {
    'contract_size': '100000', 'min_lot': '0.01', 'max_lot': '5', 'lot_step': '0.01',
    'tick_size': '0.00001', 'margin_usd_per_lot_upper_bound': '3000',
    'commission_usd_per_lot_per_side': '4', 'minimum_stop_distance_price': '0',
    'quote_sessions_utc': [['00:00:00', '23:59:59']],
    'trade_sessions_utc': [['00:00:00', '23:59:59']],
    'allowed_sides': ['buy', 'sell'], 'financing_debits': [],
}


class BrokerPilotTests(unittest.TestCase):
    def test_empty_intake_is_blocked_and_does_not_require_usdmxn(self):
        with TemporaryDirectory() as tmp:
            report = validate(Path(tmp))
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertIn('USDCAD.csv', report['missing'])
        self.assertNotIn('USDMXN.csv', report['missing'])

    def test_millisecond_ties_are_preserved_and_backsteps_are_rejected(self):
        header = '<DATE>\t<TIME>\t<BID>\t<ASK>\t<FLAGS>\n'
        first = '2022.04.06\t05:09:00.010\t0.7000\t0.7001\t6\n'
        second = '2022.04.06\t05:09:00.010\t0.70001\t\t2\n'
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / 'AUDUSD.csv'
            path.write_text(header + first + second, encoding='utf-16')
            quotes, stats = load_ticks(path, DAY, UTC)
            self.assertEqual(stats['equal_timestamp_rows'], 1)
            self.assertEqual([q.bid for q in quotes], [D('0.7000'), D('0.70001')])
            self.assertEqual(quotes[-1].ask, D('0.7001'))
            path.write_text(header + first + second.replace('.010', '.009'), encoding='utf-16')
            with self.assertRaisesRegex(ValueError, 'out of order'):
                load_ticks(path, DAY, UTC)

    def test_adverse_conversion_and_financing_respect_existing_caps(self):
        at = datetime(2022, 4, 6, 7, 10, tzinfo=UTC)
        opening = Quote(at, D('.99999'), D('1.00000'))
        buy = side_report('AUDUSD', 'buy', opening, opening, opening, SPEC, D(0))
        sell = side_report('AUDUSD', 'sell', opening, opening, opening, SPEC, D(1000))
        self.assertEqual(buy['notional_usd'], D('1000.02'))
        self.assertFalse(buy['admissible'])
        self.assertEqual(sell['planned_financing_usd'], D(10))
        self.assertGreater(sell['planned_loss_usd'], D('12.50'))
        self.assertFalse(sell['admissible'])

    def test_all_five_synthetic_exports_and_gap_gate(self):
        with TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for name in EVIDENCE:
                (directory / name).write_text('synthetic test only', encoding='utf-8')
            meta = dict(pilot_date_utc=DAY.isoformat(), server='FundedNext-Synthetic', account_type='fixture',
                        currency='USD', csv_timestamp_basis='server', server_utc_offset_minutes=180, symbols={})
            for pair in PAIRS:
                usd_base = pair.startswith('USD')
                bid, ask = ('0.95000', '0.95004') if usd_base else ('0.70000', '0.70004')
                path = directory / f'{pair}.csv'
                start = datetime(2022, 4, 6, 8, 8, 0, 100000)
                times = [start + timedelta(seconds=30 * i) for i in range(1250)]
                lines = ['<DATE>,<TIME>,<BID>,<ASK>,<FLAGS>\n']
                lines.extend(f"{t:%Y.%m.%d,%H:%M:%S}.100,{bid},{ask},6\n" for t in times)
                path.write_text(''.join(lines), encoding='utf-8')
                meta['symbols'][pair] = dict(**SPEC, exact_symbol=pair + '.x', export_server=meta['server'],
                                             csv_sha256=sha256(path))
            manifest = directory / 'pilot.json'
            manifest.write_text(json.dumps(meta), encoding='utf-8')
            result = validate(directory)
            self.assertEqual(result['status'], 'PILOT_CHECKS_PASS')
            self.assertEqual(result['admissible_pairs_by_window']['07:10'], list(PAIRS))
            for pair in PAIRS:
                path = directory / f'{pair}.csv'
                clean = [row for row in path.read_text().splitlines(keepends=True)
                         if ',10:3' not in row]
                path.write_text(''.join(clean), encoding='utf-8')
                meta['symbols'][pair]['csv_sha256'] = sha256(path)
            manifest.write_text(json.dumps(meta), encoding='utf-8')
            result = validate(directory)
        self.assertEqual(result['status'], 'BLOCKED')
        self.assertEqual(result['admissible_pairs_by_window']['07:10'], [])
