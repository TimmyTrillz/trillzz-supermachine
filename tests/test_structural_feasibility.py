"""Synthetic checks for funding arithmetic, strategy IDs and closed-bar timing."""
from dataclasses import replace
from datetime import date, timedelta
from decimal import Decimal as D
import unittest

from research.account_feasibility import feasibility
from research.monthly_momentum import ClosedSession, monthly_decision
from risk_offline import PaperAccount, PaperOrder, canonical_id, evaluate_paper_proposal


class StructuralTests(unittest.TestCase):
    def test_invisible_variants_fail_closed_on_both_sides(self):
        account = PaperAccount('fixture', 'MT5', 'FUNDED', D('5000'), D('5000'), True, True,
                               D('200'), D('0'), D('0'), D('0'), ('momentum',))
        order = PaperOrder('independent', 'AUDUSD', D('700'), D('10'), D('1'),
                           True, D('0'), True, True, True)
        self.assertTrue(evaluate_paper_proposal(account, order).passes_offline_guard)
        for invisible in ('\u200b', '\u200d', '\u00ad', '\u2060', '\ufe0f', '\ufeff', '\u3164'):
            disguised = 'momen' + invisible + 'tum'
            with self.subTest(invisible=ascii(invisible)):
                self.assertEqual(canonical_id(disguised), '')
                self.assertFalse(evaluate_paper_proposal(account, replace(order, strategy_id=disguised))
                                 .passes_offline_guard)
                malformed = replace(account, active_funded_strategy_ids=(disguised,))
                self.assertIn('funded_strategy_inventory_unknown',
                              evaluate_paper_proposal(malformed, order).reasons)
        self.assertIn('same_strategy_other_funded_account',
                      evaluate_paper_proposal(account, replace(order, strategy_id=' ＭＯＭＥＮＴＵＭ '))
                      .reasons)

    def test_account_economics(self):
        result = feasibility()
        self.assertEqual(result['target_usd'], D('400'))
        self.assertEqual(result['target_net_pips_at_min_lot'], D('4000'))
        self.assertEqual(result['max_usd_per_aud_for_min_lot'], D('1'))
        self.assertEqual(result['max_usd_per_aud_for_two_min_lots'], D('.50'))
        self.assertEqual(result['trade_cap_at_4900_usd'], D('12.25'))

    def test_month_end_uses_only_closed_history_and_entries_are_later(self):
        start, end = date(2017, 1, 1), date(2018, 2, 2)
        calendar = [start + timedelta(days=index) for index in range((end - start).days + 1)
                    if (start + timedelta(days=index)).weekday() < 5]
        cutoff = date(2018, 1, 31)
        history = []
        for index, day in enumerate(calendar):
            if day <= cutoff:
                close = D('.70') + D(index) / D('100000')
                history.append(ClosedSession(day, close + D('.001'), close - D('.001'), close))
        decision = monthly_decision(history, calendar, cutoff)
        self.assertEqual((decision.direction, decision.earliest_entry_session, decision.stop_distance),
                         (1, date(2018, 2, 1), D('.006')))
        self.assertIsNone(monthly_decision(history[:-1], calendar, cutoff))
        with self.assertRaisesRegex(ValueError, 'has not closed'):
            monthly_decision(history, calendar, cutoff - timedelta(days=1))
        with self.assertRaisesRegex(ValueError, 'disagree'):
            monthly_decision(history[:-2] + history[-1:], calendar, cutoff)

    def test_sealed_history_rejected(self):
        bar = ClosedSession(date(2016, 12, 30), D('.72'), D('.71'), D('.715'))
        with self.assertRaisesRegex(ValueError, 'outside'):
            monthly_decision([bar], [bar.session], bar.session)
