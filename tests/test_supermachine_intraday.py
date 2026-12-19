"""Check causal clocks, distinct entry rules, and timed close ownership."""
from datetime import UTC, date, datetime, timedelta
import unittest

from execution_offline import D
from portfolio_replay import NamedSignal
from supermachine_intraday import IntervalReplay, evaluate, quote_pressure, timeframes
from test_audited_replay import ACCOUNT, MARKETS, stamp


class IntradayTests(unittest.TestCase):
    def test_anchor_can_fade_a_deviation_and_cash_open_follows_its_move(self):
        day = date(2021, 11, 15)
        slots = timeframes([day], ('anchor', 'cash-open'))[day]
        def marks(times, prices):
            return {t: (b'', D(p), D(p) + D('.0001')) for t, p in zip(times, prices)}

        name, cut, _, priors = slots[0]
        anchor = marks((*priors, cut), ['1.0000'] * 5 + ['1.0021'])
        self.assertEqual(evaluate(name, {'USDCHF': anchor}, cut, priors)[:2], ('USDCHF', 'sell'))
        name, cut, _, priors = slots[-1]
        opening = marks((*priors, cut), ['1.0000', '1.0010', '1.0020'])
        self.assertEqual(evaluate(name, {'USDCHF': opening}, cut, priors)[:2], ('USDCHF', 'buy'))
        self.assertEqual(cut, datetime(2021, 11, 15, 14, 40, tzinfo=UTC))

    def test_close_from_an_older_signal_cannot_liquidate_the_new_position(self):
        entry = stamp('15:10:00')
        old_close, close = stamp('15:30:00'), stamp('16:00:00')
        signals = [NamedSignal(entry, 'buy', D('.93000'), 'anchor', 'USDCHF'),
                   NamedSignal(old_close, 'close', None, 'anchor', 'USDCHF'),
                   NamedSignal(close, 'close', None, 'anchor', 'USDCHF')]
        replay = IntervalReplay(signals, MARKETS, names=('anchor',), account=ACCOUNT,
                                close_at={('anchor', entry): close}, max_quote_age=timedelta(seconds=1),
                                financing_per_lot=lambda *args: D(0),
                                planned_financing_per_lot=lambda *args: D(0))
        for clock in ('15:09:59', '15:10:01', '15:30:01', '16:00:01'):
            replay.on_market_quote(stamp(clock), 'USDCHF', D('.93463'), D('.93474'))
        trade, = replay.result()['trades']
        self.assertEqual(trade['exit_signal_time'], close)

    def test_quote_pressure_counts_only_one_sided_spread_improvement_before_cutoff(self):
        cut = datetime(2021, 10, 1, 7, 30, tzinfo=UTC)
        rows = [f'20211001 0229{i:02}000,{D(1) + D(".00001") * i},1.00025,0\n'
                for i in range(23)]
        rows.append('20211001 023000000,0.5000,0.5001,0\n')
        quality, count, side, bid, ask = quote_pressure(''.join(rows).encode(), {cut})[cut]
        self.assertEqual((quality, count, side, bid, ask),
                         (D(1), 22, 'buy', D('1.00022'), D('1.00025')))

    def test_usd_quote_conversion_includes_adverse_entry_slippage(self):
        entry = stamp('15:10:00')
        close = stamp('16:00:00')
        signals = [NamedSignal(entry, 'buy', D('.99600'), 'anchor', 'AUDUSD')]
        replay = IntervalReplay(signals, {'AUDUSD': MARKETS['USDCHF']}, names=('anchor',),
                                account=ACCOUNT, close_at={('anchor', entry): close},
                                max_quote_age=timedelta(seconds=1), financing_per_lot=lambda *args: D(0),
                                planned_financing_per_lot=lambda *args: D(0))
        for clock in ('15:09:59', '15:10:01'):
            replay.on_market_quote(stamp(clock), 'AUDUSD', D('.99999'), D('1.00000'))
        self.assertEqual(replay.signal_counts['entry_filled'], 0)
        self.assertEqual(replay.signal_counts['account_rejections'], 1)
