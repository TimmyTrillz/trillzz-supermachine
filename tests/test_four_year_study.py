"""Check publication buffers and directional rules for the macro study."""
from datetime import UTC, date, datetime, timedelta
import json
import unittest
from unittest.mock import patch
from zoneinfo import ZoneInfo

from execution_offline import D
from backtest_offline import replay_settings
from four_year_study import (PersistentExitReplay, crowding_directions, equity_direction, second_phase,
                             treasury_direction)
from portfolio_replay import NamedSignal
from test_backtest import SETTINGS


class FourYearTests(unittest.TestCase):
    def test_crowding_ignores_the_recent_report(self):
        day = date(2026, 4, 6)
        dates = [day - timedelta(days=60 + 7 * offset) for offset in range(26, -1, -1)]
        values = [D(index % 2) / 100 for index in range(26)] + [D('.10')]
        self.assertEqual(crowding_directions(day, {
            'AUDUSD': (dates + [day - timedelta(days=53)], values + [D('-.40')]),
        }), [('AUDUSD', True)])

    def test_treasury_rule_requires_both_a_short_yield_move_and_curve_shift(self):
        before = (D('4.00'), D('3.75'))
        self.assertIs(treasury_direction([before] * 5 + [(D('4.15'), D('3.78'))]), True)
        self.assertIsNone(treasury_direction([before] * 5 + [(D('4.15'), D('3.88'))]))

    def test_equity_rule_waits_for_a_reversal(self):
        values = [(D(5000),)] * 5 + [(D(4800),), (D(4840),)]
        self.assertIs(equity_direction(values), False)
        self.assertIsNone(equity_direction(values[:-1] + [(D(4802),)]))

    def test_second_phase_replays_a_fresh_account_after_target_day(self):
        with (patch('four_year_study.PortfolioReplay') as create,
              patch('four_year_study.fill_quotes') as fill):
            account = {'starting_equity': '5000', 'server_zone': 'Etc/GMT-2'}
            fresh = create.return_value
            fresh.trades = [
                {'entry_quote': {'time': datetime(2026, 3, entry, 14, tzinfo=UTC)},
                 'exit_quote': {'time': datetime(2026, 3, exit_day, 13 + hours, tzinfo=UTC)},
                 'net_pnl': D(net)}
                for entry, exit_day, hours, net in ((3, 3, 2, 140), (3, 4, 0, 70), (4, 4, 3, 1))
            ]
            standalone = fresh.trades
            fresh.trades = standalone[:2]
            self.assertIsNone(second_phase([], [], {}, ('crowding',), account, '2026-03-02'))
            fresh.trades = standalone
            create.reset_mock()
            fill.reset_mock()
            self.assertEqual(second_phase([], [], {}, ('crowding',), account, '2026-03-02'),
                             '2026-03-04')
            create.assert_called_once_with([], {}, names=('crowding',), account=account)
            fill.assert_called_once_with([], {}, (fresh,), after=date(2026, 3, 2),
                                         server_zone=ZoneInfo('Etc/GMT-2'))

    def test_persistent_close_uses_the_next_real_quote_and_charges_rollover(self):
        settings = SETTINGS | {'symbol': 'AUDUSD', 'latency_ms': 0, 'max_wait_ms': 1500}
        market = replay_settings(json.dumps(settings).encode())
        account = {'starting_equity': '5000', 'free_margin': '100', 'provider_daily_budget': '200',
                   'server_zone': 'UTC', 'stop_gap_ticks': 2}
        start = datetime(2026, 11, 19, 15, tzinfo=UTC)
        signals = [NamedSignal(start, 'buy', D('.6950'), 'rule', 'AUDUSD'),
                   NamedSignal(start + timedelta(hours=1), 'close', None, 'rule', 'AUDUSD')]
        replay = PersistentExitReplay(signals, {'AUDUSD': market}, names=['rule'], account=account)
        replay.on_market_quote(start, 'AUDUSD', D('.7000'), D('.7002'))
        replay.on_market_quote(start + timedelta(seconds=1), 'AUDUSD', D('.7000'), D('.7002'))
        reopened = start + timedelta(days=1)
        replay.on_market_quote(reopened, 'AUDUSD', D('.7010'), D('.7012'))
        trade, = replay.trades
        self.assertEqual(trade['exit_quote']['time'], reopened)
        self.assertEqual(trade['modeled_financing'], D('.04'))
        self.assertEqual(trade['net_pnl'], D('.51'))
