import unittest
from dataclasses import replace
from decimal import Decimal as D
from risk_offline import PaperAccount, PaperOrder, evaluate_paper_proposal

class OfflineGuardTests(unittest.TestCase):
    def setUp(self):
        self.account = PaperAccount(
            account_id='synthetic_demo', platform='MT5', stage='CHALLENGE',
            size_usd=D('5000'), equity_usd=D('5000'), approved_ea_addon=True,
            broker_contract_verified=True, firm_daily_remaining_usd=D('200'),
            cumulative_internal_day_loss_usd=D('0'), existing_reserved_stop_risk_usd=D('0'),
            existing_gross_notional_usd=D('0'))
        self.order = PaperOrder(
            strategy_id='unique-example', symbol='AUDUSD', gross_notional_usd=D('900'),
            stop_loss_usd=D('10'), cost_buffer_usd=D('1'),
            exact_broker_lot_grid_verified=True, quote_age_seconds=D('0.2'),
            news_permission_verified=True, no_cross_account_mirroring_verified=True,
            stop_attached=True)
    def assertBlock(self, reason, a=None, o=None):
        result=evaluate_paper_proposal(a or self.account,o or self.order)
        self.assertFalse(result.passes_offline_guard)
        self.assertIn(reason,result.reasons)
    def test_synthetic_pass_is_only_offline_guard(self):
        self.assertTrue(evaluate_paper_proposal(self.account,self.order).passes_offline_guard)
    def test_no_addon(self): self.assertBlock('ea_addon_not_approved', a=replace(self.account,approved_ea_addon=False))
    def test_fifty_thousand_forbidden(self): self.assertBlock('account_size_ineligible', a=replace(self.account,size_usd=D('50000')))
    def test_contract_unknown(self): self.assertBlock('broker_contract_unknown', a=replace(self.account,broker_contract_verified=False))
    def test_unknown_daily(self): self.assertBlock('monetary_input_unverified', a=replace(self.account,firm_daily_remaining_usd=None))
    def test_no_stop(self): self.assertBlock('stop_loss_missing', o=replace(self.order,stop_attached=False))
    def test_trade_risk(self): self.assertBlock('per_trade_risk',o=replace(self.order,stop_loss_usd=D('13')))
    def test_notional_limit(self): self.assertBlock('gross_notional',o=replace(self.order,gross_notional_usd=D('1100')))
    def test_existing_notional(self): self.assertBlock('gross_notional',a=replace(self.account,existing_gross_notional_usd=D('200')))
    def test_internal_daily_guard(self): self.assertBlock('internal_daily_guard',a=replace(self.account,cumulative_internal_day_loss_usd=D('41')))
    def test_equity_floor(self): self.assertBlock('internal_equity_floor',a=replace(self.account,equity_usd=D('4860')))
    def test_stale_quotes(self): self.assertBlock('quote_stale_or_unknown',o=replace(self.order,quote_age_seconds=D('3')))
    def test_news_unknown(self): self.assertBlock('news_permission_unknown',o=replace(self.order,news_permission_verified=False))
    def test_broker_grid_unknown(self): self.assertBlock('broker_lot_grid_unknown',o=replace(self.order,exact_broker_lot_grid_verified=False))
    def test_funded_duplicate_strategy(self):
        self.assertBlock('same_strategy_other_funded_account',a=replace(self.account,stage='FUNDED',active_funded_strategy_ids=('unique-example',)))
    def test_cross_account_mirroring(self): self.assertBlock('multi_account_pattern_not_cleared',o=replace(self.order,no_cross_account_mirroring_verified=False))
    def test_server_daily_remaining(self): self.assertBlock('firm_remaining_guard',a=replace(self.account,firm_daily_remaining_usd=D('10')))
    def test_nan_rejection(self): self.assertBlock('monetary_input_unverified',o=replace(self.order,stop_loss_usd=D('NaN')))
    def test_negative_rejection(self): self.assertBlock('invalid_monetary_input',o=replace(self.order,cost_buffer_usd=D('-1')))
    def test_non_meta_trader(self): self.assertBlock('platform_not_eligible',a=replace(self.account,platform='cTrader'))

if __name__ == '__main__': unittest.main()
