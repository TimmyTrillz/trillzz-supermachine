from pathlib import Path
import sys,os,hashlib,numpy as np,pandas as pd
out=Path(__file__).parent
from tkc import tape
root=Path(os.environ['APPDATA'])/'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks'
symbols=['USTEC','US500','XAUUSD']

v=pd.read_csv(out/'VIX.csv',parse_dates=['DATE'],index_col='DATE').CLOSE.sort_index()
rows=[];hashes=[]
for m in pd.period_range('2023-01','2024-12',freq='M'):
 days=v.index[v.index.to_period('M')==m]
 for s in symbols[1:2]:
    p=root/s/(m.strftime('%Y%m')+'.tkc')
    data,meta=tape(p,s,{d:(d.value//1000000+16*3600000,d.value//1000000+23*3600000+120000) for d in days})
    hashes.append(meta)
    for d in days:
        if d not in data:continue
        t,b,a=data[d]
        start=d.value//1000000
        summer=pd.Timestamp(d).tz_localize('America/New_York').dst().seconds>0
        marks=start+np.array([990,1020+60*summer,1139+60*summer,1140+60*summer,1320+60*summer])*60000
        ii=np.searchsorted(t,marks)
        delay=np.where(ii<len(t),t[ii.clip(max=len(t)-1)]-marks,99999999)
        o,i,j,k,l=ii
        cnt=[np.searchsorted(t,marks[0]+u*60000) for u in [-15,0,15]]
        gap=np.diff(t[k:l+1]).max(initial=0)
        z=[np.nan]*8
        if k<len(t):
            L=min(l,len(t)-1)
            z=[(a[j]+b[j])/(a[i]+b[i])-1,b[k],a[k],b[L],a[L],b[k:L+1].min(),a[k:L+1].max(),(b[j]+a[j])/(b[o]+a[o])-1]
        rows.append([d,s,summer,*delay,gap,*np.diff(cnt),*z])
    pd.DataFrame(hashes).to_csv(out/'us.csv',index=False)
    pd.DataFrame(rows,columns='date symbol summer opening first signal entry exit gap before after move bid ask B A low high openmove'.split()).to_csv(out/'usmarks.csv',index=False)
 print(m,len(rows),flush=True)

