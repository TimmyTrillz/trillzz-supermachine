"""Synthetic tests only: never market-return validation."""
import unittest
from datetime import date,datetime,timedelta,timezone
from decimal import Decimal as D
from research.oil_cad_fxcm_macro_v1 import signal,tuesdays,pnl_dollars,replay,NOTIONAL_CAP,USD_UNITS
from research.fxcm_fixing_realdata_onepass import Bar

UTC=timezone.utc
T=datetime(2017,1,3,14,tzinfo=UTC)
def b(ts,bo="1.3500",hi="1.3510",lo="1.3490",spread=".0001"):
    p=D(bo);sp=D(spread)
    return Bar(ts,p,D(hi),D(lo),p,p+sp,D(hi)+sp,D(lo)+sp,p+sp)

class Macros(unittest.TestCase):
    def test_2017_tuesday_capacity_ceiling(self):
        days=tuesdays((2017,))
        self.assertEqual(len(days),52)
        self.assertTrue(all(x.weekday()==1 for x in days))
    def test_twelve_day_released_lookback(self):
        day=date(2017,1,10)
        source={date(2016,12,29):D(55),date(2016,12,22):D(50),date(2017,1,10):D(200)}
        self.assertEqual(signal(source,day),-1)
        self.assertEqual(signal({date(2017,1,10):D(200)},day),None)
    def test_no_return_signal_if_old_observation_missing(self):
        self.assertIsNone(signal({},date(2017,1,10)))
    def test_crude_up_means_buy_CAD_sell_USDCAD(self):
        d=date(2017,1,10)
        x={d-timedelta(days=12):D(56),d-timedelta(days=19):D(53)}
        self.assertEqual(signal(x,d),-1)
    def test_crude_down_means_buy_USDCAD(self):
        d=date(2017,1,10)
        x={d-timedelta(days=12):D(49),d-timedelta(days=19):D(53)}
        self.assertEqual(signal(x,d),1)
    def test_2017_negative_WTI_not_traded(self):
        d=date(2017,1,10)
        self.assertIsNone(signal({d-timedelta(days=12):D(-40),d-timedelta(days=19):D(50)},d))
    def test_USD_1000_notional(self):
        self.assertEqual(USD_UNITS,NOTIONAL_CAP)
    def test_bid_ask_positive_pnl_and_fees(self):
        prices={T:b(T),T+timedelta(hours=1):b(T+timedelta(hours=1)),
                T+timedelta(hours=2):b(T+timedelta(hours=2),bo="1.3550",lo="1.3540",hi="1.3560")}
        status,r=pnl_dollars(prices,T.date(),1,D(0))
        self.assertEqual(status,'settled')
        self.assertGreater(r['usd'],0)
    def test_one_pip_slip_reduces_net(self):
        prices={T:b(T),T+timedelta(hours=1):b(T+timedelta(hours=1)),
                T+timedelta(hours=2):b(T+timedelta(hours=2),bo="1.3550",lo="1.3540",hi="1.3560")}
        a=pnl_dollars(prices,T.date(),1,D(0))[1]
        c=pnl_dollars(prices,T.date(),1,D(1))[1]
        self.assertLess(c['usd'],a['usd'])
    def test_conservative_h1_extreme_stop(self):
        prices={T:b(T,lo="1.3300"),T+timedelta(hours=1):b(T+timedelta(hours=1)),
                T+timedelta(hours=2):b(T+timedelta(hours=2))}
        status,r=pnl_dollars(prices,T.date(),1,D(0))
        self.assertEqual(status,'settled')
        self.assertTrue(r['stopped'])
        self.assertTrue(r['reserve_overrun'])
    def test_missing_H1_cannot_fill(self):
        self.assertEqual(pnl_dollars({},T.date(),1,D(0))[0],'missing_exact_h1')
    def test_scenario_count_and_controls(self):
        x=replay({}, {},(2017,))
        self.assertEqual(len(x),6)
        self.assertTrue(all(z["ACCOUNT_COMPLIANCE_SIMULATED"] is False for z in x))
        self.assertTrue(all(z["hypothetical_settled_events"]==0 for z in x))
if __name__=="__main__":unittest.main()
