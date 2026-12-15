import os, tempfile, datetime as dt, json
from risk_engine import Limits
from state_store import Store, reconcile, try_enter, signal_id
T=dt.datetime(2026,1,6,10,0); VPP=100000.0
def fresh():
    d=tempfile.mkdtemp(); return Store(os.path.join(d,'state.json'))
def test_restart_keeps_day_and_positions():
    s=fresh(); acc,acted,lb,_=s.load(Limits(risk_per_trade=37.5,max_open=4,max_open_risk=150))
    sid=signal_id('K1','EURUSD',T); lots,_=try_enter(acc,acted,sid,T,1.1,1.095,VPP,{'EURUSD':1.1},'EURUSD',1)
    assert lots>0; acc.on_close(sid,1.098,T+dt.timedelta(hours=1)); s.save(acc,acted,{'K1|EURUSD':T.isoformat()})
    a2,ac2,lb2,note=s.load(); assert note=='main' and abs(a2.balance-acc.balance)<1e-9 and a2.day==acc.day and a2.day_start_balance==acc.day_start_balance
    assert len(a2.trading_days)==1 and lb2['K1|EURUSD']==T.isoformat()
def test_duplicate_signal_after_restart_refused():
    s=fresh(); acc,acted,_,_=s.load(Limits(max_open=4,max_open_risk=150)); sid=signal_id('K1','EURUSD',T)
    try_enter(acc,acted,sid,T,1.1,1.095,VPP,{'EURUSD':1.1},'EURUSD',1); s.save(acc,acted,{})
    a2,ac2,_,_=s.load(); lots,why=try_enter(a2,ac2,sid,T+dt.timedelta(minutes=5),1.1,1.095,VPP,{'EURUSD':1.1},'EURUSD',1)
    assert lots==0 and why=='duplicate signal id' and len(a2.open)==1
def test_same_symbol_second_module_refused():
    s=fresh(); acc,acted,_,_=s.load(Limits(max_open=4,max_open_risk=150))
    try_enter(acc,acted,signal_id('K1','EURUSD',T),T,1.1,1.095,VPP,{'EURUSD':1.1},'EURUSD',1)
    lots,why=try_enter(acc,acted,signal_id('K2','EURUSD',T),T,1.1,1.095,VPP,{'EURUSD':1.1},'EURUSD',1)
    assert lots==0 and why=='symbol already open'
def test_corrupt_main_uses_backup_and_blocks():
    s=fresh(); acc,acted,_,_=s.load(); s.save(acc,acted,{}); acc.balance=5010; s.save(acc,acted,{})
    open(s.path,'w').write('{"trunc')   # crash mid-write simulation
    a2,_,_,note=s.load(); assert note=='backup' and a2.balance==5000 and a2.halted
def test_both_unreadable_blocks():
    s=fresh(); open(s.path,'w').write('x'); a,_,_,note=s.load(); assert a.halted and 'unreadable' in note
def test_reconcile_mismatch_blocks_entries():
    s=fresh(); acc,acted,_,_=s.load(Limits(max_open=4,max_open_risk=150)); sid=signal_id('K1','EURUSD',T)
    try_enter(acc,acted,sid,T,1.1,1.095,VPP,{'EURUSD':1.1},'EURUSD',1)
    assert reconcile(acc,{sid:acc.open[sid].lots})==[] and not acc.halted
    bad=reconcile(acc,{}); assert bad and acc.halted
    lots,why=acc.can_enter(T,1.2,1.195,VPP,{'GBPUSD':1.2}); assert lots==0 and why.startswith('halted')
def test_orphan_at_broker_blocks():
    s=fresh(); acc,_,_,_=s.load(); assert reconcile(acc,{'X|USDJPY|2026':0.01}) and acc.halted
def test_atomic_save_leaves_no_tmp():
    s=fresh(); acc,acted,_,_=s.load(); s.save(acc,acted,{}); assert not os.path.exists(s.path+'.tmp')
if False:
    n=0
    for k,v in list(globals().items()):
        if k.startswith('test_'): v(); n+=1
    print(f'{n} passed')

from state_store import entry_allowed_now
def test_disconnect_blocks_entry():
    ok,why,_=entry_allowed_now(False,1,T,T); assert not ok and why=='disconnected'
def test_stale_quote_blocks_and_not_marked():
    ok,why,mark=entry_allowed_now(True,900,T,T); assert not ok and why=='stale quote' and not mark
def test_late_signal_after_restart_dropped_and_marked():
    ok,why,mark=entry_allowed_now(True,1,T,T+dt.timedelta(hours=3)); assert not ok and mark
def test_on_time_signal_ok():
    assert entry_allowed_now(True,5,T,T+dt.timedelta(minutes=10))[0]
if __name__=='__main__':
    n=0
    for k,v in list(globals().items()):
        if k.startswith('test_'): v(); n+=1
    print(f'{n} passed')
