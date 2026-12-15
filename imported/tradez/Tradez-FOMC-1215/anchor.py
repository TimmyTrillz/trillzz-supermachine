from pathlib import Path
import hashlib,os,zipfile,numpy as np,pandas as pd
from tkc import tape
root=Path(os.environ['APPDATA'])/'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks/US500'
old=pd.read_csv('../Tradez-EuroOpen/sources.csv').set_index('1')['2']
rows=[]
for date in '20210127 20210317 20210428 20210616 20210728 20210922 20220126 20220316 20220504 20220615 20220727 20220921'.split():
 d=pd.Timestamp(date);key=date[:6];base=d.value//1000000
 utc=19 if d.month==1 else 18
 p=Path.home()/f'OneDrive/Documents/ChatGPT/bot/multiasset400/opening-range/histdata/SPXUSD_{key}.zip'
 assert hashlib.sha256(p.read_bytes()).hexdigest()==old[p.name]
 with zipfile.ZipFile(p) as z:
    with z.open(next(n for n in z.namelist() if n.lower().endswith('.csv'))) as f:
        q=pd.read_csv(f,header=None,usecols=[0,1,2],names=['stamp','bid','ask'])
 q=q[q.stamp.str.startswith(date)]
 t=pd.to_datetime(q.stamp,format='%Y%m%d %H%M%S%f').astype('datetime64[ms]').astype('int64').to_numpy()
 path=root/(key+'.tkc')
 data,meta=tape(path,'US500',{date:(base+19*3600000,base+23*3600000)})
 assert meta['sha256']==old[path.name]
 for src,(T,b,a),offset in [('HD',(t,q.bid.values,q.ask.values),-5),('MQ',data.get(date,(np.array([]),np.array([]),np.array([]))),2)]:
    assert (np.diff(T)>=0).all() and (b>0).all() and (a>=b).all()
    for off in [offset,offset+1]:
        mark=base+(utc+off)*3600000
        i,j,k=T.searchsorted(mark+np.array([-60000,0,60000]))
        mid=(b[i:k]+a[i:k])/2
        ok=j>i and k>j and mark-T[j-1]<=30000 and T[j]-mark<=30000
        rng=np.ptp(mid[j-i-1:]) if ok else np.nan
        rows.append([date,src,utc,off,j-i,k-j,rng,ok,rng*np.sqrt(k-j)])
 pd.DataFrame(rows,columns='date src utc offset pre post amplitude valid score'.split()).to_csv('events.csv',index=False)
 print(date,flush=True)

