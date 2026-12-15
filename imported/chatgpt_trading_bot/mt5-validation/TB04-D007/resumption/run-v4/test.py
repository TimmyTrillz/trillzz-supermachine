import subprocess,tempfile,sys,json,os,shutil,sqlite3
from pathlib import Path
from reference import Paper,Hold,config,entry,tick,ratios,fixture,init,db,witness
if not __debug__:raise SystemExit("Assertions required")
here=Path(__file__).resolve().parent
f=json.loads((here/'lock.json').read_bytes())
c=config(f);op=entry(f);stop=tick(f,f['quotes'][0]);other=dict(op,key='B',ms=65000)
def block(fn):
    try:fn()
    except (Hold,OSError,sqlite3.Error):return
    raise AssertionError('unsafe acceptance')
def count(d):
    with db(d/'receipts') as con:return con.execute('SELECT count(*) FROM events').fetchone()[0]
def run(d,stage,act):
    def hook(tag):
        if stage==tag:os._exit(77)
    try:Paper(d,c,hook).submit(op if act=='open' else stop)
    except Hold:sys.exit(13)
def child(d,stage,a):
    return subprocess.Popen([sys.executable,'-B',str(here/'test.py'),str(d),stage,a])
if len(sys.argv)>1:
    run(Path(sys.argv[1]),*sys.argv[2:]);sys.exit()
def fresh(name):
    d=root/name;init(d,c);return d,Paper(d,c)
def fail(stage):
    def hook(tag):
        if stage==tag:raise OSError('synthetic write failure')
    return hook
