"""Check the timing and costs of the multi-day strategy."""
from datetime import UTC, datetime, timedelta
import unittest

from execution_offline import D
from nzd_weekly_trend import WeeklyTrend, rollovers


class WeeklyTrendTests(unittest.TestCase):
    def test_monday_signal_uses_last_quote_before_the_daily_mark(self):
        strategy = WeeklyTrend()
        monday = datetime(2025, 9, 22, 20, tzinfo=UTC)
        days = [monday - timedelta(days=offset) for offset in range(23, 0, -1)
                if (monday - timedelta(days=offset)).weekday() < 5][-14:]
        for index, day in enumerate(days):
            strategy.record_close(day, D('.5700') + index * D('.0010'),
                                  D('.5702') + index * D('.0010'))
        strategy.on_quote(monday - timedelta(seconds=1), D('.5840'), D('.5842'))
        self.assertEqual(strategy.signals, [])
        strategy.on_quote(monday + timedelta(seconds=1), D('.5900'), D('.5902'))
        entry, exit_signal = strategy.signals
        self.assertEqual((entry.time, entry.action, entry.stop), (monday, 'buy', D('.58170')))
        self.assertEqual(exit_signal.time, monday + timedelta(days=4, hours=-4))

    def test_financing_charges_triple_wednesday_only_if_held_at_rollover(self):
        monday = datetime(2025, 9, 22, 20, tzinfo=UTC)
        self.assertEqual(rollovers(monday, monday + timedelta(days=4, hours=-4)), 6)
        self.assertEqual(rollovers(monday, monday + timedelta(days=2)), 2)


if __name__ == '__main__':
    unittest.main()
