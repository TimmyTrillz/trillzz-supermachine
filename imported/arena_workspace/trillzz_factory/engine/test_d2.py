import unittest
import pandas as pd
from run_d2 import lagged,macro_load
from execution_d1 import simulate_signal,PIP
class TestD2(unittest.TestCase):
 def test_strict_macro_lag(self):
  d=pd.DataFrame({'v':[1,2,9]},index=pd.to_datetime(['2023-01-02','2023-01-03','2023-01-06']))
  c,p,t,pt=lagged(d,'2023-01-09');self.assertEqual(float(c.v),2);self.assertEqual(str(t.date()),'2023-01-03')
 def test_missing_stale(self):
  d=pd.DataFrame({'v':[1,2]},index=pd.to_datetime(['2023-01-02','2023-01-03']))
  self.assertIsNone(lagged(d,'2023-01-20'))
 def test_all_series_end_before_holdout(self):
  for s in ['DGS2','DGS10','SP500','VIXCLS','VXVCLS','T10YIE']:
   self.assertLessEqual(macro_load(s).index.max(),pd.Timestamp('2024-12-31'))
 def test_execution_exit_no_hindsight(self):
  t=pd.date_range('2024-01-03 10:00',periods=33,freq='15min');d=pd.DataFrame({'open_bid':.7,'high_bid':.701,'low_bid':.699},index=t).drop(t[2]);e={'entry_time':t[0],'end_time':t[-1],'side':1,'atr':.01}
  self.assertEqual(simulate_signal(e,d,1.5*PIP,.1*PIP)['status'],'censored_missing_bar')
if __name__=='__main__':unittest.main()
