import pandas as pd, numpy as np, challenge_sim as C
T=lambda s: pd.Timestamp(s)
def df(rows): return pd.DataFrame(rows,columns=['entry','exit','R'])
def test_netting():  # -150 then +100 then -100 on one day: net -150 -> no breach (v1 summed losses: 250 -> breach)
    tr=df([(T('2030-01-02 09:00'),T('2030-01-02 10:00'),-6.0),(T('2030-01-02 10:30'),T('2030-01-02 11:00'),4.0),(T('2030-01-02 11:30'),T('2030-01-02 12:00'),-4.0)])
    r=C._phase(C._prep(tr),25,400,end=T('2030-01-03'))
    assert r['result']!='breach', r
def test_daily_breach_real():  # net -225 in a day -> breach
    tr=df([(T('2030-01-02 09:00'),T('2030-01-02 10:00'),-5.0),(T('2030-01-02 10:30'),T('2030-01-02 11:00'),-4.0)])
    assert C._phase(C._prep(tr),25,400,guard=False,end=T('2030-01-03'))['result']=='breach'
def test_guard_skips_not_breach():  # 6 simultaneous winners at $37.50: 6th skipped by guard (6*37.5>200), no breach
    tr=df([(T('2030-01-02 09:00'),T('2030-01-05 09:00'),1.0)]*6)
    r=C._phase(C._prep(tr),37.5,400,end=T('2030-02-01'))
    assert r['result']!='breach' and r['skipped']==1, r
def test_v1_would_breach_stop_mode():  # stress mode (all at stop) still breaches when guard is off
    tr=df([(T('2030-01-02 09:00'),T('2030-01-05 09:00'),1.0)]*6)
    assert C._phase(C._prep(tr),37.5,400,guard=False,floating='stop',end=T('2030-02-01'))['result']=='breach'
def test_inactivity_separate():
    tr=df([(T('2030-01-02 09:00'),T('2030-01-02 10:00'),1.0),(T('2030-04-02 09:00'),T('2030-04-02 10:00'),1.0)])
    assert C._phase(C._prep(tr),25,400,end=T('2030-06-01'))['result']=='inactive'
def test_exit_cutoff():  # a big winner that exits after the window must not count
    tr=df([(T('2030-01-02'),T('2030-01-03'),1.0),(T('2030-01-04'),T('2030-03-01'),30.0)])
    r=C.run_challenge(tr,25,T('2030-01-01'),T('2030-02-01'))
    assert r['result']=='P1_open', r
def test_min_days():  # +16R in one day on one trade: target hit but only 1 trading day -> not passed yet
    tr=df([(T('2030-01-02 09:00'),T('2030-01-02 10:00'),16.0)])
    assert C._phase(C._prep(tr),25,400,end=T('2030-01-20'))['result']=='open'
def test_floor():
    rows=[(T('2030-01-02')+pd.Timedelta(days=i),T('2030-01-02')+pd.Timedelta(days=i,hours=1),-1.0) for i in range(17)]
    assert C._phase(C._prep(df(rows)),25,400,guard=False,end=T('2030-03-01'))['result']=='breach'
    r=C._phase(C._prep(df(rows)),25,400,end=T('2030-06-01'))   # guard stops trading at the floor -> account dies of inactivity
    assert r['result']=='halted' and r['skipped']==1, r
def test_gap_through_breaches_even_with_guard():
    rows=[(T('2030-01-02')+pd.Timedelta(days=i),T('2030-01-02')+pd.Timedelta(days=i,hours=1),-1.0) for i in range(15)]+[(T('2030-01-20'),T('2030-01-21'),-2.0)]
    assert C._phase(C._prep(df(rows)),25,400,end=T('2030-03-01'))['result']=='breach'
def test_resample_maxopen():
    rng=np.random.default_rng(0); e=pd.date_range('2030-01-01',periods=300,freq='D')
    tr=pd.DataFrame(dict(entry=e,exit=e+pd.Timedelta(days=10),R=rng.normal(0,1,300)))
    s=C.resample(tr,365,3,rng,maxopen=2)
    for t in s.entry: assert ((s.entry<=t)&(s.exit>t)).sum()<=2
def test_pass_and_payout():
    d=pd.bdate_range('2030-01-01',periods=120)
    tr=pd.DataFrame(dict(entry=d+pd.Timedelta(hours=10),exit=d+pd.Timedelta(hours=11),R=1.0))
    r=C.run_challenge(tr,25,end=d[-1]+pd.Timedelta(days=1))
    assert r['result']=='PASS' and r['first_payout']>0, r
def test_iid_sanity():
    s=C.iid_check(edge=0.0,n=300)
    assert 0.05<s.get('PASS',0)<0.6, s
if __name__=='__main__':
    import sys
    for k,f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok',k)

