"""Verify fixed same-clock selection and exact matched entry keys."""
from datetime import UTC, datetime, timedelta
from unittest import TestCase

from execution_offline import D
from supermachine_clock_drift import CANDIDATE, CONTROLS, HOLD, PAIRS, matched, nominate, read_marks


class ClockDriftTests(TestCase):
    def test_future_and_equal_cutoff_quotes_do_not_change_mark(self):
        cut = datetime(2026, 10, 5, 7, 10, tzinfo=UTC)
        past = b'20261005 020959999,0.60000,0.60003,0\n'
        later = b'20261005 021000000,0.70000,0.70003,0\n'
        self.assertEqual(read_marks(past + later, {cut}), read_marks(past, {cut}))
        self.assertEqual(read_marks(past + later, {cut})[cut][1], D('0.60000'))

    def test_same_clock_tie_and_unanimous_but_too_small_drift(self):
        cut = datetime(2026, 10, 5, 7, 10, tzinfo=UTC)
        days = [cut - timedelta(days=delta) for delta in range(1, 21)]
        source = {cut: (b'now', D('1'), D('1.00002'))}
        for day in days:
            source[day] = (b'prior-start', D('1'), D('1.00002'))
            source[day + HOLD] = (b'prior-end', D('1.0004'), D('1.00042'))
        cases = dict.fromkeys(PAIRS, {})
        cases['USDJPY'] = source
        cases['USDCAD'] = source
        self.assertEqual(nominate(cut, days, cases)[2:], ('USDCAD', 'buy'))
        for day in days:
            source[day + HOLD] = (b'prior-end', D('1.0001'), D('1.00012'))
        self.assertIsNone(nominate(cut, days, cases))

    def test_two_slots_on_the_same_day_are_distinct_matches(self):
        at = datetime(2026, 10, 5, 7, 10, tzinfo=UTC)
        times = (at, at + timedelta(hours=3), at + timedelta(hours=6))
        def row(clock, pnl):
            return dict(signal={'symbol': 'AUDUSD'}, entry_quote={'time': clock}, net_pnl=D(pnl))

        report = {'runs': {
            CANDIDATE: {'stress': {'trades': [row(times[0], 5), row(times[1], 4)]}},
            CONTROLS[0]: {'stress': {'trades': [row(times[0], 1), row(times[1], 1)]}},
            CONTROLS[1]: {'stress': {'trades': [row(times[0], 2), row(times[2], 3)]}},
        }}
        comparison = matched(report)
        self.assertEqual(comparison['fills'], 1)
        self.assertEqual(comparison['net'][CANDIDATE], D(5))
        self.assertTrue(comparison['beats_controls'])
