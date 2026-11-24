import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.demo_tick_subsequence import load, reconcile, FIELDS, START_MS


def item(ms=0, bid='.70000', ask='.70010', bu=1, au=1, available=1):
    from decimal import Decimal as D
    return START_MS+ms, D(bid), D(ask), bu, au, available


class ReconcileTests(unittest.TestCase):
    def test_exact_match(self):
        r=[item(0), item(10, '.70001'), item(20, '.70002')]
        self.assertEqual(reconcile(r, r)['status'], 'CALLBACK_SUBSEQUENCE_MATCH')
        self.assertEqual(reconcile(r, r)['source_records_without_callback'], 0)

    def test_coalesced_callbacks_are_not_reported_as_execution_mismatch(self):
        r=[item(0), item(10), item(20), item(30)]
        a=[r[0], r[3]]
        result=reconcile(r,a)
        self.assertEqual(result['matched_callbacks'],2)
        self.assertEqual(result['source_records_without_callback'],2)
        self.assertFalse(result['independent_vendor_verified'])

    def test_out_of_order_callback_fails(self):
        r=[item(0),item(10),item(20)]
        a=[r[1],r[0]]
        self.assertEqual(reconcile(r,a)['status'], 'CALLBACK_MISMATCH')

    def test_wrong_bid_fails(self):
        r=[item(0)]
        self.assertEqual(reconcile(r,[item(0,bid='.70001')])['status'],'CALLBACK_MISMATCH')

    def test_wrong_update_flags_fails(self):
        r=[item(0)]
        self.assertEqual(reconcile(r,[item(0,bu=0)])['status'],'CALLBACK_MISMATCH')

    def test_identical_milliseconds_with_distinct_quotes(self):
        r=[item(0),item(0,bid='.70001'),item(0,ask='.70011')]
        self.assertEqual(reconcile(r,[r[0],r[2]])['matched_callbacks'],2)

    def test_empty_tapes_not_accepted(self):
        with self.assertRaisesRegex(ValueError,'both tapes'):
            reconcile([], [item(1)])

    def test_strict_input_schema_and_epoch_fence(self):
        with TemporaryDirectory() as temp:
            f=Path(temp)/'tick.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';')
                w.writerow(FIELDS)
                w.writerow((START_MS-1,'.70000','.70010','1','1','1'))
            with self.assertRaisesRegex(ValueError,'pre-approved'): load(f)

    def test_csv_roundtrip_with_duplicate_ms(self):
        with TemporaryDirectory() as temp:
            f=Path(temp)/'tick.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';')
                w.writerow(FIELDS)
                w.writerow(item(5))
                w.writerow(item(5,bid='.70001'))
            self.assertEqual(len(load(f)),2)

    def test_backward_timestamp_rejected(self):
        with TemporaryDirectory() as temp:
            f=Path(temp)/'tick.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';')
                w.writerow(FIELDS)
                w.writerow(item(30))
                w.writerow(item(10))
            with self.assertRaisesRegex(ValueError,'reversed clock'): load(f)

    def test_nonfinite_quotation_rejected(self):
        with TemporaryDirectory() as temp:
            f=Path(temp)/'tick.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';')
                w.writerow(FIELDS)
                w.writerow((START_MS,'NaN','.70010','1','1','1'))
            with self.assertRaisesRegex(ValueError,'invalid bid/ask'): load(f)


if __name__ == '__main__': unittest.main()
