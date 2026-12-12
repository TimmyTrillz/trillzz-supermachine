"""Shared FX execution-cost model for all lanes (Search A, 2026-12-12).
cost_pips(sym, ts_utc) = full round-trip-side cost in pips for ONE fill at time ts: half spread is NOT used; we charge the
full spread once per round trip at entry (bid/ask crossing) via round_trip_pips(). Sources, in priority order:
  1. FX_TICK_COSTS_BY_HOUR.csv  (measured from MetaQuotes-Demo forward ticks >= 2026-12-14 by analyze_ticks.py)
  2. fallback: project table (trillzz-costs) spread x hour multiplier from the 2022-24 M15 bar-minimum spreads
     (additive: + hour median minus normal-hours 07-16 UTC median, >= 0). Rollover 21-22 UTC and week open are wide.
Commission: FundedNext Stellar Lite $7 per side per lot (fundednext.com general rules) -> 1.4 pips round trip on USD-quote pairs.
Slippage: measured (tick table) or 0.3 pip/side base, 0.5 stress; stop exits +1.0 pip extra (project table).
FundedNext's own live spreads are NOT observable without an account; MetaQuotes-Demo (also a raw-spread feed) is a proxy."""
import os, numpy as np, pandas as pd
H=os.path.dirname(os.path.abspath(__file__))
BASE_SPREAD={'EURUSD':1.0,'GBPUSD':1.4,'AUDUSD':1.2,'NZDUSD':1.6,'USDJPY':1.0,'USDCAD':1.5,'USDCHF':1.5,'EURGBP':1.2,
             'EURJPY':1.5,'GBPJPY':2.0,'AUDJPY':1.5,'EURAUD':2.0,'EURCHF':1.5,'CADJPY':1.8,'AUDNZD':2.0,'GBPAUD':2.5,'GBPCAD':2.5,'GBPNZD':3.5}
COMM_RT_PIPS=1.4; SLIP_SIDE={False:0.3,True:0.5}; STOP_EXTRA=1.0
def _load():
    t=os.path.join(H,'FX_TICK_COSTS_BY_HOUR.csv')
    if os.path.exists(t):
        d=pd.read_csv(t); return 'ticks',{(r.symbol,str(r.utc_hour)):(r.spread_p50_pips,r.spread_p90_pips,r.slip_side_pips) for r in d.itertuples()}
    f=pd.read_csv(os.path.join(H,'FX_SPREAD_FLOOR_BY_HOUR_M15_2022_24.csv')); out={}
    for s,g in f.groupby('symbol'):
        norm=g[g.utc_hour.astype(str).isin([str(h) for h in range(7,17)])].min_spread_median_pips.median()
        for r in g.itertuples():
            ex=max(0.0,r.min_spread_median_pips-norm); ex90=max(0.0,r.min_spread_p90_pips-norm)   # widening vs normal hours
            sp=BASE_SPREAD.get(s,2.0)+ex
            out[(s,str(r.utc_hour))]=(sp,max(sp*1.5,BASE_SPREAD.get(s,2.0)+ex90),None)
    return 'fallback',out
SOURCE,TAB=_load()
def _key(ts):
    ts=pd.Timestamp(ts); wo=(ts.weekday()==6) or (ts.weekday()==0 and ts.hour<1)
    return 'week_open' if wo else str(ts.hour)
def spread_pips(sym, ts, q='p50'):
    v=TAB.get((sym,_key(ts)))
    if v is None: return BASE_SPREAD.get(sym,2.0)*(1.5 if q=='p90' else 1.0)
    return v[0] if q=='p50' else v[1]
def round_trip_pips(sym, entry_ts, exit_ts, stress=False, stop_exit=False):
    """Spread paid once (entry crossing; exit side assumed at the exit time's spread/2 + entry's spread/2), commission, slippage both sides."""
    q='p90' if stress else 'p50'
    sp=0.5*spread_pips(sym,entry_ts,q)+0.5*spread_pips(sym,exit_ts,q)
    v=TAB.get((sym,_key(entry_ts))); sl=v[2] if (v is not None and v[2] is not None and not pd.isna(v[2])) else SLIP_SIDE[stress]
    return sp+COMM_RT_PIPS+2*sl+(STOP_EXTRA if stop_exit else 0.0)
def reprice(ledger, stress=False):
    """ledger needs: sym, entry, exit, R, stop_pips, cost_pips_charged (what the lane's engine already deducted), optional stop_exit.
    Returns a copy with R replaced by R + (charged - shared cost)/stop_pips and columns cost_pips_shared, cost_source."""
    t=ledger.copy(); se=t['stop_exit'] if 'stop_exit' in t else pd.Series(False,index=t.index)
    c=np.array([round_trip_pips(r.sym,r.entry,r.exit,stress,bool(s)) for r,s in zip(t.itertuples(),se)])
    t['R_lane']=t.R; t['R']=t.R+(t.cost_pips_charged-c)/t.stop_pips; t['cost_pips_shared']=c; t['cost_source']=SOURCE; return t
