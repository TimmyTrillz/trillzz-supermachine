from exposure import *
L=ExposureLimits()
def test_two_usd_shorts_hit_cap():   # long EURUSD + long GBPUSD + long AUDUSD = -112.5 USD
    op=[('EURUSD',1,37.5),('GBPUSD',1,37.5)]
    assert exposure_check(op,'AUDUSD',1,37.5,0.65,100000,0.05,0,L).startswith('currency exposure USD')
def test_offsetting_ok():            # long EURUSD + short GBPUSD: USD nets to 0, EUR +37.5, GBP -37.5
    assert exposure_check([('EURUSD',1,37.5)],'GBPUSD',-1,37.5,1.25,100000,0.05,0,L) is None
def test_cross_counts_both_legs():   # long EURUSD + long EURJPY = EUR +75 ok; third EUR long blocked
    op=[('EURUSD',1,37.5),('EURJPY',1,37.5)]
    assert exposure_check(op,'EURGBP',1,37.5,0.85,127000,0.04,0,L).startswith('currency exposure EUR')
def test_notional_cap():
    assert exposure_check([],'EURUSD',1,37.5,1.1,100000,1.0,0,L)=='max notional'
def test_non_fx_fails_closed():
    assert exposure_check([],'US500',1,37.5,5000,1,0.1,0,L).startswith('fail closed')
def test_fail_closed_inputs():
    assert fail_closed(0,1.1,1e-4,1e5,7,1e5,L)=='fail closed: no quote'
    assert fail_closed(1.1,1.1001,1e-4,0,7,1e5,L)=='fail closed: no pip-value conversion'
    assert fail_closed(1.1,1.1001,1e-4,1e5,None,1e5,L)=='fail closed: commission unknown'
    assert fail_closed(1.1,1.1005,1e-4,1e5,7,1e5,L).startswith('fail closed: spread')
    assert fail_closed(1.1001,1.1,1e-4,1e5,7,1e5,L)=='fail closed: crossed quote'
    assert fail_closed(1.1,1.1001,1e-4,1e5,7,1e5,L) is None
if __name__=='__main__':
    n=0
    for k,v in list(globals().items()):
        if k.startswith('test_'): v(); n+=1
    print(f'{n} passed')
