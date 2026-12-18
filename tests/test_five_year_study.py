"""Verify quote-counting and lagged rate signals without using fills."""
from datetime import date, timedelta
import unittest

from execution_offline import D
from five_year_study import CCY, QuoteFlow, policy_choices


class FiveYearTests(unittest.TestCase):
    def test_quote_updates_count_only_midpoint_changes(self):
        flow = QuoteFlow()
        for index in range(25):
            quote = D('.7000') + D('.00002') * index
            flow.observe(quote)
            flow.observe(quote)
        self.assertEqual(flow.changes, 24)
        self.assertEqual(flow.direction(), (D(1), 'buy'))

    def test_balanced_updates_do_not_signal(self):
        flow = QuoteFlow()
        for index in range(40):
            flow.observe(D('.70') + D('.0002') * (index % 2))
        self.assertIsNone(flow.direction())

    def test_policy_uses_lagged_changes_and_correct_fx_direction(self):
        day = date(2026, 4, 1)
        dates = (day - timedelta(days=100), day - timedelta(days=10), day - timedelta(days=1))
        histories = {currency: (dates, (D(3), D(3), D(3))) for currency in {'US', *CCY.values()}}
        histories['JP'] = dates, (D('2.0'), D('1.5'), D('4.0'))
        self.assertEqual(policy_choices(day, histories), [('USDJPY', D('1.5'), 'buy')])
