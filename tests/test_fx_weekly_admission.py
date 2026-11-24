from datetime import datetime, timezone
import unittest
from research.fx_weekly_admission import entry_admission, from_epoch_seconds

UTC=timezone.utc
def utc(day,hour=0,minute=0):
    return datetime.fromisoformat(day+"T"+f"{hour:02d}:{minute:02d}:00").replace(tzinfo=UTC)

class WeeklyAdmissionTests(unittest.TestCase):
    def test_jan2017_friday_15_est_entry_to_16_est_exit_rejected(self):
        r=entry_admission(utc("2017-01-20",20),utc("2017-01-20",21),source_to_utc_verified=True)
        self.assertFalse(r["admitted"])

    def test_jan2017_friday_14_est_entry_to_1445_est_exit_allowed(self):
        r=entry_admission(utc("2017-01-20",19),utc("2017-01-20",19,45),source_to_utc_verified=True)
        self.assertTrue(r["admitted"])

    def test_jan2017_friday_after_16_est_refused(self):
        r=entry_admission(utc("2017-01-20",22),utc("2017-01-20",22,30),source_to_utc_verified=True)
        self.assertFalse(r["admitted"])

    def test_sunday_before_reopen_refused(self):
        r=entry_admission(utc("2017-01-22",21,59),utc("2017-01-22",22,9),source_to_utc_verified=True)
        self.assertFalse(r["admitted"])

    def test_sunday_at_reopen_allowed(self):
        r=entry_admission(utc("2017-01-22",22),utc("2017-01-22",23),source_to_utc_verified=True)
        self.assertTrue(r["admitted"])

    def test_summer_friday_cutoff_20utc(self):
        r=entry_admission(utc("2017-07-21",19,30),utc("2017-07-21",20),source_to_utc_verified=True)
        self.assertFalse(r["admitted"])

    def test_dst_friday_one_week_before_shift(self):
        r=entry_admission(utc("2017-03-10",20),utc("2017-03-10",21),source_to_utc_verified=True)
        self.assertFalse(r["admitted"])

    def test_dst_friday_one_week_after_shift(self):
        r=entry_admission(utc("2017-03-17",19),utc("2017-03-17",20),source_to_utc_verified=True)
        self.assertFalse(r["admitted"])

    def test_unknown_clock_mapping_blocks(self):
        with self.assertRaisesRegex(ValueError,"UTC mapping unverified"):
            entry_admission(utc("2017-01-20",19),utc("2017-01-20",19,40))

    def test_naive_time_blocks(self):
        with self.assertRaisesRegex(ValueError,"timezone-aware UTC"):
            entry_admission(datetime(2017,1,20,19),utc("2017-01-20",19,40),source_to_utc_verified=True)

    def test_negative_hold_blocks(self):
        with self.assertRaisesRegex(ValueError,"invalid planned"):
            entry_admission(utc("2017-01-20",19),utc("2017-01-20",18),source_to_utc_verified=True)

    def test_long_hold_blocks(self):
        with self.assertRaisesRegex(ValueError,"invalid planned"):
            entry_admission(utc("2017-01-20",19),utc("2017-01-23",19),source_to_utc_verified=True)

    def test_friday_to_monday_crossing_rejected_by_duration(self):
        with self.assertRaisesRegex(ValueError,"invalid planned"):
            entry_admission(utc("2017-01-20",19),utc("2017-01-23",19),source_to_utc_verified=True)

    def test_epoch_seconds_consistent(self):
        a=int(utc("2017-01-20",20).timestamp())
        b=int(utc("2017-01-20",21).timestamp())
        self.assertFalse(from_epoch_seconds(a,b,source_to_utc_verified=True)["admitted"])

    def test_boolean_epoch_refused(self):
        with self.assertRaisesRegex(ValueError,"integer epoch"):
            from_epoch_seconds(True,2,source_to_utc_verified=True)

if __name__=="__main__":
    unittest.main()
