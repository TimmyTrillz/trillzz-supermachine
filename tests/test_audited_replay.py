"""Reproduce the omitted Treasury exit and exercise fail-closed replay."""
from datetime import datetime, timedelta
import unittest

from audited_replay import AuditedReplay, UnpriceableExit
from execution_offline import Contract, Costs, D
from four_year_study import PersistentExitReplay
from nzd_weekly_trend import rollovers
from portfolio_replay import NamedSignal, PortfolioReplay


def stamp(clock):
    return datetime.fromisoformat(clock if 'T' in clock else f'2023-02-28T{clock}+00:00')


def signal(clock, action, stop=None):
    return NamedSignal(stamp(clock), action, D(stop) if stop else None, 'treasury-curve', 'USDCHF')


MARKETS = {'USDCHF': ({}, Contract(D(100000), D('.00001'), D('.01'), D('.01'), D(1),
                                 D(1), D(1), D(1), D(2400), 'historical regression fixture'),
                      Costs(1, D(4), D(0)), D('.01'), timedelta(milliseconds=100),
                      timedelta(seconds=30))}
ACCOUNT = dict(starting_equity='5000', free_margin='100', provider_daily_budget='200',
               server_zone='UTC', stop_gap_ticks=20)


class AuditedReplayTests(unittest.TestCase):
    def replay(self, *signals, klass=AuditedReplay, planned_debit=D(0)):
        data = dict(names=['treasury-curve'], account=ACCOUNT)
        if klass is AuditedReplay:
            data.update(max_quote_age=timedelta(seconds=2),
                        financing_per_lot=lambda symbol, side, start, end: D(8) * rollovers(start, end),
                        planned_financing_per_lot=lambda symbol, side, start: planned_debit)
        return klass(signals, MARKETS, **data)

    def quote(self, replay, clock, bid='.934630', ask='.934740', **settings):
        replay.on_market_quote(stamp(clock), 'USDCHF', D(bid), D(ask), **settings)

    def enter(self, replay):
        self.quote(replay, '15:29:59')
        self.quote(replay, '15:30:00.336')

    def treasury(self, klass=AuditedReplay):
        return self.replay(signal('15:30:00', 'buy', '.93287'), signal('16:00:00', 'close'),
                           klass=klass)

    def test_historical_missed_treasury_exit(self):
        # USDCHF, 2023-02-28 HistData. The next delivered quote was 17:00:00.064 UTC.
        old, audited = self.treasury(PortfolioReplay), self.treasury()
        for replay in (old, audited):
            self.enter(replay)
            self.quote(replay, '17:00:00.064', '.937630', '.937760')
        self.assertIsNotNone(old.result()['open_position'])
        trade, = audited.result()['trades']
        self.assertEqual(trade['exit_quote']['time'], stamp('17:00:00.064'))
        self.assertEqual(trade['exit_signal_time'], stamp('16:00:00'))
        self.assertEqual(trade['exit_price'], D('.93762'))

    def test_close_for_another_symbol_cannot_close_the_position(self):
        signals = (signal('15:30:00', 'buy', '.93287'),
                   NamedSignal(stamp('16:00:00'), 'close', None, 'treasury-curve', 'USDCAD'))
        replay = PortfolioReplay(signals, MARKETS | {'USDCAD': MARKETS['USDCHF']},
                                 names=['treasury-curve'], account=ACCOUNT)
        replay.on_market_quote(stamp('15:29:59'), 'USDCAD', D('1.3499'), D('1.3500'))
        self.enter(replay)
        self.quote(replay, '16:00:00.336')
        self.assertIsNotNone(replay.position)
        self.assertEqual(replay.signal_counts['strategy_conflicts'], 1)

    def test_persistent_close_keeps_original_instruction_after_other_signals(self):
        signals = (signal('15:30:00', 'buy', '.93287'), signal('16:00:00', 'close'),
                   NamedSignal(stamp('17:00:00'), 'close', None, 'treasury-curve', 'USDCAD'),
                   signal('17:00:00', 'close'))
        replay = PersistentExitReplay(signals, MARKETS | {'USDCAD': MARKETS['USDCHF']},
                                      names=['treasury-curve'], account=ACCOUNT)
        replay.on_market_quote(stamp('15:29:59'), 'USDCAD', D('1.3499'), D('1.3500'))
        self.enter(replay)
        self.quote(replay, '17:00:00.064', '.937630', '.937760')
        trade, = replay.result()['trades']
        self.assertEqual(trade['exit_signal_time'], stamp('16:00:00'))
        self.assertEqual(trade['exit_quote']['time'], stamp('17:00:00.064'))

    def test_stale_locked_and_unpermitted_quotes_cannot_fill_or_mark(self):
        replay = self.treasury()
        self.enter(replay)
        self.quote(replay, '16:00:00.100', '.80000', '.80010', received_at=stamp('16:00:04'))
        self.quote(replay, '16:00:05', '.80000', '.80000')
        self.quote(replay, '16:00:06', '.80000', '.80010', permitted=False)
        self.assertEqual(replay.pending.time, stamp('16:00:00'))
        self.assertFalse(replay.shutdown)
        with self.assertRaises(UnpriceableExit):
            replay.result()
        # A recent delivery of an observation predating the order cannot fill it.
        replay = self.treasury()
        self.enter(replay)
        self.quote(replay, '15:59:59.900', received_at=stamp('16:00:00.200'))
        self.assertEqual(replay.pending.time, stamp('16:00:00'))

    def test_same_timestamp_order_is_stable_and_fill_is_after_signal(self):
        replay = self.treasury()
        self.quote(replay, '15:29:59')
        self.quote(replay, '15:30:00')
        self.assertIsNone(replay.position)
        self.quote(replay, '15:30:00.336')
        self.quote(replay, '15:30:00.336', '.93000', '.93010')
        trade, = replay.result()['trades']
        self.assertEqual(trade['entry_quote']['time'], trade['exit_quote']['time'])
        self.assertEqual(trade['exit_reason'], 'stop')

    def test_gap_stop_outranks_overdue_close_and_preserves_full_loss(self):
        replay = self.treasury()
        self.enter(replay)
        self.quote(replay, '17:00:00.064', '.80000', '.80010')
        result = replay.result()
        trade, = result['trades']
        self.assertEqual(trade['exit_reason'], 'stop')
        self.assertLess(trade['net_pnl'], D(-150))
        self.assertEqual(result['ending_realized_equity'], D(5000) + trade['net_pnl'])
        self.assertTrue(replay.daily_paused)
        self.assertTrue(result['shutdown'])

    def test_rollover_debit_counts_in_equity_and_in_closed_pnl(self):
        replay = self.replay(signal('2023-03-01T21:30:00+00:00', 'buy', '.93287'),
                             signal('2023-03-01T21:59:59+00:00', 'close'), planned_debit=D(24))
        for clock in ('21:29:59', '21:30:00.336', '22:00:00.123'):
            self.quote(replay, f'2023-03-01T{clock}+00:00')
        result = replay.result()
        trade, = result['trades']
        self.assertEqual(trade['financing_debit'], D('.24'))
        quote_loss = (trade['entry_price'] - trade['exit_price']) * 1000 / trade['exit_quote']['bid']
        self.assertAlmostEqual(trade['net_pnl'], -quote_loss - D('.08') - D('.24'))
        self.assertEqual(result['equity_low'], result['ending_realized_equity'])

    def test_planned_overnight_financing_can_reject_otherwise_admissible_entry(self):
        entry = signal('2023-03-01T21:30:00+00:00', 'buy', '.93287')
        close = signal('2023-03-02T16:00:00+00:00', 'close')
        for debit, expected in ((D(0), 1), (D(1100), 0)):
            with self.subTest(planned_debit=debit):
                replay = self.replay(entry, close, planned_debit=debit)
                self.quote(replay, '2023-03-01T21:29:59+00:00')
                self.quote(replay, '2023-03-01T21:30:00.336+00:00')
                self.assertEqual(replay.signal_counts['entry_filled'], expected)
                self.assertEqual(replay.signal_counts['account_rejections'], 1 - expected)

    def test_floor_stays_active_while_the_timed_close_is_pending(self):
        replay = self.treasury()
        replay.balance = D('4853')
        self.enter(replay)
        replay.financing_per_lot = lambda *args: D(300)
        self.quote(replay, '16:31:00', '.93450', '.93460')
        trade, = replay.result()['trades']
        self.assertEqual(trade['exit_reason'], 'equity_floor')

    def test_daily_pause_blocks_reentry_but_resets_on_next_flat_server_day(self):
        replay = self.replay(
            signal('15:30:00', 'buy', '.93287'), signal('16:00:00', 'buy', '.93287'),
            signal('2023-03-01T15:30:00+00:00', 'buy', '.93287'),
            signal('2023-03-01T16:00:00+00:00', 'close'))
        self.enter(replay)
        self.quote(replay, '15:40:00', '.88500', '.88510')
        self.assertTrue(replay.daily_paused)
        self.assertFalse(replay.shutdown)
        self.quote(replay, '16:00:00.336')
        self.assertEqual(replay.result()['closed_trades'], 1)
        self.quote(replay, '2023-03-01T15:30:00.336+00:00')
        self.assertIsNotNone(replay.position)
        self.quote(replay, '2023-03-01T16:00:00.336+00:00')
        self.assertEqual(replay.result()['closed_trades'], 2)

    def test_end_of_feed_blocks_even_if_timed_close_not_yet_delivered(self):
        replay = self.treasury()
        self.enter(replay)
        with self.assertRaisesRegex(UnpriceableExit, 'treasury-curve USDCHF'):
            replay.result()
