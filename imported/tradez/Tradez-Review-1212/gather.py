from pathlib import Path
import sys,os,hashlib,numpy as np,pandas as pd
out=Path(__file__).parent
from tkc import tape
root=Path(os.environ['APPDATA'])/'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks'


v=pd.read_csv(out.parent/'Tradez-Audit-1226/VIX.csv',parse_dates=['DATE'],index_col='DATE').CLOSE.sort_index()
hashes=[];rows=[]
for m in pd.period_range('2019-01','2022-12',freq='M'):
 days=v.index[v.index.to_period('M')==m]
 p=root/'US500'/(m.strftime('%Y%m')+'.tkc')
 data,meta=tape(p,'US500',{d:(d.value//1000000+16*3600000,d.value//1000000+22*3600000) for d in days})
 hashes.append(meta)
 for d in days:
    if d not in data:continue
    t,b,a=data[d]
    marks=d.value//1000000+np.array([975,990,1004,1005,1080,1139,1140,1290])*60000
    ids=t.searchsorted(marks)
    lag=np.where(ids<len(t),t[ids.clip(max=len(t)-1)]-marks,99999999)
    mid=(a+b)*.5
    for name,i,j,k,l in [('auction',1,2,3,4),('drift',1,5,6,7)]:
        if max(lag[[i,j,k]])>=60000:continue
        I,J,K,L=ids[[i,j,k,l]]
        gap=np.diff(t[K:L+1]).max(initial=0)
        stop=min(L,len(t)-1)
        rows.append([d,name,mid[J]/mid[I]-1,b[K],a[K],b[stop],a[stop],b[K:stop+1].min(),a[K:stop+1].max(),gap,lag[l],ids[1]-ids[0],ids[3]-ids[1]])
 pd.DataFrame(hashes).to_csv('source.csv',index=False)
 pd.DataFrame(rows,columns='date rule move bid ask B A low high gap delay before after'.split()).to_csv('quotes.csv',index=False)
 if m.month%3==0:print(m,len(rows),flush=True)

