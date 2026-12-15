"""Offline crash, race and consistency checks, v4. No terminal or network."""
import os,json,sys,subprocess,tempfile,shutil
from pathlib import Path
from paper4 import (Hold,db,origin,tape,quote,event,deliver,recover,mock_issue,enc,facts,t0,sha)
if not __debug__:raise RuntimeError('Assertions required')
def block(fn,*a):
    try:fn(*a)
    except Hold:return
    raise AssertionError('required HOLD missing')
def worker():
    d,h,x,stage=json.loads(sys.stdin.read())
    def kill(t):
        if stage==t:os._exit(77)
    try:deliver(Path(sys.argv[1]),d,h,x,x['ms'],kill)
    except Hold:sys.exit(13)
def child(p,d,h,x,stage):
    z=subprocess.Popen([sys.executable,'-B',str(Path(__file__).resolve()),str(p)],stdin=subprocess.PIPE)
    z.stdin.write(enc([d,h,x,stage]).encode());z.stdin.close()
    return z
def setup(p,items):
    origin(p);data=[];h=mock_issue(p,data)
    for x in items:
        deliver(p,data,h,x,x['ms']);data.append(x);h=mock_issue(p,data)
    return data,h
def count(p):
    with db(p) as c:return len(facts(c)[1])
def base(p):
    d,h=setup(p,tape());s=recover(p,d,h)
    assert [r['kind'] for r in s['ledger']]==['quote','buy','stale_refusal','quote','protective_sell','quote','flat_refusal']
    assert [r['ms']-t0 for r in s['ledger']]==[0,0,2000,5000,5000,20000,20000]
    assert [r['equity'] for r in s['ledger']]==[500000,499989,499989,499899,499892,499892,499892]
    assert [r['cash'] for r in s['ledger']]==[500000,499995,499995,499995,499892,499892,499892]
    assert [(r['price'],r['fee']) for r in s['ledger'] if r['price']]==[(110006,5),(109908,5)]
    assert (s['ledger'][4]['gross'],s['ledger'][4]['net'])==(-98,-108)
    assert s['remaining']==0 and count(p)==2
    print('PASS D003 seven event ledger, two fills, opening equity, both refusals, post-close quote')
def crash(p,stage,exe):
    d,h=setup(p,tape()[:3]);x=dict(tape()[3],executable=exe)
    assert child(p,d,h,x,stage).wait(timeout=15)==77
    full=d+[x];rebound=quote(5,t0+6000,110020,110024)
    if stage=='before_ingest':
        block(mock_issue,p,full);block(recover,p,full,h)
        block(deliver,p,d,h,rebound,rebound['ms'])
        block(deliver,p,d,h,x,t0+6000)
        assert count(p)==1
        print('PASS',stage,exe,'HOLD known source gap, no backfill')
        return
    block(recover,p,d,h)
    new=mock_issue(p,full);s=recover(p,full,new)
    filled=exe and stage=='after_effect_commit'
    assert s['pending']==(not filled) and count(p)==1+filled
    assert s['remaining']==(0 if filled else 1000)
    block(deliver,p,full,new,event(5,t0+5300,'buy'),t0+5300)
    # A failed entry request cannot bypass the protective latch.
    assert recover(p,full,new)==s
    s2=deliver(p,full,new,rebound,rebound['ms'])
    assert s2['remaining']==0 and count(p)==2 and not s2['pending']
    sell,=[r for r in s2['ledger'] if r['kind']=='protective_sell']
    assert (sell['ms']-t0,sell['price'],sell['net'])==((5000,109908,-108) if filled else (6000,110018,2))
    assert recover(p,full+[rebound],mock_issue(p,full+[rebound]))==s2
    print('PASS',stage,exe,'one sell at',sell['ms']-t0,'ms price',sell['price'])
def faults(root):
    p=root/'corrupt';d,h=setup(p,tape()[:4]);s=recover(p,d,h)
    for bad in [None,{},dict(h,remaining=1000),dict(h,complete=False),dict(h,through=3),dict(h,clock='unknown'),dict(h,history='')]:
        block(recover,p,d,bad)
    block(recover,p,d[:-1],h);block(recover,p,d+[d[-1]],h)
    print('PASS missing, partial, stale, wrong-clock, conflicting checkpoints and source mismatch')
    with db(p) as c:r=facts(c)[1][4]
    for i,bad in enumerate([dict(r,status='partial'),dict(r,remaining=500),dict(r,execution='X'),dict(r,time_ms=t0),dict(r,side='buy'),dict(r,units=1),dict(r,fills=[dict(r['fills'][0],fee_cents=6)])]):
        with db(p) as c:c.execute('UPDATE deals SET body=? WHERE n=4',(enc(bad),));c.commit()
        block(recover,p,d,h);block(mock_issue,p,d)
    with db(p) as c:c.execute('DELETE FROM deals WHERE n=4');c.commit()
    block(recover,p,d,h);block(mock_issue,p,d)
    print('PASS partial, residual, wrong ID, timestamp, side, size or fee and lost receipt with retained head')
    with db(p) as c:
        c.execute('INSERT INTO deals VALUES (?,?,?)',(4,r['intent'],enc(r)))
        c.execute('DELETE FROM certified');c.commit()
    block(recover,p,d,h);block(mock_issue,p,d)
    print('PASS no fresh completeness statement after lost receipt or missing certification')
    p.unlink();block(recover,p,d,h);assert not p.exists()
    print('PASS missing store refused without automatic creation')
