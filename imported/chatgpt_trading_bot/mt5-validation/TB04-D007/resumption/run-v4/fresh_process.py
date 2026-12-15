"""Separate check of SENTINEL 007 v4. Run beside the original files. Offline only."""
from pathlib import Path
import subprocess, sys, tempfile, json, shutil
from paper4 import tape, deliver, origin, mock_issue, recover, Hold, quote, t0, db, facts
if not __debug__: raise RuntimeError('Assertions required')
def run(folder,stage):
    service=folder/'service'
    prefix=tape()[:4]
    def snap(tag):
        if tag=='after_ingest':shutil.copyfile(service,folder/'preclose')
    if stage=='original':
        origin(service)
        for i,x in enumerate(prefix):
            d=prefix[:i]
            deliver(service,d,mock_issue(service,d),x,x['ms'],snap if i==3 else lambda t:None)
        head=mock_issue(service,prefix)
        (folder/'newer').write_text(json.dumps(head))
    else:
        trusted=json.loads((folder/'newer').read_text()) if stage=='protected' else None
        head=mock_issue(service,prefix)
        if trusted:
            assert trusted['feed']==head['feed'] and trusted['through_ms']==head['through_ms']
            assert trusted['history']!=head['history']
            try:recover(service,prefix,trusted)
            except Hold:print('HOLD newer commitment survived restart');return
            raise AssertionError('rewind accepted against newer head')
        assert recover(service,prefix,head)['pending']
        q=quote(5,t0+6000,110020,110024)
        deliver(service,prefix,head,q,q['ms'])
    with db(service) as c:
        _,deals=facts(c)
        close,=[r for r in deals.values() if r['side']=='sell']
        print(json.dumps([close['intent'],close['execution'],close['time_ms'],close['fills'][0]['price'],head['feed']]))
def check():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        def step(stage):
            return subprocess.check_output([sys.executable,'-B',str(Path(__file__).resolve()),str(p),stage],text=True,timeout=20).strip()
        one=json.loads(step('original'))
        shutil.copyfile(p/'preclose',p/'service')
        assert step('protected')=='HOLD newer commitment survived restart'
        (p/'newer').unlink()
        two=json.loads(step('unprotected'))
        assert one[:2]==two[:2] and one[-1]==two[-1]
        assert one[2:4]==[t0+5000,109908] and two[2:4]==[t0+6000,110018]
        print('HOLD with newer head. Without it, same feed and intent, two observed mock effects across service histories.')
        print(one,two,sep='\n')
if __name__=='__main__':
    if len(sys.argv)==1: check()
    else:run(Path(sys.argv[1]),sys.argv[2])
