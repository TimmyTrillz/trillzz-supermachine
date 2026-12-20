"""Verify original release identity, same-tenor causality, and one chosen date."""
from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from execution_offline import D
from supermachine_auction_demand import Release, decisions, verified_release
from supermachine_equity_handoff import FX, inventory_from_marks
from supermachine_tokyo_fix import dates_for_fix
from test_audited_replay import MARKETS


class AuctionDemandTests(unittest.TestCase):
    def test_result_reads_the_printed_ratio_and_checks_publication_date(self):
        meta = dict(cusip='912796J42', auction_date='2022-03-14', security_term='13-Week',
                    pdf_filenm_comp_results='R_20220314_1.pdf', bid_to_cover_ratio='8.99')
        text = ('For Immediate Release\nMarch 14, 2022 202-504-3550\nTREASURY AUCTION RESULTS\n'
                'CUSIP Number 912796J42\n5Bid-to-Cover Ratio: $100/$50 = 2.00\n')
        source = verified_release(meta, text)
        self.assertEqual(source.demand, D('2.00'))
        self.assertEqual(source.date, date(2022, 3, 14))
        with self.assertRaisesRegex(ValueError, 'printed release date'):
            verified_release(meta, text.replace('March 14', 'March 15'))

    def test_only_the_largest_deviation_advances_on_one_next_weekday(self):
        friday = date(2023, 3, 3)
        history = [Release(friday - timedelta(weeks=i), f'OLD{i:06}', week, D('2.50'), 'fixture')
                   for week in (4, 8) for i in range(1, 9)]
        current = [Release(friday, '912796J42', 4, D('2.66'), 'first'),
                   Release(friday, '912796J43', 8, D('2.20'), 'second')]
        later = Release(friday + timedelta(weeks=1), '912796J44', 8, D('8.50'), 'unavailable')
        next_weekday = date(2023, 3, 6)
        result = decisions([later, *current, *history])[next_weekday]
        self.assertEqual(result['cusip'], '912796J43')
        self.assertEqual(result['side'], 'buy')
        self.assertEqual(result, decisions([*current, *history])[next_weekday])

    def test_missing_earlier_same_tenor_releases_block_a_signal(self):
        prior = date(2023, 3, 3)
        history = [Release(prior - timedelta(weeks=i), '012345678', 4, D(5), 'fixture')
                   for i in range(1, 8)]
        history.append(Release(prior, '912796J42', 4, D(1), 'latest'))
        self.assertEqual(decisions(history), {})

    def test_tokyo_calendar_does_not_shift_a_holiday_settlement_date(self):
        days = [date(2022, 5, 4), date(2022, 5, 5), date(2022, 5, 6), date(2022, 5, 31)]
        self.assertEqual(dates_for_fix(days), [date(2022, 5, 31)])

    def test_early_utc_inventory_reads_the_prior_source_date_and_keeps_a_late_close(self):
        day = date(2022, 5, 2)
        mark = dict(cut=datetime(2022, 5, 2, 0, 20, tzinfo=UTC),
                    end=datetime(2022, 5, 2, 0, 56, tzinfo=UTC),
                    bid=D('.934630'), ask=D('.934740'))
        source = (b'20220501 192000150,0.934630,0.934740,0\n'
                  b'20220501 200200000,0.935110,0.935220,0\n')
        archive = SimpleNamespace(read=lambda pair, month: source, hashes={})
        cfg = {'account_model': {'stop_gap_ticks': 20, 'free_margin': '100'}}
        with patch('supermachine_equity_handoff.settings', return_value={FX: MARKETS['USDCHF']}):
            report = inventory_from_marks(archive, cfg, ('202205',), [day], {day: mark},
                                          persistent_exit=True)
        result = report['windows']['2022-05-02']
        self.assertEqual(result['entry']['time'], datetime(2022, 5, 2, 0, 20, 0, 150000, UTC))
        self.assertEqual(result['exit'], '20220501 200200000')
        self.assertEqual(report['eligible_windows'], 1)
