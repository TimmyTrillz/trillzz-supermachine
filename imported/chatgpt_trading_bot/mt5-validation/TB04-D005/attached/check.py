"""TB04 MT5-001 offline regression and fault injection. No trading interface."""
import datetime as dt, json, math, sys, tempfile, inspect, importlib
from pathlib import Path
assert __debug__
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import exposure as ex, state_store as st
from risk_engine import Account,Position
T=dt.datetime(2030,1,8,10)
delta=dt.timedelta
results=[]
def record(group,name,fn):
    try:
        ok,out=fn()
        results.append([group,name,'PASS' if ok else 'FAIL',str(out)])
    except Exception as e:
        results.append([group,name,'ERROR',type(e).__name__+': '+str(e)])
def original(f):
    f()
    return True,'ok'
for mod in ('test_risk_engine','test_state_store','test_exposure'):
    for name,f in inspect.getmembers(importlib.import_module(mod),inspect.isfunction):
        if name.startswith('test_'): record('original',name,lambda:original(f))
def probe(name,fn): record('probe',name,fn)
def verdict(v,expected):
    return (v==expected,v)
def inputs(index,val):
    x=[1.1,1.1001,.0001,100000,7,100000]
    x[index]=val
    return verdict(bool(ex.fail_closed(*x,ex.ExposureLimits())),True)
for field,i,v in [('NaN bid',0,math.nan),('NaN commission',4,math.nan),('infinite conversion',3,math.inf),('zero pip',2,0)]:
    probe('reject '+field,lambda:inputs(i,v))
for sym in ('XAUUSD','USDUSD','EURUSD'):
    probe('FX filter '+sym,lambda:verdict(ex.exposure_check([],sym,1,25,1.1,1e5,.01,0,ex.ExposureLimits()) is None,sym=='EURUSD'))
for name,age,bar in [('future quote',-1,T),('future bar',0,T+delta(seconds=1)),('valid time',1,T)]:
    probe(name,lambda:verdict(st.entry_allowed_now(True,age,bar,T)[0],name=='valid time'))
def sized(vpp):
    r=Account().can_enter(T,1.1,1.095,vpp,{})
    return r[0]==0,r
probe('reject zero conversion',lambda:sized(0))
def restore(mode):
    with tempfile.TemporaryDirectory() as d:
        obj=st.Store(str(Path(d)/'a.json'))
        a=Account()
        if mode=='freeze': a.frozen='operator review'
        obj.save(a,set(),{})
        p=Path(obj.path)
        v=json.loads(p.read_text())
        if mode=='version': v['version']=909
        if mode=='balance': v['balance']=float('nan')
        if mode=='field': del v['acted']
        p.write_text(json.dumps(v))
        b=obj.load()[0]
        r=b.can_enter(T,1.1,1.095,1e5,{})
        return bool((b.halted or b.frozen) and not r[0]),(r,b.halted,b.frozen)
for mode in ('freeze','version','balance','field'):
    probe('restart '+mode,lambda:restore(mode))
def existing():
    a=Account()
    a.on_open(Position('a','EURUSD',1,.1,1.1,1.098,T,100000),T)
    return a
def broker():
    a=existing()
    r=st.reconcile(a,{'a':math.nan})
    return bool(r and a.halted),r
probe('invalid broker volume',broker)
def floating():
    a=existing()
    quotes={'EURUSD':1.079}
    kill=a.check(T,quotes)
    r=a.can_enter(T,1.2,1.19,1e5,quotes)
    return ('FLATTEN_ALL' in kill and r[0]==0),(kill,r)
probe('no permission during floating kill',floating)
def quick(amounts,warn,breach):
    a=Account()
    for i,usd in enumerate(amounts):
        t=T+delta(minutes=i*3)
        a.on_open(Position('x','EURUSD',1,1,1.1,1.099,t,100000),t)
        a.on_close('x',1.1+usd/100000,t+delta(seconds=10 if i==0 else 90))
    acts=a.check(t+delta(minutes=2),{})
    seen=('QUICK_STRIKE_WARNING' in acts,'QUICK_STRIKE_THRESHOLD' in acts)
    return seen==(warn,breach),(a.quick,a.closed,acts)
for label,values,w,b in [('40pct',[40,15,15,15,15],True,True),('20pct',[20,20,20,20,20],True,False),('quick loss',[-5,5],False,False),('10pct',[10,90],False,False)]:
    probe(label,lambda:quick(values,w,b))
for row in results: print(*row,sep=' | ')
for group in ('original','probe'):
    print(group,{s:sum(g==group and x==s for g,n,x,v in results) for s in ('PASS','FAIL','ERROR')})
sys.exit(int(any(x!='PASS' for g,n,x,v in results)))
