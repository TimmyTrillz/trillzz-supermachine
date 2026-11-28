import unittest

from emom.runner import (
    EXPECTED_MANIFEST_SHA256, EXPECTED_PREREG_SHA256,
    real_run_allowed, run_real_research, run_synthetic_pipeline,
    verify_hash_values,
)


class RunnerIntegrationTests(unittest.TestCase):
    def test_runner_refuses_unsealed_inputs(self):
        with self.assertRaisesRegex(ValueError, "preregistration SHA-256 mismatch"):
            verify_hash_values("0" * 64, EXPECTED_MANIFEST_SHA256)
        with self.assertRaisesRegex(ValueError, "MANIFEST.csv SHA-256 mismatch"):
            verify_hash_values(EXPECTED_PREREG_SHA256, "0" * 64)

    def test_synthetic_end_to_end_reaches_path_twins(self):
        result = run_synthetic_pipeline(EXPECTED_PREREG_SHA256,
                                        EXPECTED_MANIFEST_SHA256)
        self.assertTrue(result["synthetic_only"])
        self.assertFalse(result["real_data_read"])
        self.assertEqual(result["substrategy_count"], 120)
        self.assertEqual(result["aggregation_weight_count"], 120)
        self.assertEqual(result["opened_position_count"], 6)
        self.assertEqual(result["twin_count"], 10_000)
        self.assertEqual(result["twin_seed"], 20261127)
        self.assertEqual(result["twin_result_count"], 10_000)

    def test_real_path_requires_both_owner_flag_and_reviewer_readiness(self):
        with self.assertRaisesRegex(PermissionError, "reviewer readiness"):
            real_run_allowed(True, False)
        with self.assertRaisesRegex(PermissionError, "--real-run-authorised"):
            real_run_allowed(False, True)
        self.assertIsNone(real_run_allowed(True, True))
        with self.assertRaisesRegex(PermissionError, "--real-run-authorised"):
            run_real_research(None, None)


if __name__ == "__main__":
    unittest.main()
