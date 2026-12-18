"""Check lagged inputs, calendar handling and the sequential target screen."""
from datetime import UTC, date, datetime, timedelta
import unittest

from execution_offline import D
from long_horizon_study import month_end, oil_signal, phase_screen


class LongHorizonTests(unittest.TestCase):
    def test_month_end_uses_last_weekday(self):
        self.assertEqual(month_end(date(2026, 5, 1)), date(2026, 5, 29))

    def test_oil_signal_ignores_observations_inside_the_publication_buffer(self):
        day = date(2026, 8, 19)
        days = [day - timedelta(days=n) for n in range(30, 9, -1)]
        prices = [D(70)] * 20 + [D(75)]
        self.assertEqual(oil_signal(day, days + [day - timedelta(days=9)], prices + [D(60)]),
                         'sell')

    def test_phases_use_separate_balances_and_two_distinct_days_each(self):
        def trade(day, pnl):
            return {'exit_quote': {'time': datetime(2026, 4, day, 16, tzinfo=UTC)},
                    'net_pnl': D(pnl)}

        trades = [trade(1, '210'), trade(1, '200'), trade(2, '1'),
                  trade(2, '500'), trade(3, '205'), trade(6, '1')]
        result = phase_screen(trades)
        self.assertEqual(result['phase_one_hit'], '2026-04-02')
        self.assertEqual(result['phase_two_hit'], '2026-04-06')
