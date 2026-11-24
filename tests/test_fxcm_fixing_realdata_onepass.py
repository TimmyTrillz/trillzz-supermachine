"""Synthetic, deterministic test checks only. Historical data verified by CI download job."""
import unittest
from datetime import datetime,timezone,timedelta
from decimal import Decimal as D
from research.fxcm_fixing_realdata_onepass import Bar,decode_timestamp,parse_week,event,evaluate,prospective_event_times
import csv,io,gzip
UTC=timezone.utc
T=datetime(2017,1,2,0,tzinfo=UTC)
def bar(t,bo="115.00",hi="115.02",lo="114.98",bc="115.00",spread=".01"):
    p=D(bo);sp=D(spread)
    return Bar(t,p,D(hi),D(lo),D(bc),p+sp,D(hi)+sp,D(lo)+sp,D(bc)+sp)

class FixingTests(unittest.TestCase):
    def test_parsing_utc_and_no_future(self):
        self.assertEqual(decode_timestamp("2017-01-02 00:00:00"),T)
        with self.assertRaises(ValueError):decode_timestamp("2017-01-02 00:15:00")
    def test_london_dst_16local_time(self):
        events=prospective_event_times((2017,))
        winter=[x for x in events if x[0]=="LONDON_POSTFIX" and x[1].date().isoformat()=="2017-01-02"][0]
        summer=[x for x in events if x[0]=="LONDON_POSTFIX" and x[1].date().isoformat()=="2017-07-03"][0]
        self.assertEqual(winter[1].hour,16)
        self.assertEqual(summer[1].hour,15)
    def test_tokyo_utc_consistency(self):
        events=prospective_event_times((2017,))
        t=[x for x in events if x[0]=="TOKYO_PREFIX" and x[1].date().isoformat()=="2017-01-02"][0]
        self.assertEqual(t[1],T)
        self.assertEqual(t[2],1)
    def test_bid_ask_open_execution_fee(self):
        a,b=bar(T),bar(T+timedelta(hours=1),bo="115.15",hi="115.16",lo="115.14")
        state,x=event({T:a,b.ts:b},T,1,D(0))
        self.assertEqual(state,"settled")
        self.assertGreater(x["usd"],0)
        self.assertFalse(x["stopped"])
    def test_slippage_reduces_pnl(self):
        src={T:bar(T),T+timedelta(hours=1):bar(T+timedelta(hours=1),bo="115.15",hi="115.16",lo="115.14")}
        a=event(src,T,1,D(0))[1]["usd"]
        b=event(src,T,1,D(1))[1]["usd"]
        self.assertGreater(a,b)
    def test_bad_hour_after_stop_cannot_materialize_future_exit(self):
        src={T:bar(T,lo="114.00")}
        state,x=event(src,T,1,D(0))
        self.assertEqual(state,"missing_start_or_exit")
        self.assertIsNone(x)
    def test_stop_extreme_worse_than_stop_price(self):
        src={T:bar(T,lo="114.00"),T+timedelta(hours=1):bar(T+timedelta(hours=1))}
        state,x=event(src,T,1,D(0))
        self.assertEqual(state,"settled")
        self.assertTrue(x["stopped"])
        self.assertTrue(x["overrun"])
    def test_week_parser_detects_utc_bid_ask(self):
        stream=io.StringIO()
        wr=csv.writer(stream)
        wr.writerow(["DateTime","BidOpen","BidHigh","BidLow","BidClose","AskOpen","AskHigh","AskLow","AskClose"])
        wr.writerow(["2017-01-02 00:00:00","115.00","115.02","114.98","115.00","115.01","115.03","114.99","115.01"])
        bars,invalid_opens,crossed_closes=parse_week(gzip.compress(stream.getvalue().encode()),2017,1)
        self.assertEqual(len(bars),1)
        self.assertEqual(invalid_opens,0)
        self.assertEqual(crossed_closes,0)
        self.assertEqual(bars[0].ts,T)
    def test_crossed_open_is_quarantined_never_filled(self):
        stream=io.StringIO()
        wr=csv.writer(stream)
        wr.writerow(["DateTime","BidOpen","BidHigh","BidLow","BidClose","AskOpen","AskHigh","AskLow","AskClose"])
        wr.writerow(["2017-01-02 00:00:00","115.00","115.02","114.98","115.00","114.99","115.03","114.99","115.01"])
        wr.writerow(["2017-01-02 01:00:00","115.00","115.02","114.98","115.00","115.01","115.03","114.99","115.01"])
        bars,n,c=parse_week(gzip.compress(stream.getvalue().encode()),2017,1)
        self.assertEqual(len(bars),1)
        self.assertEqual(n,1)
        self.assertEqual(c,0)
        self.assertEqual(bars[0].ts,T+timedelta(hours=1))

    def test_full_year_evaluator_has_fixed_12_comparisons(self):
        report=evaluate({},(2017,))
        self.assertEqual(len(report),12)
        self.assertTrue(all(x["hypothetical_events"]==0 for x in report))
if __name__=="__main__":unittest.main()
