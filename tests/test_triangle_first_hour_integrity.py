import csv
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.triangle_first_hour_integrity import (
    FIRST_START_MS as START, FIRST_END_MS as END, HEADER,
    PAIRS, audit, inspect_source, hash_file,
)


class FirstHourIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.p = {s: self.root / ("TRZ_FROZEN_" + s + ".csv") for s in PAIRS}
        self.rows = {
            "AUDUSD": [(START + 100, ".66420", ".66425", 1, 1, 1),
                       (START + 1000, ".66421", ".66426", 1, 1, 1),
                       (END - 100, ".66423", ".66427", 1, 1, 1)],
            "AUDJPY": [(START + 100, "105.765", "105.771", 1, 1, 1),
                       (START + 1000, "105.766", "105.772", 1, 1, 1),
                       (END - 100, "105.767", "105.772", 1, 0, 1)],
            "USDJPY": [(START + 100, "159.227", "159.231", 1, 1, 1),
                       (START + 1000, "159.228", "159.231", 1, 0, 1),
                       (END - 100, "159.227", "159.231", 1, 0, 1)],
        }
        self.update_files()

    def update_files(self, *, header=None):
        for sym in PAIRS:
            with self.p[sym].open("w", newline="") as f:
                w = csv.writer(f, delimiter=";")
                w.writerow(header if header is not None else HEADER)
                w.writerows(self.rows[sym])

    def inputs(self):
        return {s: (self.p[s], hash_file(self.p[s])) for s in PAIRS}

    def test_success_pins_hash_and_asof_grid(self):
        result = audit(self.inputs())
        self.assertEqual(result["status"], "SOURCE_QUALITY_WINDOW_ONLY_NOT_ALPHA")
        self.assertEqual(result["per_pair"]["AUDUSD"]["ticks"], 3)
        self.assertGreaterEqual(result["all_three_quotes_within_250ms_at_integer_second_count"], 1)
        self.assertEqual(result["independent_server_clock_to_utc"], "UNVERIFIED")
        self.assertEqual(result["economic_opportunity_or_alpha"], "NOT_TESTED")

    def test_correct_executable_side_spreads(self):
        result = audit(self.inputs())
        self.assertEqual(Decimal(result["per_pair"]["AUDUSD"]["minimum_spread_pips"]), Decimal(".4"))
        self.assertEqual(Decimal(result["per_pair"]["AUDJPY"]["minimum_spread_pips"]), Decimal(".5"))

    def test_mismatched_original_sha_fails(self):
        sources = self.inputs()
        sources["AUDUSD"] = (self.p["AUDUSD"], "0" * 64)
        with self.assertRaisesRegex(ValueError, "SHA256 mismatch"):
            audit(sources)

    def test_missing_pair_fails(self):
        sources = self.inputs()
        del sources["AUDJPY"]
        with self.assertRaisesRegex(ValueError, "three original"):
            audit(sources)

    def test_wrong_source_filename_fails(self):
        f = self.root / "WRONG.csv"
        f.write_bytes(self.p["AUDJPY"].read_bytes())
        with self.assertRaisesRegex(ValueError, "filename"):
            inspect_source("AUDJPY", f, hash_file(f))

    def test_wrong_header_fails(self):
        self.update_files(header=["timestamp", "bid", "ask", "bu", "au", "a"])
        with self.assertRaisesRegex(ValueError, "header"):
            audit(self.inputs())

    def test_backwards_millisecond_fails(self):
        r = self.rows["AUDUSD"]
        r[1] = (START + 50, ".66421", ".66426", 1, 1, 1)
        self.update_files()
        with self.assertRaisesRegex(ValueError, "backwards"):
            audit(self.inputs())

    def test_outside_first_hour_fails(self):
        self.rows["USDJPY"][-1] = (END, "159.227", "159.231", 1, 1, 1)
        self.update_files()
        with self.assertRaisesRegex(ValueError, "outside"):
            audit(self.inputs())

    def test_outside_frozen_start_fails(self):
        self.rows["USDJPY"][0] = (START - 1, "159.227", "159.231", 1, 1, 1)
        self.update_files()
        with self.assertRaisesRegex(ValueError, "outside"):
            audit(self.inputs())

    def test_crossed_bid_ask_fails(self):
        self.rows["AUDJPY"][0] = (START + 100, "105.771", "105.765", 1, 1, 1)
        self.update_files()
        with self.assertRaisesRegex(ValueError, "crossed"):
            audit(self.inputs())

    def test_nan_fails(self):
        self.rows["AUDUSD"][0] = (START + 100, "NaN", ".66425", 1, 1, 1)
        self.update_files()
        with self.assertRaisesRegex(ValueError, "invalid or crossed"):
            audit(self.inputs())

    def test_missing_available_flag_fails(self):
        self.rows["AUDJPY"][1] = (START + 1000, "105.765", "105.771", 1, 1, 0)
        self.update_files()
        with self.assertRaisesRegex(ValueError, "unavailable"):
            audit(self.inputs())

    def test_quote_unchanged_update_flags_are_permitted(self):
        self.rows["AUDUSD"][1] = (START + 1000, ".66420", ".66425", 0, 0, 1)
        self.update_files()
        self.assertEqual(audit(self.inputs())["per_pair"]["AUDUSD"]["ticks"], 3)

    def test_duplicate_same_millisecond_retained(self):
        self.rows["AUDUSD"].insert(1, (START + 100, ".66421", ".66426", 1, 1, 1))
        self.update_files()
        self.assertEqual(audit(self.inputs())["per_pair"]["AUDUSD"]["duplicate_server_milliseconds_preserved"], 1)

    def test_no_source_near_hour_start_fails(self):
        self.rows["AUDJPY"] = [(START + 60001, "105.765", "105.771", 1, 1, 1),
                               (END - 100, "105.766", "105.772", 1, 1, 1)]
        self.update_files()
        with self.assertRaisesRegex(ValueError, "first or last 60"):
            audit(self.inputs())

    def test_no_source_near_hour_end_fails(self):
        self.rows["AUDJPY"][-1] = (END - 60001, "105.767", "105.772", 1, 1, 1)
        self.update_files()
        with self.assertRaisesRegex(ValueError, "first or last 60"):
            audit(self.inputs())

    def test_unaligned_seconds_not_claimed_synchronized(self):
        self.rows["AUDUSD"][1] = (START + 1300, ".66421", ".66426", 1, 1, 1)
        self.rows["AUDJPY"][1] = (START + 1500, "105.766", "105.772", 1, 1, 1)
        self.rows["USDJPY"][1] = (START + 1700, "159.228", "159.231", 1, 1, 1)
        self.update_files()
        self.assertEqual(audit(self.inputs())["all_three_quotes_within_250ms_at_integer_second_count"], 0)


if __name__ == "__main__":
    unittest.main()
