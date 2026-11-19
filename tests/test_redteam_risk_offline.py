"""Claude red-team findings against risk_offline.py (original left unmodified).

Each test states the DESIRED fail-closed behaviour. They are marked
expectedFailure because the current code does NOT meet it; when the defect
is fixed the test reports 'unexpected success' and the marker must be removed.
These are synthetic fixtures; nothing here certifies broker behaviour.
"""
import unittest
from dataclasses import replace
from decimal import Decimal as D
from risk_offline import PaperAccount, PaperOrder, evaluate_paper_proposal


class RedTeamRiskOffline(unittest.TestCase):
    def setUp(self):
        self.a = PaperAccount('synthetic', 'MT5', 'CHALLENGE', D('5000'), D('5000'), True, True,
                              D('200'), D('0'), D('0'), D('0'))
        self.o = PaperOrder('unique-example', 'AUDUSD', D('900'), D('10'), D('1'), True, D('0.2'),
                            True, True, True)

    def blocked(self, a=None, o=None):
        try:
            r = evaluate_paper_proposal(a or self.a, o or self.o)
        except Exception as e:  # a guard must RETURN a block, not raise
            self.fail(f'raised {type(e).__name__} instead of returning a fail-closed decision')
        return not r.passes_offline_guard

    def test_baseline_still_passes(self):
        self.assertFalse(self.blocked())

    @unittest.expectedFailure
    def test_RT1_nan_account_size_returns_block(self):
        self.assertTrue(self.blocked(a=replace(self.a, size_usd=D('NaN'))))

    @unittest.expectedFailure
    def test_RT2_nan_quote_age_returns_block(self):
        self.assertTrue(self.blocked(o=replace(self.o, quote_age_seconds=D('NaN'))))

    @unittest.expectedFailure
    def test_RT3_float_instead_of_decimal_returns_block(self):
        self.assertTrue(self.blocked(o=replace(self.o, stop_loss_usd=10.0)))

    @unittest.expectedFailure
    def test_RT4_equity_floor_scales_with_account_size(self):
        # $10k account at $9,250 is 7.5% down: past the 3% internal intent (4850/5000)
        # and only $50 above the firm 8% floor ($9,200). Hard-coded $4,850 lets it pass.
        self.assertTrue(self.blocked(a=replace(self.a, size_usd=D('10000'), equity_usd=D('9250'),
                                               firm_daily_remaining_usd=D('400'))))

    @unittest.expectedFailure
    def test_RT5_only_listed_stellar_lite_sizes(self):
        self.assertTrue(self.blocked(a=replace(self.a, size_usd=D('1'))))

    @unittest.expectedFailure
    def test_RT6_strategy_id_cosmetic_variant_is_same_strategy(self):
        # docs forbid 'superficial strategy-ID randomization'; trailing space bypasses check
        a = replace(self.a, stage='FUNDED', active_funded_strategy_ids=('unique-example',))
        self.assertTrue(self.blocked(a=a, o=replace(self.o, strategy_id='unique-example ')))


if __name__ == '__main__':
    unittest.main()
