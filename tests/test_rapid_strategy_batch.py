import csv
from decimal import Decimal as D
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from research.rapid_strategy_batch import (
    DAY_START_MS as T,DAY_END_MS,Bar,Tick,Signal,minute_bars,discover,
    evaluate,batch,load_ticks,source_sha,FEE_USD,HEADER,
)

def q(ms,bid=".7000",ask=".70004"):
    return Tick(T+ms,D(bid),D(ask))

def mkbar(k,c,hi=None,lo=None,n=10,spread=".3"):
    c=D(c)
    return Bar(k,c,D(hi) if hi else c,D(lo) if lo else c,c,n,D(spread))


class BatchTests(unittest.TestCase):
    def test_entry_delay_and_correct_bidask_long_net(self):
        s=Signal("barrier_failed_acceptance",T+60000,1,5)
        ts=[q(60500),q(61200),q(360000+62000,".7010",".7011")]
        # first pre-lag quote excluded; first eligible entry at T+61.2s
        out=evaluate(ts,[s],s.mechanism,D(0))
        self.assertEqual(out["eligible_settled_trades"],1)
        self.assertEqual(out["first_five_development_trades"][0]["entry_ms"],T+61200)
        self.assertEqual(out["net_usd"],str(D(".82")))

    def test_spread_and_slippage_exact(self):
        s=Signal("barrier_failed_acceptance",T+60000,1,5)
        ts=[q(61200),q(360000+62000,".7010",".7011")]
        out=evaluate(ts,[s],s.mechanism,D(1))
        self.assertEqual(out["net_usd"],str(D(".62")))
        self.assertEqual(out["stressed_pretrade_reserve_usd"],str(D("6.34")))

    def test_reverse_control_uses_same_signal(self):
        s=Signal("anti_persistence_regime",T+60000,1,5)
        ts=[q(61200),q(360000+62000,".7010",".7011")]
        a=evaluate(ts,[s],s.mechanism,D(0))
        b=evaluate(ts,[s],s.mechanism,D(0),reverse=True)
        self.assertEqual(a["net_usd"],str(D(".82")))
        self.assertEqual(b["net_usd"],str(D("-1.24")))

    def test_stop_gap_is_filled_at_adverse_actual_quote(self):
        s=Signal("barrier_failed_acceptance",T+60000,1,15)
        ts=[q(61200),q(65000,".6950",".6951")]
        a=evaluate(ts,[s],s.mechanism,D(0))
        self.assertEqual(a["close_reasons"],{"stop":1})
        self.assertEqual(a["net_usd"],str(D("-5.18")))

    def test_no_delayed_entry_does_not_invent_fill(self):
        s=Signal("barrier_failed_acceptance",T+60000,1,5)
        ts=[q(60900),q(75000),q(360000+62000)]
        a=evaluate(ts,[s],s.mechanism,D(0))
        self.assertEqual(a["eligible_settled_trades"],0)
        self.assertEqual(a["rejected"]["no_delayed_entry"],1)

    def test_entry_spread_gate(self):
        s=Signal("barrier_failed_acceptance",T+60000,1,5)
        a=evaluate([q(61200,".7000",".7002")],[s],s.mechanism,D(0))
        self.assertEqual(a["rejected"]["spread_gate"],1)

    def test_notional_cap(self):
        s=Signal("barrier_failed_acceptance",T+60000,1,5)
        a=evaluate([q(61200,"1.1000","1.10004")],[s],s.mechanism,D(0))
        self.assertEqual(a["rejected"]["notional"],1)

    def test_no_double_position_overlaps(self):
        s=[Signal("barrier_failed_acceptance",T+60000,1,15),
           Signal("barrier_failed_acceptance",T+120000,-1,15)]
        ticks=[q(61200),q(121200),q(962000)]
        out=evaluate(ticks,s,s[0].mechanism,D(0))
        self.assertEqual(out["eligible_settled_trades"],1)
        self.assertEqual(out["rejected"]["overlap"],1)

    def test_40pip_risk_stop_and_halt_on_large_gap(self):
        s=[Signal("barrier_failed_acceptance",T+60000,1,15),
           Signal("barrier_failed_acceptance",T+120000,1,15)]
        ticks=[q(61200),q(65000,".6000",".6001"),q(121200)]
        out=evaluate(ticks,s,s[0].mechanism,D(0))
        self.assertTrue(out["risk_halted"])
        self.assertEqual(out["eligible_settled_trades"],1)
        self.assertEqual(out["rejected"]["risk_halt"],1)

    def test_one_minute_bucket_only_completed(self):
        ticks=[q(100,".7000",".7001"),q(200,".7001",".7002"),
               q(60100,".7002",".7003")]
        b=minute_bars(ticks)
        self.assertEqual(len(b),2)
        self.assertEqual(b[0].count,2)
        self.assertEqual(b[0].close,D(".70015"))

    def test_failed_round_barrier_trigger_not_breakout(self):
        bars={0:mkbar(0,".6998"),
              1:mkbar(1,".6998",hi=".7003",lo=".6996")}
        signals,_=discover(bars)
        a=[s for s in signals if s.mechanism=="barrier_failed_acceptance"]
        self.assertEqual(len(a),1)
        self.assertEqual(a[0].direction,-1)
        self.assertEqual(a[0].at_ms,T+120000)

    def test_negative_autocorrelation_family(self):
        bars={}
        for k in range(14):
            p=".7002" if k%2 else ".7000"
            bars[k]=mkbar(k,p)
        signals,_=discover(bars)
        self.assertGreater(sum(s.mechanism=="anti_persistence_regime" for s in signals),0)

    def test_quote_arrival_intensity_family(self):
        bars={i:mkbar(i,".7000",n=10) for i in range(11)}
        bars[11]=mkbar(11,".7004",n=40)
        signals,_=discover(bars)
        self.assertEqual(len([s for s in signals if s.mechanism=="quote_arrival_acceleration"]),1)
        self.assertEqual(next(s.direction for s in signals if s.mechanism=="quote_arrival_acceleration"),1)

    def test_sha_and_ordered_source_are_fail_closed(self):
        with TemporaryDirectory() as temp:
            f=Path(temp)/"a.csv"
            with f.open("w",newline="") as h:
                w=csv.writer(h,delimiter=";");w.writerow(HEADER)
                w.writerow((T+2,".7",".7001",1,1,1))
                w.writerow((T+1,".7",".7001",1,1,1))
            digest=source_sha(f)
            with self.assertRaisesRegex(ValueError,"backwards"):
                load_ticks(f,expected_sha=digest,expected_count=2)
            with self.assertRaisesRegex(ValueError,"SHA256 mismatch"):
                load_ticks(f,expected_sha="0"*64,expected_count=2)

    def test_unauthorized_history_blocked(self):
        with TemporaryDirectory() as temp:
            f=Path(temp)/"a.csv"
            with f.open("w",newline="") as h:
                w=csv.writer(h,delimiter=";");w.writerow(HEADER)
                w.writerow((1609459200000,".7",".7001",1,1,1))
            with self.assertRaisesRegex(ValueError,"registered development date"):
                load_ticks(f,expected_sha=source_sha(f),expected_count=1)

    def test_batch_contains_18_separate_scenarios_no_claim_of_oos(self):
        report=batch([q(0),q(61000),q(121000)])
        self.assertEqual(len(report["runs"]),18)
        self.assertFalse(report["positive_oos_expectancy_validated"])
        self.assertTrue(report["nonindependent_results_are_not_a_portfolio"])
        self.assertEqual(report["funded_deployment"],"NO_GO")


if __name__=="__main__":
    unittest.main()
