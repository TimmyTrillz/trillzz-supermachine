import unittest,pandas as pd
from run_new import signal_macro
class Tests(unittest.TestCase):
 def setUp(self):
  self.claims=pd.DataFrame({'ICSA':[200000,230000,190000]},index=pd.to_datetime(['2024-01-06','2024-01-13','2024-01-20']))
  self.copper=pd.DataFrame({'PCOPPUSDM':[100,106,90]},index=pd.to_datetime(['2023-11-01','2023-12-01','2024-01-01']))
 def test_claims_positive_favors_buy(self):
  x=signal_macro(self.claims,'2024-01-27','D2-08');self.assertEqual(x['side'],1);self.assertEqual(x['macro_observation_date'],'2024-01-13')
 def test_future_claims_do_not_change_signal(self):
  a=signal_macro(self.claims,'2024-01-27','D2-08');b=self.claims.copy();b.loc['2024-01-20','ICSA']=999999;self.assertEqual(a,signal_macro(b,'2024-01-27','D2-08'))
 def test_copper_lag_and_direction(self):
  x=signal_macro(self.copper,'2024-02-15','D2-07');self.assertEqual(x['side'],1);self.assertEqual(x['macro_observation_date'],'2023-12-01')
 def test_stale_values_not_used(self):self.assertIsNone(signal_macro(self.claims,'2024-04-01','D2-08'))
if __name__=='__main__':unittest.main()
