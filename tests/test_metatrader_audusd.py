"""Synthetic parser tests and an opt-in verification of the private original."""
from datetime import datetime, timedelta
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import os
import unittest
from zipfile import ZipFile
from zoneinfo import ZoneInfo

from execution_offline import FillContext, market_price
from metatrader_audusd import HEADER, MEMBER, OriginalAudusd, SourceClock
from test_research import CONTRACT, COSTS


ORIGINAL_DIGEST = 'eead34cab31d61e2583c1f00533b9366764f7725b1aa185d1ba99644472fa25e'
FIXTURE_CLOCK = SourceClock(ZoneInfo('UTC'), sha256(b'synthetic UTC fixture').hexdigest())


def fixture(*rows):
    buffer = BytesIO()
    with ZipFile(buffer, 'w') as archive:
        archive.writestr(MEMBER, HEADER + b'\r\n' + b'\r\n'.join(rows) + b'\r\n')
    data = buffer.getvalue()
    return OriginalAudusd(data, sha256(data).hexdigest())


class SourceTests(unittest.TestCase):
    def test_sparse_rows_preserve_order_and_age_sides_independently(self):
        source = fixture(
            b'2026.10.01\t12:00:00.001\t1.1000\t\t\t\t2',
            b'2026.10.01\t12:00:00.001\t\t1.1002\t\t\t4',
            b'2026.10.01\t12:00:01.501\t1.1001\t\t\t\t2',
            b'2026.10.01\t12:00:03.002\t1.1000\t\t\t\t2',
        )
        first, tied, fresh, stale = source.events()
        self.assertEqual([first.sequence, tied.sequence, fresh.sequence, stale.sequence], [1, 2, 3, 4])
        self.assertEqual(first.wall_time, tied.wall_time)
        self.assertIsNone(first.ask)
        self.assertIsNone(first.wall_time.tzinfo)
        self.assertEqual(fresh.wall_ages, (timedelta(0), timedelta(milliseconds=1500)))
        quote = fresh.to_quote(clock=FIXTURE_CLOCK, max_side_age=timedelta(seconds=2))
        with self.assertRaisesRegex(ValueError, 'stale'):
            market_price(quote, 'buy', CONTRACT, COSTS,
                         context=FillContext(quote.time + timedelta(milliseconds=501), True))
        with self.assertRaisesRegex(ValueError, 'stale'):
            stale.to_quote(clock=FIXTURE_CLOCK, max_side_age=timedelta(seconds=2))
        with self.assertRaisesRegex(ValueError, 'clock'):
            fresh.to_quote(clock=None, max_side_age=timedelta(seconds=2))
        self.assertEqual(source.audit(Decimal('.00100'))['totals']['equal_previous'], 1)

    def test_zero_and_crossed_states_are_audited_but_cannot_make_quotes(self):
        source = fixture(
            b'2026.10.01\t12:00:00.001\t1.100\t1.100\t\t\t6',
            b'2026.10.01\t12:00:00.002\t1.101\t\t\t\t2',
        )
        for event in source.events():
            with self.assertRaisesRegex(ValueError, 'positive-spread'):
                event.to_quote(clock=FIXTURE_CLOCK, max_side_age=timedelta(seconds=2))
        counts = source.audit(Decimal('.001'))['totals']
        self.assertEqual((counts['zero'], counts['crossed']), (1, 1))

    def test_invalid_flags_backward_time_and_wrong_digest_fail_closed(self):
        valid = b'2026.10.01\t12:00:00.002\t1.100\t1.101\t\t\t6'
        for bad in (b'2026.10.01\t12:00:00.003\t1.100\t\t\t\t4',
                    b'2026.10.01\t12:00:00.001\t1.100\t\t\t\t2'):
            with self.subTest(row=bad), self.assertRaisesRegex(ValueError, 'source event 2'):
                list(fixture(valid, bad).events())
        with self.assertRaisesRegex(ValueError, 'SHA-256'):
            OriginalAudusd(fixture(valid).archive, '0' * 64)

    def test_clock_requires_unique_round_trip(self):
        london = SourceClock(ZoneInfo('Europe/London'), FIXTURE_CLOCK.evidence_sha256)
        for wall in (datetime(2026, 10, 25, 1, 30), datetime(2026, 3, 29, 1, 30)):
            with self.subTest(wall=wall), self.assertRaisesRegex(ValueError, 'ambiguous or nonexistent'):
                london.to_utc(wall)

    @unittest.skipUnless(os.environ.get('TRILLZZ_AUDUSD_ORIGINAL'), 'private original ZIP not supplied')
    def test_private_original_reproduces_source_counts(self):
        source = OriginalAudusd.open(os.environ['TRILLZZ_AUDUSD_ORIGINAL'], ORIGINAL_DIGEST)
        audit = source.audit(Decimal('0.00100'))
        self.assertEqual(audit['flag_counts'], {'2': 1580403, '4': 1448888, '6': 344496})
        self.assertEqual(audit['totals']['events'], 3373787)
        self.assertEqual(audit['totals']['equal_previous'], 33897)
        self.assertEqual(audit['totals']['crossed'], 0)
        self.assertEqual(audit['daily']['2026-10-27']['zero'], 0)
        self.assertEqual(audit['daily']['2026-10-28']['zero'], 0)
        self.assertEqual(audit['daily']['2026-10-05']['max_spread'], Decimal('0.00295'))
