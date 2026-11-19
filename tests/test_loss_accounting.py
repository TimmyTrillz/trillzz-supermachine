from datetime import date
from decimal import Decimal as D
import unittest

from research.d1_loss_audit import LEDGERS, audit
from research.feasibility_gate import capacity_gate
from research.loss_accounting import LossAccount


class LossAccountingTests(unittest.TestCase):
    def test_three_named_shock_fade_losses_and_halt(self):
        scenario = audit(LEDGERS.read_bytes())['scenarios']['shock_fade/2/adverse']
        self.assertEqual(scenario['first_halt'], '2018-03-16')
        self.assertEqual(scenario['governed_rows'], 2)
        self.assertEqual(scenario['later_historical_rows'], 37)
        for item, loss, reserve in zip(scenario['focus'],
                                      ('15.53', '28.84', '14.13'),
                                      ('8.4761875', '11.1551875', '7.358875'), strict=True):
            with self.subTest(day=item['day']):
                self.assertEqual((item['loss'], item['reserve']), (D(loss), D(reserve)))
                day = date.fromisoformat(item['day'])
                account = LossAccount()
                account.admit(day, D(reserve), D('700'))
                self.assertEqual(account.settle(-D(loss), day),
                                 ('reserved_loss_exceeded', 'entry_trade_cap_exceeded'))
                self.assertEqual(account.equity, 5000 - D(loss))
                with self.assertRaisesRegex(ValueError, 'halted'):
                    account.admit(date(2020, 6, 3), D(1), D(700))

    def test_gross_daily_loss_and_floor_are_independent(self):
        day = date(2020, 1, 2)
        account = LossAccount()
        for _ in range(4):
            account.admit(day, D(12), D(700))
            self.assertEqual(account.settle(D(-12), day), ())
        account.admit(day, D(2), D(700))
        self.assertEqual(account.settle(D(10), day), ())
        with self.assertRaisesRegex(ValueError, 'budget'):
            account.admit(day, D(3), D(700))
        account.admit(day, D(2), D(700))
        self.assertIn('daily_cap_exceeded', account.settle(D(-3), day))
        floor = LossAccount(D(4852))
        floor.admit(day, D(2), D(700))
        self.assertIn('equity_floor_breached', floor.settle(D(-3), day))

    def test_capacity_requires_evidence_and_meets_400_dollar_boundary(self):
        self.assertEqual(capacity_gate()['decision'], 'blocked')
        self.assertEqual(capacity_gate(eligible_opportunities=200, net_pips_lower_estimate=D(-1))
                         ['decision'], 'reject')
        self.assertEqual(capacity_gate(eligible_opportunities=200, net_pips_lower_estimate=D(19))
                         ['decision'], 'reject')
        self.assertEqual(capacity_gate(eligible_opportunities=200, net_pips_lower_estimate=D(20))
                         ['screened_net_usd'], D(400))
