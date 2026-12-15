"""Additional candidate-only Quick Strike boundary, loss and restart checks."""
import sys,datetime as dt,tempfile
from pathlib import Path
assert __debug__
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
from state_store import Store
from risk_engine import Account, Position
warn='QUICK_STRIKE_WARNING'
flag='QUICK_STRIKE_THRESHOLD'
review='QUICK_STRIKE_REVIEW'
start=dt.datetime(2030,1,8,10)
def run(quick,ordinary,seconds):
    a=Account()
    for i,amt in enumerate([quick,ordinary]):
        t=start+dt.timedelta(minutes=3*i)
        a.on_open(Position(str(i),'EURUSD',1,1,1.1,1.09,t,1e5),t)
        a.on_close(str(i),1.1+amt/1e5,t+dt.timedelta(seconds=seconds if i==0 else 90))
        if i==0:
            with tempfile.TemporaryDirectory() as d:
                store=Store(str(Path(d)/'restart.json'))
                store.save(a,{'0'},{})
                a,acted,_,note=store.load()
                assert note=='main' and acted=={'0'} and a.halted is None
    return a.check(start+dt.timedelta(minutes=6),{})
cases=[(19.99,80.01,10,[]),(20,80,10,[warn]),(29.99,70.01,10,[warn]),(30,70,10,[warn,flag]),(80,20,30,[review]),(80,20,31,[]),(-10,-5,10,[]),(50,-10,10,[warn,flag])]
for q,o,s,wanted in cases:
    seen=run(q,o,s)
    assert seen==wanted,(q,o,s,seen,wanted)
    print('PASS',q,o,s,seen)
