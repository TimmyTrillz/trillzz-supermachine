"""Rebuild pinned v2 locally in a temporary directory and demonstrate failure modes."""
import sys,tempfile,subprocess,datetime as dt,zipfile,hashlib,os,io
from pathlib import Path
if not __debug__:raise RuntimeError('use assertions')
def pack(path,h):
    raw=Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==h
    return zipfile.ZipFile(io.BytesIO(raw))
def run(root):
    sys.path[:0]=[str(root/'v2'),str(root)]
    from state_store import Store
    from paper import Paper
    t=dt.datetime(2030,1,8,10)
    def stop(p):return p.tick('A',t+dt.timedelta(seconds=5),1.0989,1.099)
    def fail(*a):raise OSError('injected write fault')
    if sys.argv[1]=='--child':
        p=Paper(Store(str(root/'crash')))
        def crash(*args):
            assert p.a.closed==1 and not p.a.open
            (root/'effect').write_text('simulated effect before local save')
            os._exit(76)
        p.store.save=crash
        stop(p)
        raise RuntimeError('crash missed')
    s=Store(str(root/'open'))
    save=s.save
    def second(*args):
        if Path(s.path).exists():fail()
        save(*args)
    s.save=second
    assert not Paper(s).scripted('A',1,t)
    assert Paper(Store(s.path)).scripted('B',1,t)
    print('RED second save failed, unrelated entry accepted after restart')
    s=Store(str(root/'close'));p=Paper(s);assert p.scripted('A',1,t)
    s.save=fail
    assert stop(p)==(1.09887,-12.7) and p.failed
    assert stop(Paper(Store(s.path)))==(1.09887,-12.7)
    print('RED failed close write returned fill and allowed duplicate after restart')
    s=Store(str(root/'crash'));assert Paper(s).scripted('A',1,t)
    r=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--child',str(root)])
    assert r.returncode==76 and (root/'effect').exists() and stop(Paper(s))==(1.09887,-12.7)
    print('RED process died after simulated effect, repeated close accepted')
    s=Store(str(root/'backup'));p=Paper(s);assert p.scripted('A',1,t)
    assert stop(p)==(1.09887,-12.7)
    Path(s.path).write_text('{')
    p=Paper(s)
    assert p.note=='backup' and p.a.halted and stop(p)==(1.09887,-12.7)
    print('RED stale backup flagged halted yet allowed duplicate close')
if sys.argv[1]=='--child':run(Path(sys.argv[2]))
else:
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);src=root/'src';src.mkdir()
        a=pack(sys.argv[1],'4ede18bc05f6ba2350e592e3a4963484de40d26ebc977cea9f11661b7dea3df3')
        b=pack(sys.argv[2],'2d615408fd7e62be0fb8241bfd9cb618d74caf2df41bba8b959891a91a656cd7')
        for n in ('paper.py','candidate.py','inputs.sha256','build_v2.py'):
            (root/n).write_bytes(a.read(n))
        for n in b.namelist():
            if n.endswith('.py'):(src/Path(n).name).write_bytes(b.read(n))
        for cmd in [('candidate.py','src','v1'),('build_v2.py','v1','v2')]:
            subprocess.run([sys.executable,'-B',*cmd],cwd=root,check=True)
        run(root)
