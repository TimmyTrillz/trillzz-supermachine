from pathlib import Path
import sys,os,hashlib,numpy as np,pandas as pd
out=Path(__file__).parent
from tkc import tape
root=Path(os.environ['APPDATA'])/'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks'

import zipfile
v=pd.read_csv('../Tradez-Audit-1226/VIX.csv',parse_dates=['DATE'])
rows=[];sources=[]
for m in pd.period_range('2021-01','2022-09',freq='M'):
 if m.month>9:continue
 days=v.DATE[v.DATE.dt.to_period('M')==m]
 key=m.strftime('%Y%m')
 p=Path.home()/f'OneDrive/Documents/ChatGPT/bot/multiasset400/opening-range/histdata/SPXUSD_{key}.zip'
 sources.append(['HD',p.name,hashlib.sha256(p.read_bytes()).hexdigest()])
 with zipfile.ZipFile(p) as z:
    with z.open(next(n for n in z.namelist() if n.lower().endswith('.csv'))) as f:
        q=pd.read_csv(f,header=None,usecols=[0,1,2],names=['stamp','bid','ask'])
 q=q[q.stamp.str.slice(9,11)<'06']
 t=pd.to_datetime(q.stamp,format='%Y%m%d %H%M%S%f').astype('datetime64[ms]').astype('int64').to_numpy()
 assert (np.diff(t)>=0).all() and (q.bid>0).all() and (q.ask>=q.bid).all()
 for d in days:
    dst=int(bool(d.tz_localize('America/New_York').dst()))
    for src,(T,B,A),h in [('HD',(t,q.bid.values,q.ask.values),2)]:
        for j in [0]:
            start=d.value//1000000+(h+j)*3600000
            i,k=T.searchsorted([start,start+3600000])
            z=[np.nan]*7
            if k<len(T) and i<k:
                z=[T[i]-start,T[k]-start-3600000,np.diff(T[i:k+1]).max(),A[i],B[i],B[k],A[k]]
            rows.append([d,src,j,*z])
 pd.DataFrame(rows,columns='date src later entry exit gap ask bid B A'.split()).to_csv('clockmarks.csv',index=False)
 pd.DataFrame(sources).to_csv('clocksources.csv',index=False)
 print(key,flush=True)
old=pd.read_csv('ledger.csv',parse_dates=['date']).query('ok and later==0 and src=="MQ"')
h=pd.read_csv('clockmarks.csv',parse_dates=['date']).query('entry<60000 and exit<60000 and gap<=120000')
h['raw']=.2*(h.B+h.A-h.ask-h.bid)
g=h.merge(old[['date','gross']],on='date')
g['summer']=[bool(d.tz_localize('America/New_York').dst()) for d in g.date]
for k,w in g.groupby([g.date.dt.year,'summer']): print(k,len(w),w.raw.corr(w.gross))

