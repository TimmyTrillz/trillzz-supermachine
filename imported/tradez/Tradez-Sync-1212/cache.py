from pathlib import Path
import sys,os,hashlib,numpy as np,pandas as pd
out=Path(__file__).parent
from tkc import tape
root=Path(os.environ['APPDATA'])/'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks'
symbols=['USTEC','US500','XAUUSD']
for m in ['09','10','11','12','05','06','07']:
 for s in symbols:
    p=root/s/('2025'+m+'.tkc')
    dest=out/(s+'2025'+m+'.npz')
    if dest.exists(): continue
    data,meta=tape(p,s,{1:(0,2000000000000)})
    t,b,a=data[1]
    print(meta['raw_records']-len(t),flush=True)
    bad=(a<b)|(b<=0)|~np.isfinite(a+b)
    print(s,m,len(t),pd.Timestamp(t[0],unit='ms'),pd.Timestamp(t[-1],unit='ms'),bad.sum(),(np.diff(t)<0).sum(),np.median(b),np.median(a-b),flush=True)
    k=(t//3600000%24>=16)&(t//3600000%24<=23)
    t,b,a=t[k],b[k],a[k]
    np.savez(dest,t=t,b=b,a=a,sha=hashlib.sha256(p.read_bytes()).hexdigest())