def verify():
    for side,px in [(1,109887),(-1,110113)]:
        a=dict(f,side=side,stop=110000-side*100)
        if side<0:a['quotes']=[dict(f['quotes'][0],bid=110100,ask=110110)]
        o,x=fixture(a)['events']
        assert o['state']['cash']==499930 and x['state']['cash']==498730
        assert x['result']==dict(kind='close',price=px,fee=70,gross=-1130,net=-1270)
    # Separate explicit price and fee test. Never fit the unseen D003 fixture.
    alt=dict(f,fixture='ALT',units=2000,entry_fee_cents=12,exit_fee_cents=15,exit_slip_points=1)
    x=fixture(alt)['events'][-1]
    assert x['result']['net']==-249 and x['state']['cash']==499751
    block(lambda:fixture(dict(f,units=1)))
    print('PASS LOCK long/short, alternate independent costs and sub-cent refusal')
    for t,lo,hi in [(29999,4000,4000),(30000,0,4000),(30001,0,0)]:
        q=ratios([(t,4000)]+[(90000,1500)]*4)
        assert (q['strict'],q['inclusive'],q['positive'],q['review'])==(lo,hi,10000,t==30000)
    q=ratios([(10000,4000),(30000,1000),(90000,5000),(2000,-700)])
    assert (q['strict'],q['inclusive'],q['positive'])==(4000,5000,10000) and q['warning'] and q['threshold'] and q['review']
    print('PASS synthetic strict/inclusive and definite threshold with unresolved boundary')
    d,p=fresh('quote');p.submit(op)
    for fields in [dict(bid=0),dict(online=False),dict(fresh=False),dict(bid=110000),dict(ms=0),dict(ask=None)]:
        block(lambda:p.submit(dict(stop,**fields)))
    assert count(d)==1
    assert p.submit(dict(stop,executable=False))['kind']=='pending'
    p=Paper(d,c)
    block(lambda:p.submit(other))
    assert p.submit(dict(stop,ms=6000,bid=110020,ask=110030))['net']==30
    assert p.status()['quick']['strict']==30
    block(lambda:p.submit(dict(op,ms=8000)))
    block(lambda:p.submit(dict(stop,ms=9000)))
    print('PASS stale/offline/invalid quotes, pending protection on restart, first executable fill, duplicate denial')
    for action,event in [('open',op),('close',stop)]:
        base=int(action=='close')
        for which,stage in enumerate(['before_reservation','after_reservation','before_receipt','after_receipt','before_confirmation','after_confirmation']):
            d,p=fresh(action+stage)
            if base:p.submit(op)
            assert child(d,stage,action).wait(timeout=20)==77
            p=Paper(d,c)
            assert count(d)==base+int(which>=3)
            if which==0:
                assert len(p.status()['used'])==base
                p.submit(event);result='no effect, clean replay'
            elif which in [1,2]:
                block(p.status);block(p.reconcile);block(lambda:p.submit(other));block(lambda:p.submit(event))
                assert count(d)==base
                print('PASS',action,stage,'HOLD unknown receipt');continue
            elif which in [3,4]:
                block(p.status);block(lambda:p.submit(other));block(lambda:p.submit(event))
                p.reconcile();block(p.reconcile);result='matched receipt, no reissue'
            else:result='durable despite lost acknowledgement'
            assert count(d)==base+1 and p.status()==fixture(f)['events'][base]['state']
            block(lambda:p.submit(event))
            print('PASS',action,stage,result)
        d,p=fresh(action+'-save')
        if base:p.submit(op)
        block(lambda:Paper(d,c,fail('before_confirmation')).submit(event))
        p=Paper(d,c);block(p.status);block(lambda:p.submit(other));block(lambda:p.submit(event))
        p.reconcile()
        assert count(d)==base+1 and p.status()==fixture(f)['events'][base]['state']
        print('PASS',action,'failed second local save returned no fill and required reconciliation')
    for stage in ['before_reservation','before_receipt']:
        d,p=fresh('fault'+stage);block(lambda:Paper(d,c,fail(stage)).submit(op));assert count(d)==0
        if stage=='before_receipt':block(p.status);block(p.reconcile)
    print('PASS failed reservation and missing mock receipt')
    d,p=fresh('stale');p.submit(op);shutil.copyfile(d/'local',d/'old')
    p.submit(stop);shutil.copyfile(d/'old',d/'local')
    p=Paper(d,c);block(p.status);block(p.reconcile);block(lambda:p.submit(stop));block(lambda:p.submit(other))
    assert count(d)==2
    print('PASS stale local backup refused, two total receipts')
    d,p=fresh('config');p.submit(op)
    block(lambda:Paper(d,dict(c,units=20000)).submit(stop))
    for name in ['local','receipts']:
        d,p=fresh('missing'+name);p.submit(op);(d/name).unlink();block(p.status);block(lambda:p.submit(stop))
    d,p=fresh('bad');p.submit(op);(d/'local').write_bytes(b'bad state')
    block(p.status);block(lambda:p.submit(stop))
    d,p=fresh('disagree');p.submit(op)
    block(lambda:Paper(d,c,fail('before_confirmation')).submit(stop))
    with db(d/'receipts') as con:
        con.execute("UPDATE events SET body='{}' WHERE n=2");con.commit()
    block(p.status);block(p.reconcile);block(lambda:p.submit(stop))
    print('PASS configuration drift, missing stores, damaged local state and conflicting receipt')
    d,p=fresh('race')
    for action in ('open','close'):
        procs=[child(d,'none',action) for _ in range(4)]
        assert sorted(z.wait(timeout=20) for z in procs)==[0,13,13,13]
    assert count(d)==2 and p.status()['cash']==498730
    print('PASS four competing processes per operation, one open and one close')
    for action in ('open','close'):
        d,p=fresh('gap'+action)
        if action=='close':p.submit(op)
        assert child(d,'after_witness',action).wait(timeout=20)==77
        block(p.status);block(p.reconcile);block(lambda:p.submit(other));block(lambda:p.submit(stop))
        print('PASS',action,'interruption after witness before receipt halted')
    d,p=fresh('lost-witness');p.submit(op);witness(d).unlink();block(p.status);block(lambda:p.submit(stop))
    print('PASS missing witness refused')
    d,p=fresh('negative');p.submit(op)
    shutil.copyfile(witness(d),d/'witness.old')
    for n in ['local','receipts']:shutil.copyfile(d/n,d/(n+'.old'))
    p.submit(stop)
    for n in ['local','receipts']:shutil.copyfile(d/(n+'.old'),d/n)
    block(p.status);block(p.reconcile);block(lambda:p.submit(stop));block(lambda:p.submit(other))
    print('PASS simultaneous rewind of local and receipt files refused with witness')
    shutil.copyfile(d/'witness.old',witness(d))
    assert p.submit(stop)['kind']=='close'
    print('LIMIT coordinated rollback of ALL THREE mock stores permits a second close without genuine independent evidence')
with tempfile.TemporaryDirectory() as name:
    root=Path(name);verify()