def time_checks(root):
    p=root/'bad';d,h=setup(p,tape()[:3]);x=tape()[3]
    for kw in [dict(source=t0),dict(source=x['ms']-1001),dict(source=x['ms']+1),dict(online=False),
               dict(fresh=False),dict(bid=0),dict(bid=x['ask']),dict(seq=2),dict(seq=5),
               dict(ms=t0),dict(executable=1),dict(source=None),dict(ask=1),dict(ask=1.2)]:
        z=dict(x,**kw);block(deliver,p,d,h,z,z['ms'])
        assert recover(p,d,h)['remaining']==1000
    block(deliver,p,d,h,x,x['ms']+1)
    print('PASS stale, future, offline, crossed, zero spread, duplicate, sequence gap, time reversal and delayed attempt')
    s=deliver(p,d,h,dict(x,source=x['ms']-1000),x['ms'])
    assert s['cash']==499892
    print('PASS inclusive maximum quote age 1000 ms')
    p=root/'pending';d,h=setup(p,tape()[:3]+[dict(x,executable=False)])
    assert recover(p,d,h)['pending']
    for i in [5,6]:
        y=quote(i,t0+5000+i*100,110020,110024,executable=False)
        assert deliver(p,d,h,y,y['ms'])['pending'];d.append(y);h=mock_issue(p,d)
    y=quote(7,t0+6000,109850,109870)
    s=deliver(p,d,h,y,y['ms'])
    assert s['cash']==499832 and s['ledger'][-1]['price']==109848
    print('PASS persistent protection across two unexecutable rebounds and adverse gap at +6s, net -168 cents')
def race(root):
    p=root/'race';d,h=setup(p,tape()[:3]);x=tape()[3]
    z=[child(p,d,h,x,'none') for _ in range(4)]
    assert sorted(a.wait(timeout=15) for a in z)==[0,13,13,13]
    assert count(p)==2
    print('PASS four simultaneous workers on a common head, one simulated close')
def rewind(root):
    p=root/'rewind';d,h=setup(p,tape()[:3]);x=tape()[3]
    shutil.copyfile(p,root/'before')
    assert deliver(p,d,h,x,x['ms'])['cash']==499892
    new=mock_issue(p,d+[x])
    block(deliver,p,d,h,x,x['ms'])
    assert recover(p,d+[x],new)['remaining']==0
    print('PASS stale worker retry denied, trusted snapshot shows flat')
    shutil.copyfile(root/'before',p)
    block(recover,p,d+[x],new);block(deliver,p,d,new,x,x['ms'])
    print('PASS rewound mock database refused with surviving parent commitment')
    assert deliver(p,d,h,x,x['ms'])['cash']==499892
    print('LIMIT rollback of mock authority, stream, clock and parent commitment permits second simulated close')
def entryfaults(root):
    for stage in ('after_ingest','before_effect_commit','after_effect_commit'):
        p=root/('entry'+stage);d,h=setup(p,tape()[:1]);x=tape()[1]
        assert child(p,d,h,x,stage).wait(timeout=15)==77
        block(deliver,p,d,h,x,x['ms'])
        if stage=='after_effect_commit':
            post=d+[x]
            assert recover(p,post,mock_issue(p,post))['remaining']==1000 and count(p)==1
        else:
            block(mock_issue,p,d+[x])
        print('PASS entry',stage,'reconciled once' if stage=='after_effect_commit' else 'unresolved HOLD')
def same_feed_rewind(root):
    p=root/'same-feed';d,h=setup(p,tape()[:3]);x=tape()[3];full=d+[x]
    def snapshot(tag):
        if tag=='after_ingest':shutil.copyfile(p,root/'quoted')
    assert deliver(p,d,h,x,x['ms'],snapshot)['cash']==499892
    current=mock_issue(p,full)
    shutil.copyfile(root/'quoted',p)
    block(recover,p,full,current)
    # Deliberately violate the trust contract. Stream and clock remain correct.
    stale=mock_issue(p,full)
    assert current['feed']==stale['feed'] and current['through_ms']==stale['through_ms']
    assert stale['history']!=current['history'] and stale['remaining']==1000
    assert recover(p,full,stale)['pending']
    y=quote(5,t0+6000,110020,110024)
    assert deliver(p,full,stale,y,y['ms'])['cash']==500002
    print('LIMIT identical quote history and forward time still permit a second simulated sell if a rewound service can certify itself')
def run():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);base(root/'base')
        for stage in ['before_ingest','after_ingest','before_reservation','before_effect_commit','after_effect_commit']:
            for exe in [True,False]:crash(root/(stage+str(exe)),stage,exe)
        entryfaults(root);faults(root);time_checks(root);race(root);rewind(root);same_feed_rewind(root)
if __name__=='__main__':
    if len(sys.argv)>1:worker()
    else:run()
