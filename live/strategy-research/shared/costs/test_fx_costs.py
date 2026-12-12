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
    assert a[0]<a[1]<a[2] and a[2]>=1.0+1.4+0.6-1e-9 and abs(a[1]-(0.3+1.4+0.2))<0.01
def test_commission_pair_dependent():
    assert F.comm_pips('USDJPY')>F.comm_pips('EURUSD')>F.comm_pips('USDCHF')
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
