import pandas as pd, fx_costs as F
def test_rollover_wider_than_london():
    assert F.spread_pips('EURUSD','2024-03-05 21:30')>F.spread_pips('EURUSD','2024-03-05 10:00')
def test_week_open_key():
    assert F._key(pd.Timestamp('2024-03-03 22:10'))=='week_open'
def test_round_trip_floor():   # never below spread + commission + slippage
    assert F.round_trip_pips('EURUSD','2024-03-05 10:00','2024-03-06 10:00',tier='stress')>=1.0+1.4+0.6-1e-9
def test_reprice_direction():
    t=pd.DataFrame(dict(sym=['EURUSD'],entry=['2024-03-05 21:30'],exit=['2024-03-06 10:00'],R=[1.0],stop_pips=[30.0],cost_pips_charged=[3.1]))
    r=F.reprice(t,tier='stress'); assert r.R.iloc[0]<1.0 and F.reprice(t,tier='base').R.iloc[0]>1.0 and r.cost_source.iloc[0] in ('fallback','ticks')
def test_tiers_ordered():
    a=[F.round_trip_pips('EURUSD','2024-03-05 10:00','2024-03-05 14:00',tier=k) for k in ('low','base','stress')]
    assert a[0]<a[1]<a[2] and a[2]>=1.0+1.4+0.6-1e-9 and abs(a[1]-(0.3+1.4+0.2))<0.01 and abs(a[0]-(0.1+1.4))<0.01
def test_commission_pair_dependent():
    assert F.comm_pips('USDJPY')>F.comm_pips('EURUSD')>F.comm_pips('USDCHF')
def test_v3_low_commission_published_per_side():
    assert F.COMM_USD_RT['low']==14.0 and abs(F.comm_pips('EURUSD','low')-1.4)<1e-9
def test_v3_timestamp_conversion():
    # USDJPY 2012 (~80) vs 2024 (~150): commission in pips must be ~half in 2012
    a=F.comm_pips('USDJPY','base','2012-03-06 10:00'); b=F.comm_pips('USDJPY','base','2024-06-04 10:00')
    assert 0.9<a<1.3 and 1.9<b<2.4 and F.pip_value_usd('EURJPY','2012-03-06 10:00')[1]=='timestamp'
    # no look-ahead: before 21:00 uses the previous day's close
    u=F._usdq(); r0,_=F.usd_per_quote('JPY','2024-06-04 20:59'); r1,_=F.usd_per_quote('JPY','2024-06-04 21:00')
    assert r0==float(u.loc[u.date==pd.Timestamp('2024-06-03'),'JPY'].iloc[0]) and r1==float(u.loc[u.date==pd.Timestamp('2024-06-04'),'JPY'].iloc[0])
    assert F.usd_per_quote('JPY','2030-01-01')[1]=='fixed_fallback' and F.usd_per_quote('USD','2012-01-03')==(1.0,'exact')
def test_v3_pair_price_cross():
    p,_=F.pair_price('EURJPY','2024-06-04 10:00'); assert 160<p<175
def test_v3_breakdown_sums():
    b=F.cost_breakdown('GBPJPY','2024-03-05 10:00','2024-03-08 10:00',tier='base',side=+1,stop_exit=True)
    assert abs(b['total_pips']-(b['spread_pips']+b['slippage_pips']+b['stop_extra_pips']+b['commission_pips']+b['swap_pips']))<1e-9
    assert b['spread_source'] in ('estimated','measured_proxy') and b['swap_source']=='estimated' and 'not FundedNext' in b['venue']
    assert b['swap_pips']<0      # 2024 long GBPJPY earns carry (GBP >> JPY rates) after 1% markup
    assert F.round_trip_pips('GBPJPY','2024-03-05 10:00','2024-03-08 10:00',tier='base',side=+1,stop_exit=True)==b['total_pips']
def test_swap_sign_and_triple():
    # 2024: USD rates > EUR -> long EURUSD pays, short earns less markup; Tue 20:00 -> Thu 20:00 crosses Tue(1)+Wed(3) = 4 nights
    assert F.rollovers('2024-03-05 20:00','2024-03-07 20:00')==4
    lo=F.swap_pips('EURUSD','2024-03-05 20:00','2024-03-07 20:00',+1); sh=F.swap_pips('EURUSD','2024-03-05 20:00','2024-03-07 20:00',-1)
    assert lo>0 and sh<lo
def test_no_swap_intraday():
    assert F.swap_pips('EURUSD','2024-03-05 10:00','2024-03-05 18:00',+1)==0.0
if __name__=='__main__':
    for k,f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok',k)
