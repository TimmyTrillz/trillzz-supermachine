import unittest
import pandas as pd
import research20 as r
class Research20Tests(unittest.TestCase):
 def test_frozen(self):r.verify()
 def test_rank_uses_only_two_predecision_fridays(self):
  a=pd.Timestamp('2023-03-10 18:00');b=a-pd.Timedelta(days=7);t=pd.Timestamp('2023-03-14 10:00');ds={}
  for i,s in enumerate(r.SYMS):ds[s]=pd.DataFrame({'open_bid':[1.,1+i*.01,1000.]},index=[b,a,t])
  hi,lo,_=r.rank(ds,t.normalize());self.assertEqual(hi,'NZDUSD');self.assertEqual(lo,'AUDUSD');ds['NZDUSD'].loc[t,'open_bid']=-100.;self.assertEqual(r.rank(ds,t.normalize())[0],'NZDUSD')
 def test_censor_and_ambiguous_stop(self):
  t=pd.Timestamp('2023-01-03 10:00');df=pd.DataFrame({'open_bid':[1.0],'high_bid':[1.4],'low_bid':[.8]},index=[t]);e={'entry_time':t,'end_time':t+pd.Timedelta(minutes=30),'side':1,'atr':.1}
  z=r.sim(df,e,0,0,0);self.assertEqual(z['exit_reason'],'stop_ambiguous');self.assertAlmostEqual(z['exit_price'],.9)
  df.iloc[0]=[1.,1.01,.99];z=r.sim(df,e,0,0,0);self.assertEqual(z['status'],'censored_missing_bar')
 def test_gap_stop(self):
  t=pd.Timestamp('2023-01-03 10:00');df=pd.DataFrame({'open_bid':[1.,.8],'high_bid':[1.01,.82],'low_bid':[.99,.79]},index=pd.date_range(t,periods=2,freq='15min'));e={'entry_time':t,'end_time':t+pd.Timedelta(minutes=30),'side':1,'atr':.1};z=r.sim(df,e,0,0,0);self.assertEqual(z['exit_reason'],'stop_gap');self.assertEqual(z['exit_price'],.8)
 def test_rollover_triple(self):
  self.assertEqual(r.rollover(pd.Timestamp('2023-01-05 00:00'),pd.Timestamp('2023-01-03 10:00')),4)
if __name__=='__main__':unittest.main()
