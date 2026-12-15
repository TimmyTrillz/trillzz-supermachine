import sys,datetime as dt,tempfile,json
from pathlib import Path
if not __debug__:raise SystemExit('Do not use -O')
version=sys.argv[1]
sys.path.insert(0,str(Path(sys.argv[2]).resolve()))
from risk_engine import Account,Position
from state_store import Store
if version=='v2':from paper import Paper
T=dt.datetime(2030,1,8,10)
ms=lambda n:dt.timedelta(milliseconds=n)
def emit(**k): print(json.dumps(dict(version=version,**k),sort_keys=True))
def stops(root):
    for side,bid,ask,price in [(1,1.09890,1.09900,1.09887),(-1,1.10100,1.10110,1.10113)]:
        if version=='v2':
            store=Store(str(root/str(side)))
            s=Paper(store)
            assert s.scripted('A',side,T)
            s=Paper(store)
            a=s.a
        else:
            a=Account()
            a.on_open(Position('A','EURUSD',side,.1,1.1,1.099 if side==1 else 1.101,T,1e5),T)
        cash=round(a.balance,2)
        gate=a.can_close('A',T+ms(5000))
        assert gate is False
        result=None
        if version=='v2':
            assert cash==4999.30
            result=s.tick('A',T+ms(5000),bid,ask)
            assert result==(price,-12.70) and round(a.balance,2)==4987.30 and not a.open
            assert s.tick('A',T+ms(5000),bid,ask) is None
            s=Paper(store)
            assert not s.scripted('A',side,T+ms(70000)) and not s.a.open and round(s.a.balance,2)==4987.30
        else: assert cash==5000
        emit(case='stop',side=side,elapsed_ms=5000,bid=bid,ask=ask,entry_cash=cash,generic_gate=gate,protective_fill_and_net=result,open_after=len(a.open),balance=round(a.balance,2))
def cycle(root,amounts,times):
    a=Account()
    store=Store(str(root/'cycle'))
    for i,(amt,m) in enumerate(zip(amounts,times)):
        t=T+dt.timedelta(minutes=3*i)
        a.on_open(Position(str(i),'EURUSD',1,1,1.1,1.09,t,1e5),t)
        a.on_close(str(i),1.1+amt/1e5,t+ms(m))
        store.save(a,{str(j) for j in range(i+1)},{})
        a,_,_,note=store.load()
        assert not a.halted and note=='main'
    acts=a.check(t+ms(120000),{})
    def share(inclusive):
        return round(100*sum(x for x,m in zip(amounts,times) if m<30000 or (inclusive and m==30000))/sum(amounts),3)
    lo,hi=share(False),share(True)
    if version=='v2':
        assert 100*a.quick_cents/a.positive_cents==lo
        assert 100*(a.quick_cents+a.exact_cents)/a.positive_cents==hi
        assert ('QUICK_STRIKE_REVIEW' in acts)==(lo!=hi)
        assert ('QUICK_STRIKE_THRESHOLD' in acts)==(lo>=30)
        assert ('QUICK_STRIKE_WARNING' in acts)==(lo>=20)
    emit(case='quick',recorded=amounts,durations_ms=times,strict_pct=lo,inclusive_pct=hi,count_pct=round(a.quick/a.closed*100,3),actions=acts)
def faults(root):
    store=Store(str(root/'issues'))
    p=Paper(store)
    assert p.scripted('B',1,T)
    for bid,ask,kw in [(1.0989,1.099,dict(online=False)),(1.0989,1.099,dict(fresh=False)),(0,0,{}),(1.1,1.09,{}),(float('nan'),1.1,{})]:
        assert p.tick('B',T+ms(4500),bid,ask,**kw) is None and 'B' in p.a.open
    assert p.tick('B',T+ms(5000),1.0989,1.099,executable=False) is None
    p=Paper(store)
    assert p.a.open['B'].stop_pending and p.a.can_enter(T+ms(5500),1.1,1.09,1e5,{'EURUSD':1.1002})[0]==0
    assert p.tick('B',T+ms(6000),1.1002,1.1003)==(1.10017,0.30)
    assert p.a.positive_cents==p.a.quick_cents==30
    Path(store.path).write_text('{')
    p=Paper(store)
    assert p.note=='backup' and p.a.halted and not p.scripted('C',1,T)
    store=Store(str(root/'failed'))
    p=Paper(store)
    def fail(*args):raise OSError('injected')
    store.save=fail
    assert not p.scripted('D',1,T) and p.failed and p.a.halted and not p.a.open and p.a.balance==5000
    emit(case='adapter_faults',result='PASS')
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    stops(root)
    for m in [29999,30000,30001]:cycle(root,[40,15,15,15,15],[m]+[90000]*4)
    cycle(root,[40,10,50],[10000,30000,90000])
    if version=='v2':faults(root)
