import unittest,pandas as pd,numpy as np
from factory import check_candidates,broker_from_eastern,macro_signal,cot_signal,news_signal,prepare_auction_demand
class FactoryTests(unittest.TestCase):
 def test_duplicate_families_rejected(self):
  x={'id':'D2-99','family':'front_end_treasury','handler':'credit','opportunities_per_year_prior':'1','event_clusters_prior':'1','prior_commercial_note':'yes'};a,r=check_candidates([x]);self.assertEqual(len(a),0);self.assertEqual(r[0]['reason'],'duplicate_family')
 def test_duplicate_ids_rejected(self):
  x={'id':'D2-02','family':'new','handler':'credit','opportunities_per_year_prior':'1','event_clusters_prior':'1','prior_commercial_note':'yes'};a,r=check_candidates([x]);self.assertEqual(r[0]['reason'],'duplicate_id')
 def test_handler_whitelist(self):
  x={'id':'D2-99','family':'new','handler':'invented','opportunities_per_year_prior':'1','event_clusters_prior':'1','prior_commercial_note':'yes'};a,r=check_candidates([x]);self.assertEqual(r[0]['reason'],'unsupported_or_unvetted_handler')
 def test_us_uk_dst_mismatch(self):
  self.assertEqual(str(broker_from_eastern('2024-03-15',9)),'2024-03-15 15:00:00');self.assertEqual(str(broker_from_eastern('2024-04-15',9)),'2024-04-15 16:00:00')
 def test_future_macro_mutation_irrelevant(self):
  x=pd.DataFrame({'DGS10':[4.,4.1,99.], 'T10YIE':[2.,2.,99.]},index=pd.to_datetime(['2024-01-02','2024-01-03','2024-01-06']));a=macro_signal(x,'2024-01-07','real_yield');x.iloc[-1]=[-100,-100];self.assertEqual(a,macro_signal(x,'2024-01-07','real_yield'));self.assertEqual(a['side'],-1)
 def test_cot_lag_and_side(self):
  c=pd.DataFrame({'Open_Interest_All':[1000,1000,1000],'Dealer_Positions_Long_All':[100,160,0],'Dealer_Positions_Short_All':[100,100,100]},index=pd.to_datetime(['2024-01-02','2024-01-09','2024-01-16']));x=cot_signal(c,'2024-01-17');self.assertEqual(x['cluster_date'],'2024-01-09');self.assertEqual(x['side'],1)
 def test_news_does_not_use_future_bar(self):
  ts=broker_from_eastern('2024-04-15',8,30);idx=pd.date_range(ts,periods=4,freq='15min');d=pd.DataFrame({'open_bid':[.66]*4,'close_bid':[.6601,.661,.9,.9]},index=idx);x=news_signal(d,'2024-04-15',.004);d.iloc[2:,1]=.1;self.assertEqual(x,news_signal(d,'2024-04-15',.004));self.assertEqual(x['side'],1)
 def test_news_missing_window_fails_closed(self):
  ts=broker_from_eastern('2024-04-15',8,30);d=pd.DataFrame({'open_bid':[.66],'close_bid':[.67]},index=[ts]);self.assertIsNone(news_signal(d,'2024-04-15',.004))
 def test_auction_uses_only_prior_six(self):
  x=[{'auction_date':f'2024-0{i}-10','security_type':'Note','security_term':'10-Year','bid_to_cover_ratio':str(2+i*.1)} for i in range(1,9)]
  a=prepare_auction_demand(x)['2024-07-10'];x[-1]['bid_to_cover_ratio']='99';self.assertEqual(a,prepare_auction_demand(x)['2024-07-10']);self.assertAlmostEqual(a['difference'],.35)
 def test_funding_spread_direction(self):
  x=pd.DataFrame({'SOFR':[4.1,4.2,99.], 'DFF':[4.,4.,1.]},index=pd.to_datetime(['2024-01-02','2024-01-03','2024-01-06']));v=macro_signal(x,'2024-01-07','funding_stress');self.assertEqual(v['side'],-1);self.assertEqual(v['cluster_date'],'2024-01-03')
if __name__=='__main__':unittest.main()
