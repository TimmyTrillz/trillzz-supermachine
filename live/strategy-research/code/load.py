import pandas as pd, numpy as np, glob
D='/mnt/user-data/uploads/trillzz-shared/data/mt5_hist_copy_20261212/'
POINT={'XAUUSD':0.01,'AUDUSD':1e-5,'USDJPY':1e-3}
def eu_dst_utc_bounds(y):
    def last_sun(m):
        d=pd.Timestamp(y,m,31 if m in (3,10) else 30)
        return d-pd.Timedelta(days=(d.weekday()+1)%7)
    return last_sun(3)+pd.Timedelta(hours=1), last_sun(10)+pd.Timedelta(hours=1)
def to_utc(st):
    # server = UTC+3 in EU summer, else UTC+2
    utc2=st-pd.Timedelta(hours=2)
    off=pd.Series(2,index=st.index)
    for y in range(st.dt.year.min(), st.dt.year.max()+1):
        a,b=eu_dst_utc_bounds(y)
        m=(utc2>=a-pd.Timedelta(hours=1))&(utc2<b)
        off[m]=3
    return st-pd.to_timedelta(off,unit='h')
def load(sym):
    fs=sorted(glob.glob(D+f'{sym}_M15_*.csv'))
    df=pd.concat([pd.read_csv(f) for f in fs])
    st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M')
    df.index=pd.DatetimeIndex(to_utc(st.reset_index(drop=True)).values)
    df=df[~df.index.duplicated()].sort_index()
    df['spr']=df.spread_points*POINT[sym]
    h=df.resample('1h').agg({'open':'first','high':'max','low':'min','close':'last','spr':'first'}).dropna(subset=['open'])
    h.columns=['o','h','l','c','spr']
    h.loc[h.spr<=0,'spr']=np.nan
    return h
