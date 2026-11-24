import csv
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from research.aud_triangle_capacity import (Quote, screen, load, forward_cost,
    digest, START_MS, COLS, PIP)

T=START_MS+8*3600000

def q(offset,bid,ask,bu=1,au=1):
    return Quote(T+offset,D(bid),D(ask),bu,au)

def streams():
    # AUDJPY bid / USDJPY ask > direct AUDUSD ask, signalling direct LONG.
    return {
        'AUDUSD':[q(100,'.67500','.67510'),q(1130,'.67520','.67530'),
                  q(61130,'.67590','.67600')],
        'USDJPY':[q(120,'155.00','155.01')],
        'AUDJPY':[q(130,'105.10','105.12')]
    }

class TriangleTests(unittest.TestCase):
    def test_cross_math_and_direction(self):
        x=screen(streams())
        self.assertEqual(x['total_candidates']['eligible_delayed_response'],1)
        c=x['candidate_events'][0]
        self.assertEqual(c['direction'],1)
        self.assertEqual(c['delayed_entry_ms'],T+1130)
        self.assertEqual(c['exit_ms'],T+61130)
        self.assertGreater(D(c['cross_edge_pips']),D(20))
        self.assertFalse(x['actual_live_quote_arrival_latency_verified'])

    def test_fixed_slippage_and_fee(self):
        a=q(0,'.7000','.7001')
        b=q(60000,'.7005','.7006')
        self.assertEqual(forward_cost(a,b,1,D(1)),D('.06'))
        self.assertEqual(forward_cost(a,b,-1,D(1)),D('-.94'))

    def test_weak_cross_spread_not_a_signal(self):
        s=streams()
        s['AUDJPY']=[q(130,'104.65','104.67')]
        self.assertEqual(screen(s)['total_candidates']['eligible_delayed_response'],0)

    def test_old_direct_quote_rejected(self):
        s=streams()
        s['AUDUSD'][0]=q(0,'.67500','.67510')
        s['AUDJPY'][0]=q(600,'105.10','105.12')
        self.assertGreater(screen(s)['total_candidates']['old_snapshot'],0)

    def test_quote_after_trigger_not_allowed_as_input(self):
        s=streams()
        s['AUDUSD'][0]=q(140,'.67500','.67510')
        self.assertEqual(screen(s)['total_candidates']['missing_snapshot'],2)

    def test_missing_delayed_fill(self):
        s=streams()
        s['AUDUSD']=s['AUDUSD'][:1]+[q(3000,'.6752','.6753'),q(63000,'.6760','.6761')]
        self.assertEqual(screen(s)['total_candidates']['missing_fill'],1)

    def test_missing_exit(self):
        s=streams()
        s['AUDUSD']=s['AUDUSD'][:2]
        self.assertEqual(screen(s)['total_candidates']['missing_exit'],1)

    def test_same_millisecond_symbol_order_unknown(self):
        s=streams()
        s['AUDUSD'].insert(1,q(130,'.6750','.6751'))
        self.assertEqual(screen(s)['total_candidates']['eligible_delayed_response'],0)
        self.assertGreater(screen(s)['total_candidates']['ambiguous_timestamp_groups'],0)

    def test_short_direction(self):
        s=streams()
        s['AUDUSD'][0]=q(100,'.68500','.68510')
        self.assertEqual(screen(s)['candidate_events'][0]['direction'],-1)

    def test_positive_uncrossed_bid_ask_required(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'q.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';');w.writerow(COLS)
                w.writerow((T,1,1,1,1,1))
            with self.assertRaisesRegex(ValueError,'crossed'):load(f)

    def test_pre_registered_start_fence(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'q.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';');w.writerow(COLS)
                w.writerow((START_MS-1,'.6750','.6751',1,1,1))
            with self.assertRaisesRegex(ValueError,'outside preregistered'):load(f)

    def test_reverse_clock_refusal(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'q.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';');w.writerow(COLS)
                w.writerow((T+10,'.6750','.6751',1,1,1))
                w.writerow((T+1,'.6750','.6751',1,1,1))
            with self.assertRaisesRegex(ValueError,'backward'):load(f)

    def test_csv_roundtrip_and_source_hash(self):
        with TemporaryDirectory() as d:
            f=Path(d)/'q.csv'
            with f.open('w',newline='') as h:
                w=csv.writer(h,delimiter=';');w.writerow(COLS)
                w.writerow((T,'.6750','.6751',1,1,1))
            self.assertEqual(len(load(f)),1)
            self.assertEqual(len(digest(f)),64)

    def test_missing_pair_refused(self):
        s=streams();del s['AUDJPY']
        with self.assertRaisesRegex(ValueError,'all three'):screen(s)

    def test_unchanged_cross_price_is_not_trigger(self):
        s=streams();s['AUDJPY']=[q(130,'105.10','105.12',0,0)]
        self.assertEqual(screen(s)['total_candidates']['cross_events'],1)
        self.assertEqual(screen(s)['total_candidates']['eligible_delayed_response'],0)

    def test_explicit_notional_over_cap(self):
        s=streams()
        s['AUDUSD']=[q(100,'1.1500','1.1501'),q(1130,'1.1502','1.1503'),
                      q(61130,'1.1508','1.1509')]
        # Mathematically no cross gap now; raise cross prices to keep dislocation.
        s['AUDJPY']=[q(130,'179.00','179.02')]
        self.assertEqual(screen(s)['total_candidates']['over_notional'],1)

if __name__=='__main__':unittest.main()
