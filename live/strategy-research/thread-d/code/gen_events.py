"""Thread D: frozen B-NM4 pre-FOMC drift (PREREG_HR_BATCH13 E1, entry 'prev19', no filter) on US500 and US30,
plus K1 gap-follow (g1.0 R30 close) streams from thread C's independent C8 ledgers (post Monday-bug)."""
import sys, glob, numpy as np, pandas as pd
from zoneinfo import ZoneInfo
sys.path.insert(0,'/mnt/project-files/strategy-research/thread-c/code'); from c5_struct import to_utc
B='/mnt/project-files/strategy-research'; OUT=f'{B}/thread-d/components'; NY=ZoneInfo('America/New_York')
cal=pd.read_csv(f'{B}/data/US_EVENT_CALENDAR_2010_2024.csv'); fomc=pd.to_datetime(cal[cal.event=='FOMC'].date)
COST={'US500':(0.6,0.25),'US30':(2.5,1.0)}  # spread pts, slippage pts/side
def load(s):
    fs=sorted(glob.glob(f'{B}/thread-c/data/mt5_idx/{s}_M15_20*.csv')); fs=[f for f in fs if int(f[-8:-4])>=2018]
    df=pd.concat([pd.read_csv(f) for f in fs]); st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M')
    df.index=pd.DatetimeIndex(to_utc(st.reset_index(drop=True)).values); return df[~df.index.duplicated()].sort_index()
rows=[]
for s in COST:
    df=load(s); day=df.index.floor('D')
    d=df.groupby(day).agg(h=('high','max'),l=('low','min'),c=('close','last'))
    atr=(np.maximum(d.h-d.l,np.maximum(abs(d.h-d.c.shift()),abs(d.l-d.c.shift())))).rolling(20).mean()
    for f in fomc:
        if f<pd.Timestamp('2018-02-01'): continue
        pv=f-pd.Timedelta(days=1)
        if pv.weekday()>=5: continue
        et=pd.Timestamp(f.year,f.month,f.day,13,45,tz=NY).tz_convert('UTC').tz_localize(None); en=pv+pd.Timedelta(hours=19)
        w=df[(df.index>=en)&(df.index<et)]
        a=atr[atr.index<pv.normalize()+pd.Timedelta(days=1)]
        if len(w)<10 or not len(a) or not np.isfinite(a.iloc[-1]): continue
        A=a.iloc[-1]; e=w.open.iloc[0]; stop=e-A
        hit=w.low.values<=stop; x=w.close.iloc[-1]; xt=et; stopped=False
        if hit.any(): k=int(np.argmax(hit)); x=min(stop,w.open.iloc[k]); xt=w.index[k]+pd.Timedelta(minutes=15); stopped=True
        for cs,m in (('base',1),('stress',2)):
            sp,sl=COST[s]; swap=e*(0.05+0.025)/360  # one night of long financing (~rate+2.5%)
            cost=m*(sp+2*sl)+swap+(sl*m if stopped else 0)
            rows.append(('E1_PREFOMC',cs,s,en,xt,(x-e-cost)/A,np.nan))
# K1 from C8 independent ledgers: entry ~10:00-11:00 ET, exit 16:00 ET same day (intraday; times approximate)
for cs,fn in (('base','base'),('stress','stress')):
    L=pd.read_csv(f'{B}/thread-c/results/C8_J3_INDEP_US13_{fn}.csv'); dts=pd.to_datetime(L.date)
    en=[pd.Timestamp(x.year,x.month,x.day,10,15,tz=NY).tz_convert('UTC').tz_localize(None) for x in dts]
    ex=[pd.Timestamp(x.year,x.month,x.day,16,0,tz=NY).tz_convert('UTC').tz_localize(None) for x in dts]
    for i in range(len(L)): rows.append(('K1_GAPFOLLOW',cs,L.sym.iloc[i],en[i],ex[i],L.R.iloc[i],np.nan))
E=pd.DataFrame(rows,columns=['comp','cost','sym','entry','exit','R','mae'])
E.to_csv(f'{OUT}/EVENTS_K1_components.csv',index=False)
print(E.groupby(['comp','cost',E.entry.dt.year>=2022]).R.agg(['size','mean']).round(3))
