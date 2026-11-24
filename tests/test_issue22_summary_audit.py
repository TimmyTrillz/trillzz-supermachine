"""Synthetic integrity mutations against frozen owner-supplied Issue 22 summary.

Original trade tape is NOT available to CI. These tests validate summary
consistency and reported outcome arithmetic, not independent market alpha.
"""
from copy import deepcopy
from decimal import Decimal as D
import json
from pathlib import Path
import unittest

from research.issue22_summary_audit import audit


INPUT=Path(__file__).resolve().parents[1]/"evidence"/"issue22-owner-reported-18-scenarios.json"


class SummaryGateTests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(INPUT.read_text(encoding="utf-8"))

    def test_frozen_18_owner_report_is_consistent(self):
        result=audit(self.data)
        self.assertTrue(result["all_18_scenarios_accounted_for"])
        self.assertTrue(result["all_summary_slippage_increments_match_usd_per_pip"])
        self.assertEqual(result["quote_arrival_breakeven_slippage_each_side_pips"],"1.25")
        self.assertFalse(result["new_after_cost_predictive_alpha_validated"])

    def test_original_two_failed_and_one_watchlisted(self):
        models=audit(self.data)["original_mechanisms"]
        self.assertEqual(models["failed_acceptance"]["promotion"],"REJECT")
        self.assertEqual(models["negative_autocorrelation"]["promotion"],"REJECT")
        self.assertEqual(models["quote_arrival_acceleration"]["promotion"],"NO_ALPHA_PROVEN_WATCHLIST")

    def test_wrong_original_source_hash_fails(self):
        self.data["source"]["sha256"]="0"*64
        with self.assertRaisesRegex(ValueError,"wrong reported native tape"):
            audit(self.data)

    def test_fake_oos_promotion_claim_fails(self):
        self.data["review"]["validated_alpha"]=True
        with self.assertRaisesRegex(ValueError,"invalid source claim"):
            audit(self.data)

    def test_missing_one_scenario_fails(self):
        self.data["all18"].pop()
        with self.assertRaisesRegex(ValueError,"missing or duplicate"):
            audit(self.data)

    def test_duplicate_one_scenario_fails(self):
        self.data["all18"][-1]=deepcopy(self.data["all18"][0])
        with self.assertRaisesRegex(ValueError,"duplicated"):
            audit(self.data)

    def test_incorrect_reported_mean_fails(self):
        self.data["all18"][0]["reported_mean_usd_per_trade"]="10.00"
        with self.assertRaisesRegex(ValueError,"mean cannot reconcile"):
            audit(self.data)

    def test_slippage_not_linear_catches_misreported_totals(self):
        r=next(x for x in self.data["all18"] if x["mechanism"]=="quote_arrival_acceleration"
               and x["variant"]=="original" and x["slip_per_side_pips"]==2)
        r["net_usd"]="0.40"
        r["reported_mean_usd_per_trade"]="0.20"
        with self.assertRaisesRegex(ValueError,"slippage sensitivity"):
            audit(self.data)

    def test_trade_count_change_under_identical_scenario_detected(self):
        r=next(x for x in self.data["all18"] if x["mechanism"]=="quote_arrival_acceleration"
               and x["variant"]=="original" and x["slip_per_side_pips"]==2)
        r["settled_trades"]=3
        r["reported_mean_usd_per_trade"]="-0.100"
        with self.assertRaisesRegex(ValueError,"settled trades changed"):
            audit(self.data)

    def test_nonfinite_cash_is_rejected(self):
        self.data["all18"][0]["net_usd"]="NaN"
        with self.assertRaisesRegex(ValueError,"non-finite"):
            audit(self.data)


if __name__=="__main__":
    unittest.main()
