"""Synthetic boundary tests. No historical dataset is bundled."""
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from decimal import Decimal as D
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zoneinfo import ZoneInfo

from audusd_ingestion import AudusdManifest, open_audusd
from execution_offline import FillContext, Quote, entry_fill, market_price, stop_price
from test_research import CONTRACT, COSTS
from tick_validation import utc_timestamp


class SessionTests(unittest.TestCase):
    def test_market_closure_and_reopening_gap(self):
        friday = datetime(2026, 11, 20, 22, tzinfo=UTC)
        sunday = friday + timedelta(days=2)
        closed_quote = Quote(friday + timedelta(seconds=1), D('1.0900'), D('1.0903'))
        reopened = Quote(sunday, D('1.0800'), D('1.0803'))
        with self.assertRaisesRegex(ValueError, 'market closed'):
            stop_price(closed_quote, 'buy', D('1.0950'), CONTRACT, COSTS,
                       context=FillContext(closed_quote.time, False))
        self.assertIsNone(entry_fill([closed_quote, reopened], 'buy', friday, timedelta(0),
                                     timedelta(minutes=1), CONTRACT, COSTS,
                                     context_for=lambda quote: FillContext(quote.time, False)))
        self.assertEqual(stop_price(reopened, 'buy', D('1.0950'), CONTRACT, COSTS,
                                    context=FillContext(sunday, True)), D('1.0799'))
        with self.assertRaisesRegex(ValueError, 'unknown'):
            market_price(reopened, 'buy', CONTRACT, COSTS, context=FillContext(sunday, None))

    def test_off_grid_quote_cannot_fill(self):
        now = datetime(2026, 11, 19, 12, tzinfo=UTC)
        quote = Quote(now, D('1.09001'), D('1.0903'))
        with self.assertRaisesRegex(ValueError, 'off the contract tick grid'):
            market_price(quote, 'buy', CONTRACT, COSTS, context=FillContext(now, True))

    def test_stale_or_future_quote_cannot_fill(self):
        now = datetime(2026, 11, 19, 12, tzinfo=UTC)
        quote = Quote(now, D('1.0900'), D('1.0903'))
        for age in (timedelta(seconds=2, microseconds=1), timedelta(microseconds=-1)):
            context = FillContext(now + age, True)
            with self.subTest(age=age), self.assertRaisesRegex(ValueError, 'stale or in the future'):
                stop_price(quote, 'buy', D('1.0950'), CONTRACT, COSTS, context=context)
        with self.assertRaisesRegex(ValueError, 'stale'):
            entry_fill([quote], 'buy', now - timedelta(seconds=1), timedelta(0),
                       timedelta(seconds=10), CONTRACT, COSTS,
                       context_for=lambda event: FillContext(event.time + timedelta(seconds=3), True))
        self.assertEqual(market_price(quote, 'buy', CONTRACT, COSTS,
                                     context=FillContext(now + timedelta(seconds=2), True)), D('1.0904'))

    def test_eu_and_us_dst_offsets_and_ambiguous_hours(self):
        london = ZoneInfo('Europe/London')
        ny = ZoneInfo('America/New_York')
        self.assertEqual(utc_timestamp('2026-03-15T09:00:00-04:00', ny),
                         utc_timestamp('2026-03-15T13:00:00+00:00', london))
        self.assertEqual(utc_timestamp('2026-10-28T09:00:00-04:00', ny),
                         utc_timestamp('2026-10-28T13:00:00+00:00', london))
        for zone, nonexistent in ((london, '2026-03-29T01:30:00+00:00'),
                                    (ny, '2026-03-08T02:30:00-05:00')):
            with self.subTest(zone=zone), self.assertRaises(ValueError):
                utc_timestamp(nonexistent, zone)
        first = utc_timestamp('2026-11-01T01:30:00-04:00', ny)
        second = utc_timestamp('2026-11-01T01:30:00-05:00', ny)
        self.assertEqual(second - first, timedelta(hours=1))
        first_quote = Quote(first.astimezone(ny), D('1.0900'), D('1.0903'))
        with self.assertRaisesRegex(ValueError, 'stale'):
            market_price(first_quote, 'buy', CONTRACT, COSTS,
                         context=FillContext(second.astimezone(ny), True))


class IngestionTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / 'synthetic.csv'

    def fixture(self, rows):
        data = ('timestamp,bid,ask\n' + rows).encode()
        self.path.write_bytes(data)
        return AudusdManifest('synthetic', hashlib.sha256(data).hexdigest(), 'UTC',
                             'test fixture', D('.01'), 60)

    def test_audit_counts_zero_but_replay_excludes_it(self):
        manifest = self.fixture('2026-11-19T12:00:00Z,1,1\n'
                                '2026-11-19T12:00:01Z,1,1.001\n')
        with open_audusd(self.path, manifest) as (audit, quotes):
            self.path.write_text('changed after audit')
            self.assertEqual(audit['zero_spread'], 1)
            self.assertEqual(audit['sha256'], manifest.source_sha256)
            self.assertEqual([quote.ask for quote in quotes], [D('1.001')])

    def test_unverified_or_unusable_data_blocks_before_replay(self):
        for row in ('2026-11-19T12:00:00Z,1,1\n', '2026-11-19T12:00:00Z,2,1\n'):
            with self.subTest(row=row), self.assertRaises(ValueError):
                with open_audusd(self.path, self.fixture(row)):
                    self.fail('invalid data reached replay')
        manifest = self.fixture('2026-11-19T12:00:00Z,1,2\n')
        with self.assertRaisesRegex(ValueError, 'checksum'):
            with open_audusd(self.path, replace(manifest, source_sha256='0' * 64)):
                self.fail('unverified data reached replay')
