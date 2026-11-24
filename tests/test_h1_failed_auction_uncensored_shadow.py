"""Deterministic examples only; no actual 2017-20 source is present in CI."""
from datetime import datetime,timezone
from decimal import Decimal as D
import unittest
from research.h1_failed_auction_v1 import Bar,Candidate,HOUR
from research.h1_failed_auction_uncensored_shadow import diagnostic_trade,summarize_one,run

T=int(datetime(2018,1,8,12,tzinfo=timezone.utc).timestamp())
FRI=int(datetime(2017,1,20,20,tzinfo=timezone.utc).timestamp())


def bar(t,p=".7000",lo=None,hi=None):
    a=D(p)
    low=D(lo) if lo is not None else a
    high=D(hi) if hi is not None else a
    return Bar(t,a,high,low,a,a+D(".00004"),high+D(".00004"),
               low+D(".00004"),a+D(".00004"))


def setup():
    return {"AUDUSD":{
        T:bar(T),
        T+HOUR:bar(T+HOUR,lo=".6995",hi=".7000"),
        T+2*HOUR:bar(T+2*HOUR,lo=".6995",hi=".7000"),
        T+3*HOUR:bar(T+3*HOUR,p=".6990"),
        T+4*HOUR:bar(T+4*HOUR,p=".6990"),
        T+5*HOUR:bar(T+5*HOUR,p=".6990"),
        T+6*HOUR:bar(T+6*HOUR,p=".6990"),
    }}


def event(t=T,side=-1):
    return Candidate(t,"AUDUSD",side,t-HOUR)


class UncensoredSignalTests(unittest.TestCase):
    def test_one_event_with_real_bidask_and_fees(self):
        r,out=diagnostic_trade(setup(),event(),D(0))
        self.assertEqual(r,"settled")
        self.assertEqual(D(out["pnl_usd"]),D(".82"))
        self.assertEqual(out["execution"],"next_h1_open_after_3h")

    def test_original_and_opposite_direction_control(self):
        a=diagnostic_trade(setup(),event(),D(0))[1]
        b=diagnostic_trade(setup(),event(),D(0),opposite=True)[1]
        self.assertGreater(D(a["pnl_usd"]),0)
        self.assertLess(D(b["pnl_usd"]),0)

    def test_extra_one_pip_each_side_costs_20c(self):
        a=diagnostic_trade(setup(),event(),D(0))[1]
        b=diagnostic_trade(setup(),event(),D(1))[1]
        self.assertEqual(D(a["pnl_usd"])-D(b["pnl_usd"]),D(".20"))

    def test_weekend_admission_skips_before_entry(self):
        reason,trade=diagnostic_trade({"AUDUSD":{FRI:bar(FRI)}},event(FRI),D(0))
        self.assertEqual(reason,"pre_entry_weekend_blackout")
        self.assertIsNone(trade)

    def test_missing_in_session_h1_cannot_create_pnl(self):
        data=setup()
        del data["AUDUSD"][T+2*HOUR]
        reason,trade=diagnostic_trade(data,event(),D(0))
        self.assertEqual(reason,"unresolved_held_h1_quote")
        self.assertIsNone(trade)

    def test_missing_scheduled_exit_cannot_create_pnl(self):
        data=setup()
        del data["AUDUSD"][T+3*HOUR]
        reason,trade=diagnostic_trade(data,event(),D(0))
        self.assertEqual(reason,"unresolved_scheduled_exit_quote")
        self.assertIsNone(trade)

    def test_overlap_is_diagnostic_only_not_tradeable_portfolio(self):
        result=summarize_one(setup(),[event(),event(T+HOUR)],D(0))
        self.assertEqual(result["settled_hypothetical_signals"],2)
        self.assertFalse(result["portfolio_equity_or_drawdown_computed"])
        self.assertTrue(result["trades_after_original_permanent_halt_are_NOT_authorized"])

    def test_reserve_overrun_count_does_not_halt_shadow_scan(self):
        data=setup()
        data["AUDUSD"][T+HOUR]=bar(T+HOUR,p=".7000",lo=".6995",hi=".7099")
        result=summarize_one(data,[event(),event(T+3*HOUR)],D(0))
        self.assertEqual(result["settled_hypothetical_signals"],2)
        self.assertGreater(result["events_with_reserve_overrun"],0)
        self.assertEqual(result["all_source_signals"],2)
        self.assertFalse(result["portfolio_equity_or_drawdown_computed"])

    def test_unresolved_event_does_not_silently_remove_later_shadow_event(self):
        data=setup()
        del data["AUDUSD"][T+2*HOUR]
        s=[event(),event(T+3*HOUR)]
        result=summarize_one(data,s,D(0))
        self.assertEqual(result["all_source_signals"],2)
        self.assertEqual(sum(result["all_reason_counts"].values()),2)
        self.assertEqual(result["all_reason_counts"]["unresolved_held_h1_quote"],1)
        self.assertEqual(result["settled_hypothetical_signals"],1)

    def test_report_explicitly_denies_alpha_inference(self):
        result=run(setup())
        self.assertEqual(len(result["scenarios"]),6)
        self.assertEqual(result["independent_oos_days"] if "independent_oos_days" in result else 0,0)
        self.assertFalse(result["portfolio_risk_simulated"])
        self.assertFalse(result["new_alpha_evidence"])
        self.assertEqual(result["funded_deployment"],"NO_GO")

    def test_rejection_of_wide_spread(self):
        data=setup()
        entry=data["AUDUSD"][T]
        data["AUDUSD"][T]=Bar(T,D(".7000"),D(".7000"),D(".7000"),D(".7000"),
                              D(".7004"),D(".7004"),D(".7004"),D(".7004"))
        reason,_=diagnostic_trade(data,event(),D(0))
        self.assertEqual(reason,"invalid_or_wide_entry_spread")

    def test_symbol_notional_above_1000_denied(self):
        data={"AUDUSD":{t:bar(t,p="1.1000") for t in (T,T+HOUR,T+2*HOUR,T+3*HOUR)}}
        reason,_=diagnostic_trade(data,event(),D(0))
        self.assertEqual(reason,"over_notional")

if __name__=="__main__":
    unittest.main()
