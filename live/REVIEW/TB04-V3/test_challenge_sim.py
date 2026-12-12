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
    assert r['result']=='PASS' and r['cash']>0, r
def test_iid_sanity():
    s=C.iid_check(edge=0.0,n=300)
    assert 0.05<s.get('PASS',0)<0.6, s

# ---- TB04 probes (ChatGPT independent review, 2026-12-12) + v3 features ----
def _f(rows): return C._prep(pd.DataFrame(rows,columns=['entry','exit','R','mae']))
def _d(n): return pd.Timestamp('2024-01-01')+pd.Timedelta(days=n)
def _t(n,r=1,m=0): return (_d(n),_d(n)+pd.Timedelta(hours=1),r,m)
def test_tb04_1_reward_anchor_first_funded_trade():  # first funded entry Jan 11 -> eligible 10 business days later (Jan 25)
    rw=C._phase(_f([_t(10),_t(14)]),25,0,start=_d(0),end=_d(28),funded=True)['rewards']
    assert len(rw)==1 and rw[0]['eligible']==pd.Timestamp('2024-01-11')+pd.offsets.BDay(10), rw
def test_tb04_2_reward_without_later_events():  # Jan 1 winner, nothing after: reward still becomes eligible on its own clock
    rw=C._phase(_f([_t(0)]),25,0,start=_d(0),end=_d(28),funded=True)['rewards']
    assert len(rw)==1 and rw[0]['eligible']==pd.Timestamp('2024-01-01')+pd.offsets.BDay(10) and rw[0]['received'] is None, rw
def test_tb04_3_mae_breach_and_drawdown():  # one trade with -9R adverse excursion at $25 = -$225 floating -> daily breach
    r=C._phase(_f([_t(0,1,-9)]),25,400,end=_d(5))
    assert r['result']=='breach' and r['max_daily_loss']>=225 and r['equity_known'], r
def test_tb04_3b_mae_drawdown_tracked_without_breach():
    r=C._phase(_f([_t(0,1,-4)]),25,400,end=_d(5))
    assert r['result']!='breach' and r['maxdd']>=100 and abs(r['max_total_loss']-100)<1e-6, r
def test_tb04_4_trading_day_rule_setting():  # two trades opened the same day, closed on two days
    rows=[_t(0,8),(_d(0)+pd.Timedelta(minutes=5),_d(1),8,0)]
    assert C._phase(_f(rows),25,400,end=_d(5),day_rule='both')['result']=='open'   # conservative default: only 1 open day
    assert C._phase(_f(rows),25,400,end=_d(5),day_rule='close')['result']=='pass'
def test_tb04_5_reward_timestamps_kept():
    r=C.run_challenge(_f([_t(0,8),_t(1,8),_t(2,4),_t(3,4),_t(4),_t(20)]),25,end=_d(28))
    assert r['result']=='PASS' and r['rewards'] and set(['eligible','requested','approved','received']).issubset(r['rewards'][0]), r
    assert r['days_to_first_reward'] is not None and r['reward_received_14d'] is None
def test_three_day_option():  # 3 days of +$50 or more -> eligible at end of 3rd profitable day, 60%
    rows=[_t(0,2),_t(1,2),_t(2,2)]
    rw=C._phase(_f(rows),25,0,start=_d(0),end=_d(10),funded=True,reward='three_day')['rewards']
    assert len(rw)==1 and rw[0]['eligible']==_d(3) and abs(rw[0]['amount']-150*0.6)<1e-6, rw
def test_on_demand_option_consistency():  # one +$125 trade = 100% of profit -> fails 40% consistency; add small winners
    one=C._phase(_f([_t(0,5)]),25,0,start=_d(0),end=_d(10),funded=True,reward='on_demand')['rewards']
    assert one==[]
    many=C._phase(_f([_t(0,2),_t(1,2),_t(2,2)]),25,0,start=_d(0),end=_d(10),funded=True,reward='on_demand')['rewards']
    assert len(many)==1 and abs(many[0]['amount']-150*0.9)<1e-6, many
if __name__=='__main__':
    for k,f in list(globals().items()):
        if k.startswith('test_'): f(); print('ok',k)

import unittest
class TestAll(unittest.TestCase):
    pass
for _k,_f2 in list(globals().items()):
    if _k.startswith('test_') and callable(_f2):
        setattr(TestAll,_k,(lambda f: lambda self: f())(_f2))
