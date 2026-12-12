"""Data loading + per-symbol cost constants for the higher-risk branch (PREREG_HIGHER_RISK_20261212.md)."""
import numpy as np, pandas as pd, glob, os
D = '/mnt/user-data/uploads/trillzz-shared/data/mt5_hist_copy_20261212/'
D2 = '/mnt/project-files/strategy-research/data/mt5_newsymbols/'
CACHE = '/home/claude/hr/cache/'
D3 = '/mnt/project-files/strategy-research/data/mt5_usstocks/'
STK = {'spr': 0.0002}
POINT = {'AUS200':0.1,'EUSTX50':0.1,'HK50':0.1,'JPN225':1.0,'GBPJPY':0.001,'EURJPY':0.001,'AUDJPY':0.001,'CADJPY':0.001,'XAUUSD':0.01,'XAGUSD':0.001,'USDJPY':0.001,'US500':0.01,'US30':0.01,'DE40':0.01}
PIP = {'USDJPY':0.01,'GBPJPY':0.01,'EURJPY':0.01,'AUDJPY':0.01,'CADJPY':0.01}
TABLE_PIPS = {'EURUSD':1.0,'AUDUSD':1.2,'GBPUSD':1.4,'NZDUSD':1.6,'USDJPY':1.0,'USDCAD':1.6,'USDCHF':1.6,'EURGBP':1.5}
SWAP_PTS = {'AUDUSD':(6.3,-14.8),'EURUSD':(-0.7,-1.0),'GBPUSD':(-0.2,-2.2),'NZDUSD':(2.8,-6.7)}
FX = list(TABLE_PIPS)
METALS = ['XAUUSD','XAGUSD']
INDICES = ['US500','US30','DE40']
XFX10 = ['GBPAUD','GBPCAD','GBPJPY','GBPNZD','EURJPY','AUDJPY','EURAUD','EURCHF','AUDNZD','CADJPY']
IDX4 = ['AUS200','EUSTX50','JPN225','HK50']
US13 = ['AAPL','MSFT','NVDA','AMZN','GOOG','META','TSLA','AMD','NFLX','INTC','NKE','KO','BABA']
for _x in XFX10: TABLE_PIPS[_x] = 2.0
CONV = {'GBPAUD':('AUDUSD',1),'GBPCAD':('USDCAD',-1),'GBPJPY':('USDJPY',-1),'GBPNZD':('NZDUSD',1),'EURJPY':('USDJPY',-1),
        'AUDJPY':('USDJPY',-1),'EURAUD':('AUDUSD',1),'EURCHF':('USDCHF',-1),'AUDNZD':('NZDUSD',1),'CADJPY':('USDJPY',-1),
        'AUS200':('AUDUSD',1),'EUSTX50':('EURUSD',1),'JPN225':('USDJPY',-1),'HK50':(None,7.8)}
IDX_SPREAD = {'US500':0.6,'US30':2.5,'DE40':1.5}

def point(s): return POINT.get(s, 1e-5)
def pip(s): return PIP.get(s, 1e-4)

def last_sunday(y, m):
    d = pd.Timestamp(y, m, 31)
    return d - pd.Timedelta(days=(d.weekday()+1) % 7)

def server_to_utc(st):
    """server = UTC+3 between EU DST switches (last Sun Mar/Oct 01:00 UTC), else UTC+2."""
    u3 = st - pd.Timedelta(hours=3)
    summer = pd.Series(False, index=st.index)
    for y in range(st.dt.year.min(), st.dt.year.max()+1):
        a = last_sunday(y,3) + pd.Timedelta(hours=1); b = last_sunday(y,10) + pd.Timedelta(hours=1)
        summer |= (u3 >= a) & (u3 < b)
    return st - pd.to_timedelta(np.where(summer, 3, 2), unit='h')

def load_raw(sym):
    fs = sorted(glob.glob(D+f'{sym}_M15_*.csv')) or sorted(glob.glob(D2+f'{sym}_M15_*.csv')) or sorted(glob.glob(D3+f'{sym}_M15_*.csv.gz'))
    df = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
    st = pd.to_datetime(df.server_time, format='%Y.%m.%d %H:%M')
    df['server'] = st
    df['utc'] = server_to_utc(st)
    df = df.drop_duplicates('utc').sort_values('utc').reset_index(drop=True)
    return df

def load_m15(sym):
    """FX/metals M15 bars in UTC: arrays t (datetime64), o,h,l,c (bid), spr (price, NaN if <=0), server time."""
    os.makedirs(CACHE, exist_ok=True)
    p = CACHE+sym+'.pkl'
    if os.path.exists(p): return pd.read_pickle(p)
    df = load_raw(sym)
    out = pd.DataFrame({'o':df.open.values,'h':df.high.values,'l':df.low.values,'c':df.close.values,
                        'spr':np.where(df.spread_points.values>0, df.spread_points.values*point(sym), np.nan),
                        'server':df.server.values}, index=pd.DatetimeIndex(df.utc.values, name='utc'))
    out.to_pickle(p); return out

def daily_21utc(m):
    """Daily bars ending 21:00 UTC. Label = floor(t+3h). Bars with <24 M15 bars (stubs) dropped."""
    lab = (m.index + pd.Timedelta(hours=3)).floor('D')
    g = m.groupby(lab)
    d = pd.DataFrame({'o':g.o.first(),'h':g.h.max(),'l':g.l.min(),'c':g.c.last(),'n':g.c.size(),
                      'first_t':g.apply(lambda x: x.index[0]), 'close_t':lab.unique()+pd.Timedelta(hours=21)}) if False else None
    first_t = pd.Series(m.index, index=m.index).groupby(lab).first()
    d = pd.DataFrame({'o':g.o.first(),'h':g.h.max(),'l':g.l.min(),'c':g.c.last(),'n':g.c.size(),'first_t':first_t})
    d = d[d.n >= 24]
    d['close_t'] = d.index + pd.Timedelta(hours=21)
    pc = d.c.shift(1)
    tr = pd.concat([d.h-d.l,(d.h-pc).abs(),(d.l-pc).abs()],axis=1).max(axis=1)
    d['atr'] = tr.rolling(14).mean()
    return d

def atr_known_at(m, d):
    """For every M15 bar, ATR of the latest daily bar whose close_t <= bar time (no look-ahead)."""
    s = pd.Series(d.atr.values, index=d.close_t.values)
    return s.reindex(m.index, method='ffill').values

def load_vol(sym):
    p = CACHE+sym+'_vol.pkl'
    if os.path.exists(p): return pd.read_pickle(p)
    df = load_raw(sym)
    v = pd.Series(df.real_volume.values.astype(float), index=pd.DatetimeIndex(df.utc.values))
    v.to_pickle(p); return v
