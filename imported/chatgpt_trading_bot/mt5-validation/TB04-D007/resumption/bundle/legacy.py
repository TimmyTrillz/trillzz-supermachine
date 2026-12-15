"""Independent replay on pinned v2 adapter and unmodified v3.1. No Windows files."""
from pathlib import Path
import subprocess as sp, tempfile, datetime as dt, sys, zipfile, hashlib, json, os
import reference as r
if not __debug__: raise RuntimeError('Assertions required')
root=Path(__file__).resolve().parent
raw=json.loads((root/'D003.json').read_bytes())
ev=raw['events'];t=ev[0][0]
f=dict(fixture='D003-transcription',symbol='EURUSD',units=raw['baseUnits'],point_scale=raw['priceScale'],
    entry_fee_cents=raw['entryCommissionCents'],exit_fee_cents=raw['exitCommissionCents'],
    exit_slip_points=raw['slippagePoints']['stopBidMinus'],cash_cents=raw['initialCashCents'],
    key='D003',side=1,open_ms=t,filled_entry=ev[0][3]+raw['slippagePoints']['entryAskPlus'],stop=raw['stop'],
    quotes=[dict(ms=ev[3][0],bid=ev[3][2],ask=ev[3][3],online=True,fresh=True,executable=True)])
op=r.entry(f);stop=r.tick(f,f['quotes'][0]);c=r.config(f)
def replay_v2(d):
    for n,h in [('TB04-SENTINEL-005.zip','4ede18bc05f6ba2350e592e3a4963484de40d26ebc977cea9f11661b7dea3df3'),
                ('SENTINEL-Search-D-v014.zip','2d615408fd7e62be0fb8241bfd9cb618d74caf2df41bba8b959891a91a656cd7')]:
        assert hashlib.sha256((root/n).read_bytes()).hexdigest()==h
    with zipfile.ZipFile(root/'TB04-SENTINEL-005.zip') as z:
        for n in ['paper.py','inputs.sha256','candidate.py','build_v2.py']:(d/n).write_bytes(z.read(n))
    src=d/'src';src.mkdir()
    with zipfile.ZipFile(root/'SENTINEL-Search-D-v014.zip') as z:
        for n in z.namelist():
            if n.endswith('.py'):(src/Path(n).name).write_bytes(z.read(n))
    for cmd in [('candidate.py','src','v1'),('build_v2.py','v1','v2')]:
        sp.run([sys.executable,'-B',*cmd],cwd=d,check=True)
    sys.path[:0]=[str(d/'v2'),str(d)]
    from state_store import Store
    from risk_engine import Position
    from paper import Paper
    p=Paper(Store(str(d/'paperstate')))
    when=dt.datetime.fromtimestamp(t/1000,dt.UTC).replace(tzinfo=None)
    p.acted.add('D003')
    p.a.on_open(Position('D003','EURUSD',1,raw['lots'],f['filled_entry']/100000,raw['stop']/100000,when,100000,entry_fee=0.05),when)
    assert p.persist() and round(p.a.balance*100)==499995 and round(p.a.equity({'EURUSD':ev[0][2]/100000})*100)==499989
    res=p.tick('D003',when+dt.timedelta(seconds=5),stop['bid']/100000,stop['ask']/100000)
    assert res==(1.09907,-1.74) and round(p.a.balance*100)==499826
    print('v2 injected D003 opening position then original tick',res,'cash cents',round(p.a.balance*100))
def run():
    with tempfile.TemporaryDirectory() as temp:
        d=Path(temp);replay_v2(d)
        x=r.fixture(f)['events']
        assert x[-1]['result']==dict(kind='close',price=109908,fee=5,gross=-98,net=-108)
        assert x[0]['state']['cash']==499995 and x[1]['state']['cash']==499892
        print('v3.1 D003 slice',x[-1]['result'],'cash cents',x[-1]['state']['cash'])
        for executable in [True,False]:
            path=d/str(executable);r.init(path,c);r.Paper(path,c).submit(op)
            p=sp.run([sys.executable,'-B',str(root/'legacy.py'),str(path),str(int(executable))],timeout=20)
            assert p.returncode==76
            p=r.Paper(path,c)
            mark=p.submit(dict(stop,ms=t+6000,bid=110020,ask=110024))
            assert mark['kind']=='mark' and p.status()['position']['pending'] is False
            print('RED stop lost after process exit before reservation, executable',executable)
        path=d/'stale';r.init(path,c);p=r.Paper(path,c);p.submit(op)
        assert p.submit(dict(stop,source_ms=t))['kind']=='close'
        print('RED stale source time ignored when caller claims fresh')
if __name__=='__main__':
    if len(sys.argv)==3:
        def fault(tag):
            if tag=='before_reservation':os._exit(76)
        r.Paper(sys.argv[1],c,fault).submit(dict(stop,executable=bool(int(sys.argv[2]))))
        raise AssertionError('fault missed')
    run()
