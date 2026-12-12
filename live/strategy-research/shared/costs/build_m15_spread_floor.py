"""Interim FX spread table by UTC hour from MetaQuotes-Demo M15 bars 2022-2024 (pre-holdout only).
spread_points in these exports is the bar's MINIMUM spread, so every figure here is a LOWER BOUND on the spread actually paid.
Output pips (1 pip = 0.0001, JPY pairs 0.01). Replaced by tick-measured tables once forward ticks (>= 2026-12-14) exist."""
import glob, numpy as np, pandas as pd, sys
sys.path.insert(0,'/mnt/project-files/strategy-research/search'); from core import to_utc
D='/mnt/user-data/uploads/trillzz-shared/data/'
FX=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP','AUDJPY','AUDNZD','CADJPY','EURAUD','EURCHF','EURJPY','GBPAUD','GBPCAD','GBPJPY','GBPNZD']
rows=[]
for s in FX:
    fs=[f for y in (2022,2023,2024) for f in glob.glob(D+f'mt5_hist_copy*_20261212/{s}_M15_{y}.csv')]
    if not fs: print('missing',s); continue
    df=pd.concat([pd.read_csv(f) for f in fs]); df.columns=[c.strip().lower() for c in df.columns]
    st=pd.to_datetime(df.server_time.astype(str).str.replace('-','.'),format='%Y.%m.%d %H:%M',errors='coerce'); df=df.assign(st=st).dropna(subset=['st'])
    t=pd.DatetimeIndex(to_utc(df.st.reset_index(drop=True)).values)
    digits_pt=0.001 if 'JPY' in s else 0.00001; pip=0.01 if 'JPY' in s else 0.0001
    sp=df.spread_points.values*digits_pt/pip
    g=pd.DataFrame({'h':t.hour,'wd':t.weekday,'sp':sp})
    g['week_open']=(g.wd==6)|((g.wd==0)&(g.h<1))
    for (h),x in g[~g.week_open].groupby('h'):
        rows.append(dict(symbol=s,utc_hour=h,n_bars=len(x),min_spread_median_pips=x.sp.median(),min_spread_p90_pips=x.sp.quantile(0.9),min_spread_mean_pips=x.sp.mean()))
    x=g[g.week_open]; rows.append(dict(symbol=s,utc_hour='week_open',n_bars=len(x),min_spread_median_pips=x.sp.median(),min_spread_p90_pips=x.sp.quantile(0.9),min_spread_mean_pips=x.sp.mean()))
T=pd.DataFrame(rows); T.to_csv('/mnt/project-files/strategy-research/shared/costs/FX_SPREAD_FLOOR_BY_HOUR_M15_2022_24.csv',index=False)
p=T[T.utc_hour!='week_open'].pivot(index='symbol',columns='utc_hour',values='min_spread_median_pips').round(1)
pd.set_option('display.width',250); print(p.to_string())
print(T[T.utc_hour=='week_open'][['symbol','min_spread_median_pips','min_spread_p90_pips']].round(1).to_string())
