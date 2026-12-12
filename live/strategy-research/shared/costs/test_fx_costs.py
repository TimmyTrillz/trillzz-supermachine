import pandas as pd, fx_costs as F
def test_rollover_wider_than_london():
    assert F.spread_pips('EURUSD','2024-03-05 21:30')>F.spread_pips('EURUSD','2024-03-05 10:00')
def test_week_open_key():
    assert F._key(pd.Timestamp('2024-03-03 22:10'))=='week_open'
def test_round_trip_floor():   # never below spread + commission + slippage
    assert F.round_trip_pips('EURUSD','2024-03-05 10:00','2024-03-06 10:00')>=1.0+1.4+0.6-1e-9
def test_reprice_direction():
    t=pd.DataFrame(dict(sym=['EURUSD'],entry=['2024-03-05 21:30'],exit=['2024-03-06 10:00'],R=[1.0],stop_pips=[30.0],cost_pips_charged=[3.1]))
    r=F.reprice(t); assert r.R.iloc[0]<1.0 and r.cost_source.iloc[0] in ('fallback','ticks')
if __name__=='__main__':
    for k,f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok',k)
