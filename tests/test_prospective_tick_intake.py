import csv
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.prospective_tick_intake import (
    SPEC_FIELDS, TICK_FIELDS, START_UTC, build, read_spec)

NOW = datetime(2026, 11, 20, 23, 0, tzinfo=UTC)


def write_csv(path, fields, rows):
    with path.open('w', newline='', encoding='utf-8') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, delimiter=';')
        writer.writeheader()
        writer.writerows(rows)


def tick(**changes):
    base = dict(source_tick_ms=1795215599000, bid='0.70000', ask='0.70012', flags=6,
                observed_utc_sec=1795215600, server_sec=1795215600)
    base.update(changes)
    return base


def spec(**changes):
    base = dict(symbol='AUDUSD', observed_utc_sec=1795215598,
                contract_size='100000', volume_min='.01', volume_step='.01', volume_max='100',
                point='.00001', tick_size='.00001', tick_value='1',
                swap_long='-5.12', swap_short='3', base_currency='AUD', profit_currency='USD')
    base.update(changes)
    return base


class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.ticks = self.root / 'source.csv'
        self.spec = self.root / 'spec.csv'
        self.out = self.root / 'staging'
        self.write([tick()], [spec()])

    def write(self, ticks, specs):
        write_csv(self.ticks, TICK_FIELDS, ticks)
        write_csv(self.spec, SPEC_FIELDS, specs)

    def run_stage(self):
        return build(self.ticks, self.spec, self.out, 'AUDUSD', now_utc=NOW)

    def test_valid_realistic_tick_is_staged_but_not_promoted(self):
        doc = self.run_stage()
        self.assertEqual(doc['valid_quotes'], 1)
        self.assertEqual(doc['invalid_quotes'], 0)
        self.assertEqual(doc['spec']['commission_per_lot'], None)
        self.assertFalse(doc['stage_ready_for_alpha'])
        self.assertFalse(doc['underlying_tick_completeness_verified'])
        text = (self.out/'ticks.jsonl').read_text()
        self.assertIn('"spread_pips": "1.2"', text)
        self.assertNotIn('ACCOUNT_LOGIN', text)

    def test_duplicate_destination_is_immutable(self):
        self.run_stage()
        before = (self.out/'ticks.jsonl').read_bytes()
        with self.assertRaises(FileExistsError):
            self.run_stage()
        self.assertEqual(before, (self.out/'ticks.jsonl').read_bytes())

    def test_bad_bid_ask_retained_but_not_eligible(self):
        self.write([tick(ask='0.69999')], [spec()])
        report = self.run_stage()
        self.assertEqual(report['invalid_quotes'], 1)
        self.assertIn('INVALID_QUOTE', (self.out/'ticks.jsonl').read_text())

    def test_any_protected_historical_observation_rejected(self):
        self.write([tick(observed_utc_sec=START_UTC-1)], [spec()])
        with self.assertRaisesRegex(ValueError, 'observed_utc_sec'):
            self.run_stage()
        self.assertFalse(self.out.exists())

    def test_backwards_source_tick_rejected(self):
        self.write([tick(), tick(source_tick_ms=1795215598999)], [spec()])
        with self.assertRaisesRegex(ValueError, 'backward source'):
            self.run_stage()
        self.assertFalse(self.out.exists())

    def test_backwards_observer_clock_rejected(self):
        self.write([tick(), tick(source_tick_ms=1795215600000, observed_utc_sec=1795215599)], [spec()])
        with self.assertRaisesRegex(ValueError, 'backward observation'):
            self.run_stage()

    def test_future_observation_rejected(self):
        self.write([tick(observed_utc_sec=int(NOW.timestamp())+61)], [spec()])
        with self.assertRaisesRegex(ValueError, 'future observed'):
            self.run_stage()

    def test_invalid_spec_and_wrong_currency_rejected(self):
        self.write([tick()], [spec(profit_currency='JPY')])
        with self.assertRaisesRegex(ValueError, 'currency mismatch'):
            self.run_stage()
        self.write([tick()], [spec(volume_min='0')])
        with self.assertRaisesRegex(ValueError, 'volume_min'):
            self.run_stage()

    def test_spec_later_than_first_tick_rejected(self):
        self.write([tick()], [spec(observed_utc_sec=1795215601)])
        with self.assertRaisesRegex(ValueError, 'spec captured after'):
            self.run_stage()

    def test_wrong_header_and_extra_field_rejected(self):
        self.ticks.write_text('wrong;header\n1;2\n')
        with self.assertRaisesRegex(ValueError, 'wrong MT5 demo tick header'):
            self.run_stage()
        self.write([tick()], [spec()])
        self.ticks.write_text(self.ticks.read_text().replace('server_sec', 'server_tz'))
        with self.assertRaisesRegex(ValueError, 'wrong MT5 demo tick header'):
            self.run_stage()
        self.assertFalse(self.out.exists())

    def test_empty_input_rejected(self):
        self.write([], [spec()])
        with self.assertRaisesRegex(ValueError, 'empty tick'):
            self.run_stage()

    def test_swap_can_legitimately_be_negative(self):
        data = read_spec(self.spec, 'AUDUSD')
        self.assertEqual(data['source_observed_terms_unverified']['swap_long'], '-5.12')

    def test_collector_is_demo_only_and_has_no_order_api(self):
        import re
        source = (Path(__file__).resolve().parents[1] / 'mt5' / 'TrillzzProspectiveReadOnly.mq5').read_text()
        for guard in ('EnableCapture = false', 'ConfirmDemoOnly = false',
                      'ACCOUNT_TRADE_MODE_DEMO', 'MQLInfoInteger(MQL_TESTER)',
                      'FileIsExist(TickOutput)', 'FileIsExist(SpecOutput)'):
            self.assertIn(guard, source)
        self.assertIsNone(re.search(r'\b(?:OrderSend(?:Async)?|CTrade|MqlTradeRequest|PositionOpen|trade_send_market_order|WebRequest)\b', source))

    def test_nonfinite_or_bad_numbers_rejected(self):
        for bad in ('NaN', 'Infinity', '-.1'):
            with self.subTest(bad=bad):
                self.write([tick(bid=bad)], [spec()])
                with self.assertRaisesRegex(ValueError, 'invalid bid'):
                    self.run_stage()


if __name__ == '__main__':
    unittest.main()
