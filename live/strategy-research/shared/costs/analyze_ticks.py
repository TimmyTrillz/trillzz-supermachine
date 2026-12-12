"""Build FX_TICK_COSTS_BY_HOUR.csv from TRZ_TICKS exports (forward ticks only, >= 2026-12-14).
Spread sampled on a 1-second grid (last tick), by UTC hour (+ 'week_open'). Slippage proxy for a market order with latency L:
adverse mid move from decision t to t+L (L=500 ms), mean of max(0, adverse) over random decision times, in pips per side.
Usage: python analyze_ticks.py <dir with SYMBOL_*.csv> [--latency-ms 500]"""
import sys, glob, os, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/search'); from core import to_utc
src=sys.argv[1]; L=int(sys.argv[sys.argv.index('--latency-ms')+1]) if '--latency-ms' in sys.argv else 500
rows=[]
for f in sorted(glob.glob(os.path.join(src,'*.csv'))):
    s=os.path.basename(f).split('_')[0]; pip=0.01 if 'JPY' in s else 0.0001
    d=pd.read_csv(f); st=pd.to_datetime(d.time_msc_server,unit='ms')
    assert st.min()>=pd.Timestamp('2026-12-14'), 'holdout tick found'
    t=pd.DatetimeIndex(to_utc(st.reset_index(drop=True)).values); d.index=t; d=d[~d.index.duplicated(keep='last')].sort_index()
    d['mid']=(d.bid+d.ask)/2; d['spr']=(d.ask-d.bid)/pip
    g=d[['spr','mid']].resample('1s').last().ffill().dropna()
    fut=d['mid'].reindex(g.index+pd.Timedelta(milliseconds=L),method='ffill').values
    mv=np.abs(fut-g.mid.values)/pip; g['slip']=mv/2   # direction random: E[max(0,adverse)] ~ E|move|/2
    wo=(g.index.weekday==6)|((g.index.weekday==0)&(g.index.hour<1)); g['k']=np.where(wo,'week_open',g.index.hour.astype(str))
    for k,x in g.groupby('k'):
        rows.append(dict(symbol=s,utc_hour=k,n_seconds=len(x),spread_p50_pips=x.spr.median(),spread_p90_pips=x.spr.quantile(.9),
                         spread_p99_pips=x.spr.quantile(.99),slip_side_pips=x.slip.mean(),latency_ms=L,first=str(x.index.min()),last=str(x.index.max())))
out=pd.DataFrame(rows); out.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)),'FX_TICK_COSTS_BY_HOUR.csv'),index=False); print(out.round(2).to_string())
