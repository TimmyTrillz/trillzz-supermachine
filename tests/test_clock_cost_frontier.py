import csv
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from research.clock_cost_frontier import (FIELDS, HOUR_MS, LAG_LIMIT_MS,
    load_quotes, fixed_exit_direction_oracle, run, PROSPECTIVE_START_MS, file_sha256)

BASE=1795392000000

def quote(t,bid='.7000',ask='.7001'):
    return (t,D(bid),D(ask))

class CostFrontierTests(unittest.TestCase):
    def test_correct_bid_ask_long_short_and_commission(self):
        e=quote(BASE, '.7000','.7001')
        x=quote(BASE+5*60000,'.7005','.7006')
        p=fixed_exit_direction_oracle(e,x,D(1))
        self.assertEqual(p['long'],D('0.06')) # (0.7004 - 0.7002)*1000 - .14
        self.assertEqual(p['short'],D('-0.94')) # (.6999-.7007)*1000-.14
        self.assertEqual(p['oracle'],D('0.06'))

    def test_zero_drift_is_negative_after_cost(self):
        p=fixed_exit_direction_oracle(quote(BASE),quote(BASE+5*60000),D(0))
        self.assertEqual(p['long'],D('-0.24'))
        self.assertEqual(p['short'],D('-0.24'))
        self.assertEqual(p['oracle'],D(0))

    def test_oracle_can_abstain_ex_post_never_predictive(self):
        p=fixed_exit_direction_oracle(quote(BASE),quote(BASE+5*60000),D(1))
        self.assertFalse(p['oracle'])

    def test_strict_entry_and_exit_clock_nonanticipative(self):
        q=[quote(BASE+1000),quote(BASE+5*60000+1000),
           quote(BASE+15*60000+1000),quote(BASE+60*60000+1000)]
        r=run(q,BASE)
        first=r['results'][0]
        self.assertEqual(first['eligible_clock_entries'],1)
        self.assertEqual(first['events'][0]['entry_ms'],BASE+1000)
        self.assertEqual(first['events'][0]['exit_ms'],BASE+5*60000+1000)
        self.assertFalse(r['hindsight_oracle_is_tradeable'])

    def test_last_hour_cannot_create_next_day_exit(self):
        q=[quote(BASE+23*HOUR_MS),quote(BASE+23*HOUR_MS+5*60000)]
        r=run(q,BASE)
        self.assertEqual(r['results'][0]['eligible_clock_entries'],1)
        self.assertEqual(r['results'][6]['eligible_clock_entries'],0) # 60min horizon

    def test_cap_rejects_one_thousand_eur_when_price_above_one(self):
        q=[quote(BASE,'1.1000','1.1001'),quote(BASE+5*60000,'1.1010','1.1011')]
        r=run(q,BASE)
        self.assertEqual(r['results'][0]['eligible_clock_entries'],0)
        self.assertEqual(r['results'][0]['omitted']['notional_over_1000'],1)

    def test_disjoint_windows_do_not_multiply_hypotheses(self):
        q=[quote(BASE),quote(BASE+5*60000),quote(BASE+15*60000),
           quote(BASE+60*60000),quote(BASE+65*60000)]
        r=run(q,BASE)
        self.assertEqual(len(r['results']),9)
        self.assertEqual([x['hold_minutes'] for x in r['results']],[5]*3+[15]*3+[60]*3)

    def test_wrong_schema_fails(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'a.csv';f.write_text('a;b\n1;2\n')
            with self.assertRaisesRegex(ValueError,'schema'):load_quotes(f,BASE)

    def test_reverse_tick_clock_fails(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'a.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';');w.writerow(FIELDS)
                w.writerow((BASE+5,'.7','.8',1,1,1))
                w.writerow((BASE+1,'.7','.8',1,1,1))
            with self.assertRaisesRegex(ValueError,'reversed'):load_quotes(f,BASE)

    def test_invalid_spread_fails(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'a.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';');w.writerow(FIELDS)
                w.writerow((BASE,'.8','.7',1,1,1))
            with self.assertRaisesRegex(ValueError,'crossed'):load_quotes(f,BASE)

    def test_reserved_older_time_forbidden(self):
        with self.assertRaisesRegex(ValueError,'authorised'):
            load_quotes(Path('not_exist.csv'),PROSPECTIVE_START_MS-1)

    def test_oversized_lag_forbidden(self):
        with self.assertRaisesRegex(ValueError,'max lag'):
            run([quote(BASE)],BASE,max_lag_ms=LAG_LIMIT_MS+1)

    def test_exact_sha_digest(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'hash.txt';f.write_bytes(b'abc')
            self.assertEqual(file_sha256(f),'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad')

if __name__=='__main__':unittest.main()
