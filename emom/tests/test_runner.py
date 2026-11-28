import unittest
from datetime import date
from pathlib import Path
import tempfile

from emom.runner import (
    EXPECTED_MANIFEST_SHA256, EXPECTED_PREREG_SHA256,
    _latest_marks, real_run_allowed, run_real_research,
    run_synthetic_pipeline, simple_spot_return, verify_hash_values,
    verify_swap_export_hash,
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

    def test_swap_export_hash_is_required(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "synthetic-spec.csv"
            path.write_text("synthetic only", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "swap export SHA-256 mismatch"):
                verify_swap_export_hash(path)

    def test_daily_strategy_return_is_simple_and_dropped_weekday_swap_uses_latest_mark(self):
        self.assertAlmostEqual(simple_spot_return(1.1, 1.0), 0.1)
        marks = {date(2020, 1, 6): 1.10, date(2020, 1, 8): 1.12}
        result = _latest_marks(marks, [date(2020, 1, 7)])
        self.assertEqual(result, {date(2020, 1, 7): 1.10})


if __name__ == "__main__":
    unittest.main()
