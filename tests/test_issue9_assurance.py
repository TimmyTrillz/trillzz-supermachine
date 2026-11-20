from datetime import date, timedelta
from decimal import Decimal as D
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

from research.durable_loss import DurableLossStore
from research.floating_protection import protect_mark
from research.issue9_ledger_audit import usd
from research.mt5_paper_ledger import verify


class Issue9AssuranceTests(unittest.TestCase):
    def test_usd_conversion_directions(self):
        self.assertEqual(usd('USDJPY', D(-150), D(150), D(151)), D(-1))
        self.assertEqual(usd('USDJPY', D(151), D(150), D(151)), D(1))
        self.assertEqual(usd('AUDUSD', D(-3), D('.70'), D('.71')), D(-3))

    def test_floating_floor_persists_and_settlement_is_booked_once(self):
        day = date(2018, 1, 8)
        with TemporaryDirectory() as directory:
            path = Path(directory) / 'account.sqlite'
            store = DurableLossStore.initialize(path, 'assurance')
            with store.mutation() as account:
                account.equity = D('4857')
                account.admit(day, D('6.20'), D(700))
                mark = protect_mark(account, day, D(-8))
                self.assertEqual(mark.marked_equity_usd, D(4849))
                self.assertEqual(mark.breaches, ('floating_floor',))
                self.assertEqual(account.equity, D(4857))
                self.assertEqual(account.daily_losses, 0)
            with DurableLossStore(path, 'assurance').mutation() as account:
                self.assertTrue(account.halted)
                self.assertIsNotNone(account.pending)
                account.settle(D(-2), day)
                self.assertEqual(account.equity, D(4855))
                self.assertEqual(account.daily_losses, D(2))
                with self.assertRaisesRegex(ValueError, 'halted'):
                    account.admit(day + timedelta(days=1), D(1), D(700))

    def test_gross_losses_plus_float_do_not_double_count_reserved_budget(self):
        from research.loss_accounting import LossAccount
        account = LossAccount()
        day = date(2018, 1, 8)
        for _ in range(3):
            account.admit(day, D(12), D(700))
            account.settle(D(-12), day)
        account.admit(day, D(7), D(700))
        self.assertEqual(protect_mark(account, day, D(-8)).daily_loss_with_float_usd, 44)
        self.assertEqual(protect_mark(account, day, D(-15)).breaches, ('floating_daily_cap',))
        self.assertEqual(account.daily_losses, 36)

    def test_ledger_oracle_checks_fill_and_halt(self):
        def row(event, stamp, price, pnl, equity, cumulative, bid, ask):
            return dict(event=event, tester_time=stamp, direction=1, price=price, pnl_usd=pnl,
                        equity_usd=equity, gross_daily_loss=cumulative, bid=bid, ask=ask)
        stamp = 1515369600
        ledger = [
            row('open', stamp, '.7002', '0', '5000', '0', '.7000', '.7001'),
            row('float_halt', stamp+60, '.6399', '-60.4', '5000', '0', '.6400', '.6401'),
            row('close_halt', stamp+60, '.6399', '-60.4', '4939.6', '60.4', '.6400', '.6401'),
        ]
        result = verify(ledger, 12)
        self.assertTrue(result['halted'])
        self.assertEqual(D(result['closed_equity_usd']), D('4939.60'))
        with self.assertRaisesRegex(ValueError, 'balance'):
            verify([*ledger[:2], dict(ledger[2], equity_usd='5000')], 12)
        with self.assertRaisesRegex(ValueError, 'truncated'):
            verify(ledger[:1], 12)

    def test_v2_source_disables_trading_and_marks_float_before_settling(self):
        text = (Path(__file__).resolve().parents[1] / 'mt5' / 'TrillzzPaperReplayV2.mq5').read_text()
        self.assertIn('EnablePaperReplay = false', text)
        self.assertIn('ConfirmProvisionalTesterClock = false', text)
        self.assertIn('!MQLInfoInteger(MQL_TESTER)', text)
        self.assertLess(text.index('Record("float_halt"'), text.index('equity += pnl'))
        self.assertIsNone(re.search(r'\b(?:OrderSend(?:Async)?|CTrade|MqlTradeRequest|PositionOpen|WebRequest)\b', text))
