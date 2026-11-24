"""Unit gates only, all fixtures synthetic: NOT a real historical backtest."""
from datetime import datetime,timezone
from decimal import Decimal as D
from research.h1_failed_auction_v1 import Bar,HOUR
from research.multi_mechanism_screen_v1 import (
    Candidate,compression_breakout,range_impulse_continuation,
    cross_dispersion,hypothetic_event,evaluate,screen,discover
)
import unittest
T=int(datetime(2018,1,8,12,tzinfo=timezone.utc).timestamp())

def bar(t,op=".7000",hi=None,lo=None,cl=None,spread=".00004"):
    p=D(op);h=D(hi) if hi else p;l=D(lo) if lo else p;c=D(cl) if cl else p;s=D(spread)
    return Bar(t,p,h,l,c,p+s,h+s,l+s,c+s)

def basebook():
    return {"AUDUSD":{
        T:bar(T),T+HOUR:bar(T+HOUR,lo=".6998",hi=".7000"),
        T+2*HOUR:bar(T+2*HOUR,lo=".6998",hi=".7000"),
        T+3*HOUR:bar(T+3*HOUR,op=".7010"),
    },"USDJPY":{},"USDCHF":{}}

class StrategyBatchUnitTests(unittest.TestCase):
    def test_compression_breakout_higher_close(self):
        books={}
        for k in range(1,49):
            p=".7000"
            if k<=12:
                books[T-k*HOUR]=bar(T-k*HOUR,p,hi=".7001",lo=".6999")
            else:
                books[T-k*HOUR]=bar(T-k*HOUR,p,hi=".7005",lo=".6995")
        books[T]=bar(T,hi=".7004",lo=".6999",cl=".7003")
        a=compression_breakout(books,"AUDUSD",T)
        self.assertEqual((a.t,a.direction),(T+HOUR,1))

    def test_no_compression_in_old_wide_sample(self):
        books={T-k*HOUR:bar(T-k*HOUR,hi=".7004",lo=".6996") for k in range(1,49)}
        books[T]=bar(T,hi=".7007",cl=".7007")
        self.assertIsNone(compression_breakout(books,"AUDUSD",T))

    def test_lookback_gap_is_missing_signal_not_filled(self):
        books={T-k*HOUR:bar(T-k*HOUR,hi=".7005",lo=".6995") for k in range(1,49) if k!=20}
        books[T]=bar(T,hi=".7007",cl=".7007")
        self.assertIsNone(compression_breakout(books,"AUDUSD",T))

    def test_large_range_near_high_continuation(self):
        books={T-k*HOUR:bar(T-k*HOUR,hi=".7001",lo=".6999") for k in range(1,25)}
        books[T]=bar(T,op=".7000",hi=".7010",lo=".6997",cl=".7009")
        out=range_impulse_continuation(books,"AUDUSD",T)
        self.assertEqual((out.direction,out.t),(1,T+HOUR))

    def test_large_range_middle_closing_abstains(self):
        books={T-k*HOUR:bar(T-k*HOUR,hi=".7001",lo=".6999") for k in range(1,25)}
        books[T]=bar(T,op=".7000",hi=".7010",lo=".6990",cl=".7000")
        self.assertIsNone(range_impulse_continuation(books,"AUDUSD",T))

    def test_cross_pair_dispersion_selects_largest_signed_deviation(self):
        j={};c={}
        for k in range(1,25):
            j[T-k*HOUR]=bar(T-k*HOUR,op="150.00",hi="150.02",lo="149.98",spread=".004")
            c[T-k*HOUR]=bar(T-k*HOUR,op=".9000",hi=".9002",lo=".8998")
        j[T]=bar(T,op="150.40",hi="150.41",lo="150.39",cl="150.40",spread=".004")
        c[T]=bar(T,op=".8990",hi=".8991",lo=".8989",cl=".8990")
        out=cross_dispersion({"USDJPY":j,"USDCHF":c},T)
        self.assertEqual(out.symbol,"USDJPY")
        self.assertEqual(out.direction,-1)

    def test_same_side_cross_pair_move_is_not_divergence(self):
        j={};c={}
        for k in range(1,25):
            j[T-k*HOUR]=bar(T-k*HOUR,op="150.00",hi="150.02",lo="149.98",spread=".004")
            c[T-k*HOUR]=bar(T-k*HOUR,op=".9000",hi=".9002",lo=".8998")
        j[T]=bar(T,op="150.40",hi="150.41",lo="150.39",cl="150.40",spread=".004")
        c[T]=bar(T,op=".9010",hi=".9011",lo=".9009",cl=".9010")
        self.assertIsNone(cross_dispersion({"USDJPY":j,"USDCHF":c},T))

    def test_delayed_next_h1_side_and_fees(self):
        book=basebook()
        sig=Candidate("compression_breakout",T,"AUDUSD",1)
        state,r=hypothetic_event(book,sig,D(0),False)
        self.assertEqual(state,"settled")
        self.assertEqual(D(r["pnl_usd"]),D(".82"))

    def test_one_pip_each_side_costs_20c(self):
        book=basebook();sig=Candidate("compression_breakout",T,"AUDUSD",1)
        a=D(hypothetic_event(book,sig,D(0),False)[1]["pnl_usd"])
        b=D(hypothetic_event(book,sig,D(1),False)[1]["pnl_usd"])
        self.assertEqual(a-b,D(".20"))

    def test_reverse_control_opposite_side(self):
        book=basebook();sig=Candidate("compression_breakout",T,"AUDUSD",1)
        a=hypothetic_event(book,sig,D(0),False)[1]
        b=hypothetic_event(book,sig,D(0),True)[1]
        self.assertEqual((a["side"],b["side"]),(1,-1))
        self.assertGreater(D(a["pnl_usd"]),0)
        self.assertLess(D(b["pnl_usd"]),0)

    def test_missing_exit_quote_fails(self):
        book=basebook();del book["AUDUSD"][T+3*HOUR]
        sig=Candidate("compression_breakout",T,"AUDUSD",1)
        reason,t=hypothetic_event(book,sig,D(0),False)
        self.assertEqual(reason,"missing_exit_hour")
        self.assertIsNone(t)

    def test_gap_extreme_loss_is_recorded(self):
        book=basebook();book["AUDUSD"][T+HOUR]=bar(T+HOUR,op=".7000",lo=".6900",hi=".7000")
        sig=Candidate("compression_breakout",T,"AUDUSD",1)
        reason,t=hypothetic_event(book,sig,D(0),False)
        self.assertEqual(reason,"settled")
        self.assertEqual(t["exit"],"adverse_h1_stop")
        self.assertTrue(t["reserve_overrun"])

    def test_historical_weekend_reject_pre_entry(self):
        friday=int(datetime(2017,1,20,22,tzinfo=timezone.utc).timestamp())
        book={"AUDUSD":{friday:bar(friday)}}
        sig=Candidate("compression_breakout",friday,"AUDUSD",1)
        self.assertEqual(hypothetic_event(book,sig,D(0),False)[0],"weekend")

    def test_all_three_mechanisms_have_18_control_scenarios(self):
        data=screen(basebook())
        self.assertEqual(len(data["runs"]),18)
        self.assertEqual(set(data["signals_per_mechanism"]),{
            "compression_breakout","range_impulse_continuation","usd_cross_dispersion_reversal"})
        self.assertTrue(data["hypothetic_events_cannot_be_aggregated_into_fundable_PNL"])
        self.assertEqual(data["funded_deployment"],"NO_GO")

    def test_yearly_units_are_not_claimed_independent(self):
        data=basebook()
        sig=Candidate("compression_breakout",T,"AUDUSD",1)
        a=evaluate(data,[sig],"compression_breakout",D(0),False)
        self.assertEqual(a["unique_risk_days"],1)
        self.assertFalse(a["actual_funded_account_simulated"])

if __name__=="__main__":
    unittest.main()
