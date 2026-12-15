from pathlib import Path
import sys,os,hashlib,numpy as np,pandas as pd
out=Path(__file__).parent
sys.path.insert(0,str(out.parent/'2026-11-26/go-x20-2/work/pytkc-python'))
from pytkc import TKCFile
root=Path(os.environ['APPDATA'])/'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks'
symbols=['USTEC','US500','XAUUSD']
for m in ['09','10','11','12','05','06','07']:
 for s in symbols:
    p=root/s/('2025'+m+'.tkc')
    dest=out/(s+'2025'+m+'.npz')
    if dest.exists(): continue
    t,b,a=TKCFile(p).to_numpy()
    bad=(a<b)|(b<=0)|~np.isfinite(a+b)
    print(s,m,len(t),pd.Timestamp(t[0],unit='ms'),pd.Timestamp(t[-1],unit='ms'),bad.sum(),(np.diff(t)<0).sum(),np.median(b),np.median(a-b),flush=True)
    np.savez(dest,t=t,b=b,a=a,sha=hashlib.sha256(p.read_bytes()).hexdigest())

