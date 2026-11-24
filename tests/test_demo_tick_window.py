import csv
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.demo_tick_window import select_window, check_window, sha256_file
from research.demo_tick_subsequence import FIELDS

START=1795428000000
END=1795428300000

class WindowTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir=Path(self.tmp.name)
        self.ref=self.dir/'reference.csv'
        self.cb=self.dir/'callback.csv'
        self.write(self.ref, [(START-2000, '.70000', '.70010',1,1,1),
                              (START+42, '.70001', '.70012',1,1,1),
                              (START+100, '.70002', '.70012',1,0,1),
                              (END-15, '.70005', '.70018',1,1,1),
                              (END, '.70006', '.70018',1,0,1)])
        self.write(self.cb, [(START-1000, '.70000', '.70010',1,1,1),
                             (START+42, '.70001', '.70012',1,1,1),
                             (END-15, '.70005', '.70018',1,1,1),
                             (END, '.70006', '.70018',1,0,1)])

    def write(self,path,rows):
        with path.open('w',newline='') as h:
            w=csv.writer(h,delimiter=';');w.writerow(FIELDS);w.writerows(rows)

    def test_short_window_inside_larger_day_passes(self):
        out=check_window(self.ref,self.cb,START,END,expected_reference_count=3,
                         expected_first_ms=START+42,expected_last_ms=END-15,
                         expected_reference_sha256=sha256_file(self.ref))
        self.assertEqual(out['status'],'CALLBACK_SUBSEQUENCE_MATCH')
        self.assertEqual(out['reference_total_rows'],5)
        self.assertEqual(out['reference_window_rows'],3)
        self.assertEqual(out['callback_total_rows'],4)
        self.assertEqual(out['callback_window_rows'],2)
        self.assertEqual(out['source_records_without_callback'],1)
        self.assertEqual(out['server_utc_offset'],'NOT_INDEPENDENTLY_VERIFIED')

    def test_one_tick_missing_is_failed_not_invented(self):
        self.write(self.cb,[(START+42,'.70001','.70012',1,1,1),
                            (START+102,'.70002','.70012',1,0,1)])
        self.assertEqual(check_window(self.ref,self.cb,START,END)['status'],'CALLBACK_MISMATCH')

    def test_flags_are_preserved_and_compared(self):
        self.write(self.cb,[(START+42,'.70001','.70012',0,1,1)])
        self.assertEqual(check_window(self.ref,self.cb,START,END)['status'],'CALLBACK_MISMATCH')

    def test_known_source_sha256_mismatch(self):
        with self.assertRaisesRegex(ValueError,'SHA-256'):
            check_window(self.ref,self.cb,START,END,expected_reference_sha256='0'*64)

    def test_expected_count_wrong_is_fail_closed(self):
        with self.assertRaisesRegex(ValueError,'expected 1149'):
            check_window(self.ref,self.cb,START,END,expected_reference_count=1149)

    def test_expected_first_tick_wrong(self):
        with self.assertRaisesRegex(ValueError,'first reference'):
            check_window(self.ref,self.cb,START,END,expected_first_ms=START)

    def test_expected_last_tick_wrong(self):
        with self.assertRaisesRegex(ValueError,'last reference'):
            check_window(self.ref,self.cb,START,END,expected_last_ms=END-1)

    def test_end_boundary_is_exclusive(self):
        self.assertEqual(select_window(self.ref,START,END)['window_count'],3)

    def test_invalid_window_before_prospective_start(self):
        with self.assertRaisesRegex(ValueError,'invalid prospective'):
            select_window(self.ref,100,END)

    def test_above_one_hour_refused(self):
        with self.assertRaisesRegex(ValueError,'greater than'):
            select_window(self.ref,START,START+3600001)

    def test_reverse_clock_outside_window_still_refused(self):
        self.write(self.cb,[(START-1,'.7','.8',1,1,1),(START-100,'.7','.8',1,1,1),(START+42,'.7','.8',1,1,1)])
        with self.assertRaisesRegex(ValueError,'reversed'):
            select_window(self.cb,START,END)

    def test_invalid_quote_flags_outside_window_still_refused(self):
        self.write(self.cb,[(START-1,'.7','.8',2,1,1),(START+42,'.7','.8',1,1,1)])
        with self.assertRaisesRegex(ValueError,'invalid quote or flags'):
            select_window(self.cb,START,END)

    def test_nonfinite_price_refused(self):
        self.write(self.cb,[(START+42,'NaN','.8',1,1,1)])
        with self.assertRaisesRegex(ValueError,'invalid quote'):
            select_window(self.cb,START,END)

    def test_empty_selected_callback_refused(self):
        self.write(self.cb,[(START-42,'.7','.8',1,1,1)])
        with self.assertRaisesRegex(ValueError,'both tapes'):
            check_window(self.ref,self.cb,START,END)

    def test_duplicate_millisecond_preserved(self):
        self.write(self.ref,[(START+42,'.7','.8',1,1,1),(START+42,'.71','.8',1,0,1)])
        self.write(self.cb,[(START+42,'.71','.8',1,0,1)])
        self.assertEqual(check_window(self.ref,self.cb,START,END)['source_records_without_callback'],1)

    def test_quote_clock_epoch_fence(self):
        self.write(self.ref,[(1795132800000-1,'.7','.8',1,1,1)])
        with self.assertRaisesRegex(ValueError,'pre-approved'):
            select_window(self.ref,START,END)

if __name__=='__main__':unittest.main()
