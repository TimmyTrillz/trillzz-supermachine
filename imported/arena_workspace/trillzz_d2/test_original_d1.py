import unittest
from pathlib import Path
import pandas as pd
from execution_d1 import simulate_signal, signal_inputs, PIP
class TestD1(unittest.TestCase):
 def make(self,bid=1):
  return pd.DataFrame([{'open_bid':bid,'high_bid':bid+.00001,'low_bid':bid-.00001} for _ in range(9)],index=pd.date_range('2024-01-03 11:00',periods=9,freq='15min'))
 def event(self,side=1):return {'entry_time':pd.Timestamp('2024-01-03 11:00'),'end_time':pd.Timestamp('2024-01-03 13:00'),'side':side,'atr':.01}
 def test_long_fee_and_spread(self):
  x=simulate_signal(self.event(1),self.make(.7),1.5*PIP,.1*PIP)
  self.assertEqual(x['exit_reason'],'time');self.assertAlmostEqual(x['net_usd'],-.24)
 def test_short_fee_and_spread(self):
  x=simulate_signal(self.event(-1),self.make(.7),1.5*PIP,.1*PIP)
  self.assertEqual(x['exit_reason'],'time');self.assertAlmostEqual(x['net_usd'],-.24)
 def test_ambiguous_is_stop(self):
  d=self.make(.7);d.loc[d.index[0],'high_bid']=.71;d.loc[d.index[0],'low_bid']=.69
  x=simulate_signal(self.event(),d,0,0);self.assertEqual(x['exit_reason'],'stop_ambiguous');self.assertAlmostEqual(x['net_usd'],-5.07)
 def test_censor_after_gap(self):
  d=self.make(.7).drop(pd.Timestamp('2024-01-03 11:30'));x=simulate_signal(self.event(),d,0,0)
  self.assertEqual(x['status'],'censored_missing_bar')
 def test_gap_stop_worse_price(self):
  d=self.make(.7);d.loc[d.index[1],['open_bid','high_bid','low_bid']]=[.68,.681,.679]
  x=simulate_signal(self.event(),d,0,0);self.assertEqual(x['exit_reason'],'stop_gap');self.assertAlmostEqual(x['net_usd'],-20.07)
 def test_signal_causal_to_future_mutation(self):
  idx=pd.DatetimeIndex([d+pd.Timedelta(minutes=15*i) for d in pd.bdate_range('2022-12-01','2023-02-10') for i in range(96)])
  aud=pd.DataFrame({'open_bid':.7,'high_bid':.705,'low_bid':.695,'close_bid':.7},index=idx)
  gbp=aud.copy(); target=pd.Timestamp('2023-02-02 10:45');gbp.loc[target,'close_bid']=.704
  signals,_=signal_inputs(aud,gbp);selected=[x for x in signals if x['branch']=='D1-B' and x['date']=='2023-02-02']
  self.assertEqual(len(selected),1)
  aud2=aud.copy();gbp2=gbp.copy();aud2.loc['2023-02-02 11:15':,'close_bid']*=1.1;gbp2.loc['2023-02-02 11:15':,'close_bid']*=1.1
  changed,_=signal_inputs(aud2,gbp2);selected2=[x for x in changed if x['branch']=='D1-B' and x['date']=='2023-02-02']
  self.assertEqual(selected,selected2)
 def test_notional_skip(self):
  x=simulate_signal(self.event(),self.make(1.1),0,0);self.assertEqual(x['status'],'risk_skipped')
 def test_stop_risk_skip(self):
  e=self.event();e['atr']=.04;x=simulate_signal(e,self.make(.7),0,0);self.assertEqual(x['status'],'risk_skipped')
if __name__=='__main__':unittest.main()
