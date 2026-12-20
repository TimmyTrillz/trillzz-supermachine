"""Check the frozen strategy selection, prefix and shared position slot."""
from dataclasses import replace
from datetime import date, timedelta
import unittest

from audited_replay import AuditedReplay
from execution_offline import D
from supermachine_portfolio import NAMES, audited_features, choices, signals_for
from test_audited_replay import ACCOUNT, MARKETS, stamp


class SupermachinePortfolioTests(unittest.TestCase):
    def test_distinct_rules_can_both_signal_on_the_same_quote_snapshot(self):
        orders = choices({'USDCHF': D('.0045'), 'USDJPY': D('.0015'), 'USDCAD': D('.0010')})
        self.assertEqual(orders, {'continuation': ('USDCHF', 'buy'),
                                  'dislocation': ('USDCHF', 'sell')})

    def test_mark_at_or_after_cutoff_cannot_change_the_signal_input(self):
        rows = (b'20230403 065959999,0.9100,0.9101,0\n'
                b'20230403 070000000,0.9300,0.9301,0\n'
                b'20230403 100959999,0.9200,0.9201,0\n'
                b'20230403 101000000,0.9400,0.9401,0\n')
        morning, decision = audited_features(rows)
        self.assertEqual(morning[b'20230403'][1], D('.9100'))
        self.assertEqual(decision[b'20230403'][1], D('.9200'))

    def test_higher_priority_fills_only_one_shared_slot(self):
        day = date(2023, 2, 28)
        marks = (D('.934630'), D('.934740'))
        decisions = {day: [('dislocation', 'USDCAD', 'sell', *marks),
                           ('continuation', 'USDCHF', 'buy', *marks)]}
        markets = MARKETS | {'USDCAD': MARKETS['USDCHF']}
        signals = signals_for(decisions, NAMES, markets)
        for reject in (False, True):
            with self.subTest(reject=reject):
                settings = markets.copy()
                if reject:
                    spec, contract, *args = markets['USDCHF']
                    settings['USDCHF'] = (spec, replace(contract, units_per_lot=D(200000)), *args)
                replay = AuditedReplay(
                    signals, settings, names=NAMES, account=ACCOUNT,
                    financing_per_lot=lambda *args: D(0),
                    planned_financing_per_lot=lambda *args: D(0), max_quote_age=timedelta(seconds=2))
                for clock in ('15:09:59', '15:10:00.336', '19:00:00.336'):
                    for symbol in ('USDCAD', 'USDCHF'):
                        replay.on_market_quote(stamp(clock), symbol, *marks)
                report = replay.result()
                self.assertEqual(report['closed_trades'], 0 if reject else 1)
                if not reject:
                    self.assertEqual(report['trades'][0]['signal']['strategy'], 'continuation')
