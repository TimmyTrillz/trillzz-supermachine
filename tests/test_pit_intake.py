from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import re
import unittest

from research.pit_intake import capture, first_quote, read_capture


class PointInTimeTests(unittest.TestCase):
    def test_forecast_must_precede_release_and_raw_bytes_are_pinned(self):
        scheduled = datetime(2026, 11, 23, 13, 30, tzinfo=UTC)
        with TemporaryDirectory() as tmp:
            def write(kind, now, raw):
                return capture(tmp, 'fixture-01', kind, raw, source='synthetic fixture',
                               scheduled=scheduled, unit='percent', value=D(2), now=now)
            with self.assertRaisesRegex(ValueError, 'not before'):
                write('forecast', scheduled, b'late forecast')
            write('forecast', scheduled - timedelta(minutes=3), b'forecast')
            with self.assertRaises(FileExistsError):
                write('forecast', scheduled - timedelta(minutes=1), b'replacement')
            with self.assertRaisesRegex(ValueError, 'inconsistent'):
                write('actual', scheduled - timedelta(seconds=1), b'premature outcome')
            actual = write('actual', scheduled + timedelta(seconds=2), b'actual')
            path = Path(tmp) / 'fixture-01-actual.json'
            self.assertEqual(read_capture(path), actual)
            (Path(tmp) / f"{actual['sha256']}.bin").write_bytes(b'corrupted')
            with self.assertRaisesRegex(ValueError, 'checksum'):
                read_capture(path)

    def test_match_provenance_uses_received_time_and_both_side_ages(self):
        def row(seq, second, bid_updated='1', ask_updated='1', bid='.7000', ask='.7001'):
            return dict(sequence=seq, received_utc_s=second, monotonic_ms=second*1000,
                        source_time_ms=(second+10000)*1000, symbol='AUDUSD',
                        bid_updated=bid_updated, ask_updated=ask_updated, bid=bid, ask=ask)
        rows = [row(1, 10), row(2, 11, ask='.7000'),
                row(3, 13, ask_updated='0'), row(4, 15),
                row(5, 18, ask_updated='0'), row(6, 19)]
        self.assertEqual(first_quote(rows, symbol='AUDUSD', earliest=16, latest=25)['sequence'], 6)
        duplicate = dict(rows[3], sequence=5, received_utc_s=18, monotonic_ms=18000)
        self.assertIsNone(first_quote(rows[:4] + [duplicate], symbol='AUDUSD', earliest=16, latest=18))
        with self.assertRaisesRegex(ValueError, 'sequence'):
            first_quote(rows[:-2] + rows[-1:], symbol='AUDUSD', earliest=16, latest=25)
        with self.assertRaisesRegex(ValueError, 'clock'):
            first_quote(rows[:1] + [dict(rows[1], source_time_ms=1)], symbol='AUDUSD',
                        earliest=16, latest=25)

    def test_recorder_has_no_broker_order_api_and_fails_closed_outside_demo(self):
        source = (Path(__file__).resolve().parents[1] / 'mt5' / 'TrillzzReadOnlyQuoteRecorder.mq5').read_text()
        self.assertIn('EnableReadOnlyRecording = false', source)
        self.assertIn('ACCOUNT_TRADE_MODE_DEMO', source)
        self.assertIn('FileIsExist(OutputFile)', source)
        self.assertIsNone(re.search(r'\b(?:OrderSend(?:Async)?|CTrade|MqlTradeRequest|PositionOpen|WebRequest)\b', source))
