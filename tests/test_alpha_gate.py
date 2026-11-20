import unittest

from research.alpha_evidence_gate import DEVELOPMENT_REFERENCES, development_status


class AlphaGateTests(unittest.TestCase):
    def test_empty_blocker_list_does_not_advance_missing_evidence(self):
        self.assertEqual(development_status({'development_blockers': []})['status'], 'blocked')

    def test_provisional_cost_reference_does_not_require_authenticated_fees(self):
        refs = {name: 'synthetic fixture reference' for name in DEVELOPMENT_REFERENCES}
        result = development_status(dict(development_references=refs,
                                         promotion_blockers=['authenticated historical fees']))
        self.assertEqual(result['status'], 'provisional_review_only')
        self.assertEqual(result['promotion_status'], 'not_certified_by_this_report')

    def test_rejected_capacity_stays_blocked_even_with_all_references(self):
        refs = {name: 'synthetic fixture reference' for name in DEVELOPMENT_REFERENCES}
        result = development_status(dict(development_references=refs,
                                         development_blockers=['weekly capacity rejected']))
        self.assertEqual(result['status'], 'blocked')
