import unittest
import pandas as pd
import expansion as x
class ExpansionTest(unittest.TestCase):
 def test_dates_and_clock(self):
  self.assertEqual(len(x.RBA),19)
  self.assertEqual(x.rba_time('2023-07-04'),pd.Timestamp('2023-07-04 07:30'))
  self.assertEqual(x.rba_time('2024-02-06'),pd.Timestamp('2024-02-06 05:30'))
 def test_signal_requires_complete_bars(self):
  t=pd.Timestamp('2023-07-04 07:30');z=pd.DataFrame({'open_bid':[.65,.651],'close_bid':[.651,.652]},index=pd.date_range(t,periods=2,freq='15min'));n=pd.DataFrame({'open_bid':[.60,.60],'close_bid':[.60,.60]},index=z.index)
  self.assertGreater(x.rba_value(z,n,t),.001)
  self.assertIsNone(x.rba_value(z,n.iloc[:1],t))
 def test_cot_source_timing(self):
  i=pd.to_datetime(['2023-01-03','2023-01-10']);c=pd.DataFrame({'Open_Interest_All':[100,100],'Lev_Money_Positions_Long_All':[10,15],'Lev_Money_Positions_Short_All':[10,10]},index=i);a=pd.DataFrame({'open_bid':[.7,.71]},index=i+pd.Timedelta(hours=10))
  v=x.cot_value(c,a,pd.Timestamp('2023-01-18').date(),.005);self.assertAlmostEqual(v[0],.05);self.assertAlmostEqual(v[1],.01)
  self.assertIsNone(x.cot_value(c,a,pd.Timestamp('2023-01-17').date(),.005))
 def test_locks(self):self.assertEqual(len(x.check_lock()[0]),2)
if __name__=='__main__':unittest.main()
