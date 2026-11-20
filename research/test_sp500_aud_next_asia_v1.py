import unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
import importlib.util
mfile=Path(__file__).with_name('sp500_aud_next_asia_v1.py')
spec=importlib.util.spec_from_file_location('sp500_aud',mfile)
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def bar(price=.7000,spread=.0001,high_delta=.0005,low_delta=.0005):
    bid=price;ask=bid+spread
    return (bid,bid+high_delta,bid-low_delta,bid,ask,ask+high_delta,ask-low_delta,ask)

class Sp500AUDRegression(unittest.TestCase):
    def setUp(self):
        self.at=datetime(2018,1,10,tzinfo=timezone.utc)
        self.bars={self.at+timedelta(hours=i):bar() for i in range(12)}
        self.signal=[(self.at,1)]
    def test_source_signs_and_calendar(self):
        s=m.decode_signals()
        self.assertEqual(len(s),796)
        self.assertEqual(len(set(t for t,_ in s)),796)
        self.assertTrue(all(t.hour==0 and t.minute==0 and t.tzinfo is not None for t,_ in s))
        self.assertTrue(all(t.weekday() in (1,2,3,4) for t,_ in s))
        self.assertTrue(all((t.month,t.day) not in ((12,25),(12,26),(1,1)) for t,_ in s))
    def test_quote_side_cost_no_stop(self):
        win,exit_at,reason=m.close_trade(self.bars,self.at,1,.7002,1,.10,True)
        # bid close .7000 minus 1 pip => .6999, entry .7002 -> -0.40 USD after fee
        self.assertAlmostEqual(win,-.40,8);self.assertEqual(reason,'scheduled')
        short,_,_=m.close_trade(self.bars,self.at,-1,.6999,1,.10,True)
        # ask close .7001 + .0001 -> .7002, from short entry .6999 -> -0.4 USD
        self.assertAlmostEqual(short,-.40,8)
    def test_stop_trigger_extreme_vs_threshold(self):
        self.bars[self.at]=bar(.70,high_delta=.001,low_delta=.005)
        entry=.7002
        loss_extreme,_,why=m.close_trade(self.bars,self.at,1,entry,1,.10,True)
        loss_threshold,_,_=m.close_trade(self.bars,self.at,1,entry,1,.10,False)
        self.assertEqual(why,'stop')
        self.assertLess(loss_extreme,loss_threshold)
        self.assertAlmostEqual(loss_extreme,-5.4,7)
        self.assertAlmostEqual(loss_threshold,-4.2,7)
    def test_gap_stop_conservative_threshold(self):
        self.bars[self.at]=bar(.69,high_delta=.0005,low_delta=.0005)
        adverse,_,_=m.close_trade(self.bars,self.at,1,.7002,1,.1,True)
        threshold,_,_=m.close_trade(self.bars,self.at,1,.7002,1,.1,False)
        self.assertLess(adverse,threshold)
        self.assertAlmostEqual(threshold,-10.4,7)
    def test_missing_future_fails_closed(self):
        del self.bars[self.at+timedelta(hours=8)]
        self.assertEqual(len(m.coverage(self.signal,self.bars)['future_hour_unresolved']),1)
        with self.assertRaises(ValueError):m.close_trade(self.bars,self.at,1,.7002,1,.10,True)
    def test_risk_and_broker_eligibility(self):
        r,trades=m.replay(self.signal,self.bars,years=(2018,2018))
        self.assertEqual(r['trades'],1);self.assertAlmostEqual(trades[0]['reserve_usd'],6.2)
        self.assertEqual(r['blocked'],{})
        bad={t:bar(1.50) for t in self.bars}
        r,trade=m.replay(self.signal,bad,years=(2018,2018))
        self.assertEqual(r['trades'],0);self.assertEqual(r['blocked']['notional_cap'],1)
    def test_reserve_overrun_halts_followup_signal(self):
        nxt=self.at+timedelta(days=1)
        for i in range(12):self.bars[nxt+timedelta(hours=i)]=bar()
        self.bars[self.at]=bar(.70,high_delta=.001,low_delta=.01)
        r,trades=m.replay([(self.at,1),(nxt,1)],self.bars,years=(2018,2018))
        self.assertEqual(r['trades'],1)
        self.assertEqual(r['blocked']['halted'],1)
        self.assertEqual(r['halt']['reason'],'reserve_overrun')
    def test_no_outcome_dependent_entry_rejection(self):
        nofuture={self.at:bar()}
        res=m.coverage(self.signal,nofuture)
        self.assertEqual(len(res['future_hour_unresolved']),1)
        with self.assertRaises(ValueError):m.replay(self.signal,nofuture,years=(2018,2018))

if __name__=='__main__':unittest.main()
