import csv
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from research.real_tick_halt_audit import audit, TICK_HEADER, LEDGER_HEADER

T = 1795428000000


def put(path, fields, rows):
    with path.open('w', newline='') as f:
        w = csv.writer(f, delimiter=';')
        w.writerow(fields)
        w.writerows(rows)


def ticks():
    return [
        (T, '.7000', '.7001', 1, 1, 1),           # open
        (T+2501, '.7000', '.7001', 0, 0, 1),     # both old
        (T+2601, '.7000', '.7001', 0, 0, 1),     # repeated warning
        (T+2800, '.7002', '.7003', 1, 1, 1),     # valid restores update ages (NOT halt latch)
        (T+5101, '.7002', '.7003', 0, 0, 1),     # second episode
        (T+5200, '.7002', '.7004', 0, 1, 1),     # bid still old
        (T+6000, '.7002', '.7004', 1, 1, 1),     # close
    ]


def ledger():
    # Each event is exactly as V2Parity emits: second timestamps and same bid/ask.
    rows = [('open',T//1000,1,'.7002',0,5000,0,'.7000','.7001')]
    src=ticks()
    for r in (src[1],src[2],src[4],src[5]):
        rows.append(('quote_halt',r[0]//1000,1,0,0,5000,0,r[1],r[2]))
    rows.append(('close_halt',src[-1][0]//1000,1,'.7001','-.1',4999.9,0,src[-1][1],src[-1][2]))
    return rows


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)
        self.cb=self.path/'callback.csv'
        self.led=self.path/'ledger.csv'
        put(self.cb,TICK_HEADER,ticks())
        put(self.led,LEDGER_HEADER,ledger())

    def test_all_halts_reconciled_and_recurring(self):
        r=audit(self.cb,self.led)
        self.assertEqual(r['status'],'ORIGINAL_HALT_EVENTS_RECONCILED')
        self.assertEqual(r['quote_halt_rows'],4)
        self.assertEqual(r['halt_warnings_after_first_latch'],3)
        self.assertEqual(r['distinct_invalid_callback_runs'],2)
        self.assertEqual(r['longest_consecutive_invalid_callback_run'],2)
        self.assertEqual(r['invalid_or_crossed_price_events'],0)
        self.assertEqual(r['positive_uncrossed_price_with_old_change_flags'],4)
        self.assertTrue(r['virtual_position_remained_open_after_halt'])

    def test_nonexclusive_causes(self):
        r=audit(self.cb,self.led)
        self.assertEqual(r['reason_counts_nonexclusive']['bid_unchanged_over_2000ms'],4)
        self.assertEqual(r['reason_counts_nonexclusive']['ask_unchanged_over_2000ms'],3)

    def test_missing_halt_fails(self):
        rows=ledger()
        put(self.led,LEDGER_HEADER,rows[:2]+rows[3:])
        with self.assertRaisesRegex(ValueError,'missing or mismatched'):
            audit(self.cb,self.led)

    def test_changed_price_mismatch_fails(self):
        rows=ledger()
        change=list(rows[1]); change[-1]='.8000'; rows[1]=tuple(change)
        put(self.led,LEDGER_HEADER,rows)
        with self.assertRaisesRegex(ValueError,'mismatched'):
            audit(self.cb,self.led)

    def test_early_close_missing_fails(self):
        put(self.cb,TICK_HEADER,ticks()[:-1])
        with self.assertRaisesRegex(ValueError,'closing callback'):
            audit(self.cb,self.led)

    def test_reordered_tick_fails(self):
        source=ticks(); source[2],source[3] = source[3],source[2]
        put(self.cb,TICK_HEADER,source)
        with self.assertRaisesRegex(ValueError,'backward'):
            audit(self.cb,self.led)

    def test_missing_open_fails(self):
        put(self.cb,TICK_HEADER,ticks()[1:])
        with self.assertRaisesRegex(ValueError,'entry and closing'):
            audit(self.cb,self.led)

    def test_bad_data_header_fails(self):
        self.cb.write_text('wrong;bid;ask\n1;2;3\n')
        with self.assertRaisesRegex(ValueError,'header'):
            audit(self.cb,self.led)

    def test_invalid_ledger_event_fails(self):
        rows=ledger(); row=list(rows[2]);row[0]='float_halt';rows[2]=tuple(row)
        put(self.led,LEDGER_HEADER,rows)
        with self.assertRaisesRegex(ValueError,'unexpected intervening'):
            audit(self.cb,self.led)

    def test_wrong_ledger_close_type_fails(self):
        rows=ledger();row=list(rows[-1]);row[0]='unresolved';rows[-1]=tuple(row)
        put(self.led,LEDGER_HEADER,rows)
        with self.assertRaisesRegex(ValueError,'single completed'):
            audit(self.cb,self.led)

    def test_prospective_date_fence(self):
        source=ticks(); r=list(source[0]);r[0]=1795132800000-1;source[0]=tuple(r)
        put(self.cb,TICK_HEADER,source)
        with self.assertRaisesRegex(ValueError,'protected time'):
            audit(self.cb,self.led)

    def test_negative_spread_still_has_quote_halt(self):
        src=ticks();r=list(src[1]);r[2]=r[1];src[1]=tuple(r)
        put(self.cb,TICK_HEADER,src)
        rows=ledger();r=list(rows[1]);r[-1]=r[-2];rows[1]=tuple(r)
        put(self.led,LEDGER_HEADER,rows)
        result=audit(self.cb,self.led)
        self.assertEqual(result['invalid_or_crossed_price_events'],1)
        self.assertEqual(result['positive_uncrossed_price_with_old_change_flags'],3)

if __name__=='__main__':unittest.main()
