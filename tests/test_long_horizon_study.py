"""Check lagged inputs, calendar handling and the sequential target screen."""
from datetime import UTC, date, datetime, timedelta, timezone
import unittest

from execution_offline import D
from long_horizon_study import SEASON_MARK, generate_signals, month_end, oil_signal, phase_screen


class LongHorizonTests(unittest.TestCase):
    def test_month_end_uses_last_weekday(self):
        self.assertEqual(month_end(date(2026, 5, 1)), date(2026, 5, 29))

    def test_month_end_skips_after_missing_month_and_resumes_with_fresh_reference(self):
        observed = {'USDCAD': {
            (date(2026, 1, 30), SEASON_MARK): (D('1.3500'), D('1.3502')),
            (date(2026, 3, 31), SEASON_MARK): (D('1.3800'), D('1.3802')),
            (date(2026, 4, 30), SEASON_MARK): (D('1.4000'), D('1.4002')),
        }}
        entry, exit_signal = generate_signals(observed, [])['month-end']
        self.assertEqual(entry.time.date(), date(2026, 4, 30))
        self.assertEqual(entry.action, 'sell')
        self.assertEqual(exit_signal.action, 'close')

    def test_oil_signal_ignores_observations_inside_the_publication_buffer(self):
        day = date(2026, 8, 19)
        days = [day - timedelta(days=n) for n in range(30, 9, -1)]
        prices = [D(70)] * 20 + [D(75)]
        self.assertEqual(oil_signal(day, days + [day - timedelta(days=9)], prices + [D(60)]),
                         'sell')

    def test_phases_use_separate_balances_and_two_distinct_days_each(self):
        def trade(day, pnl):
            return {'entry_quote': {'time': datetime(2026, 4, day, 15, tzinfo=UTC)},
                    'exit_quote': {'time': datetime(2026, 4, day, 16, tzinfo=UTC)},
                    'net_pnl': D(pnl)}

        trades = [trade(1, '210'), trade(1, '200'), trade(2, '1'),
                  trade(2, '500'), trade(3, '205'), trade(6, '1')]
        result = phase_screen(trades)
        self.assertEqual(result['phase_one_hit'], '2026-04-02')
        self.assertEqual(result['phase_two_hit'], '2026-04-06')

    def test_overnight_close_does_not_add_an_entry_day(self):
        def trade(entry, exit_at, pnl):
            return {'entry_quote': {'time': datetime.fromisoformat(f'2026-04-{entry}+00:00')},
                    'exit_quote': {'time': datetime.fromisoformat(f'2026-04-{exit_at}+00:00')},
                    'net_pnl': D(pnl)}

        trades = [trade('01T09:00', '01T10:00', '210'),
                  trade('01T11:00', '02T08:00', '200'),
                  trade('02T22:01', '02T22:30', '1')]
        self.assertIsNone(phase_screen(trades[:2])['phase_one_hit'])
        result = phase_screen(trades, server_zone=timezone(timedelta(hours=2)))
        self.assertEqual(result['phase_one_hit'], '2026-04-03')
