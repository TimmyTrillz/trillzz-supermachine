import numpy as np, pandas as pd, glob
import search_b8 as B
from families import atr
B.DATA.update({s:B.load(s) for s in B.XFX})
def hourly(s):
    fs=sorted(glob.glob(B.SRC+f'{s}_M15_*.csv')); df=pd.concat([pd.read_csv(f) for f in fs])
    st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M'); df.index=pd.DatetimeIndex(B.to_utc(st.reset_index(drop=True)).values)
    df=df[~df.index.duplicated()].sort_index()
    return df.resample('1h').agg({'open':'first','high':'max','low':'min','close':'last'}).dropna()
res=[]
for s in B.XFX:
    d=B.DATA[s]; A=atr(d); h=hourly(s); cost,sx,_,_,_,_=B.costs(s,d,False)
    cost=pd.Series(cost,index=d.index)
    for lab in d.index[d.index.weekday==0]:
        i=d.index.get_loc(lab)
        if i<21: continue
        sd=2*A.iloc[i-1]; c0=cost.iloc[i-1]
        for eh in (None,1,3):   # None = weekly open (as in batch), 1 = 01:00 UTC, 3 = 03:00 UTC
            start=lab-pd.Timedelta(hours=3) if eh is None else lab+pd.Timedelta(hours=eh)
            seg=h[(h.index>=start)&(h.index<lab+pd.Timedelta(hours=21))]
            if len(seg)<3: continue
            e=seg.open.iloc[0]; stop=e-sd
            hit=seg.low.values<=stop
            ex=(stop-sx) if hit.any() else seg.close.iloc[-1]
            res.append((s,lab,str(eh),(ex-e-c0)/sd))
R=pd.DataFrame(res,columns=['sym','lab','entry','R']); R['per']=np.where(R.lab<'2022-01-01','D','V')
print(R.groupby(['entry','per']).R.agg(['count','mean',lambda x:x.mean()/x.std()*np.sqrt(len(x))]).round(3))
print(R[R.per=='V'].groupby(['sym','entry']).R.mean().unstack().round(3))
