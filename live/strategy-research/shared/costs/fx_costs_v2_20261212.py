"""Shared FX execution-cost model v2 (Search A, 2026-12-12). Tiers: 'low' | 'base' | 'stress'.
Spread (pips, normal hours) per tier; + additive hour widening from MetaQuotes-Demo M15 2022-24 bar-minimum spreads (rollover,
week open). Replaced by tick-measured p50/p90 (FX_TICK_COSTS_BY_HOUR.csv) when that file exists.
  low    = best raw/ECN level (top measured brokers, six-major average ~0.22 pip) + commission $7 per lot ROUND TRIP (if FundedNext's
           "$7" is per round trip), 0 slippage, +0.5 pip on stop exits.
  base   = mid raw/ECN level (12 measured brokers 0.22-0.94 pip six-major average; base ~0.5) + $7 per lot PER SIDE (FundedNext
           general rules say "charged per side") + 0.1 pip/side slippage, +0.5 pip on stop exits.
  stress = the old project table (EURUSD 1.0 ... ) + $7/side + 0.3 pip/side, +1.0 pip on stop exits (= the cost every lane used so far).
Commission in pips depends on the pair: $14 round trip per lot / pip value per lot in USD.
Swap (v2, Search C request): signed, rate-based, per 21:00 UTC rollover crossed, x3 on Wednesday rollovers. Long base earns
(r_base - r_quote) - markup, short earns (r_quote - r_base) - markup; markup low 0.5%, base 1.0%, stress 2.0%. Rates = FRED/OECD
monthly with a 2-month publication lag (data/fred_rates). Positive return value = cost.
FundedNext's live spreads and swaps are NOT observable without an account; these are proxies, stated as such."""
import os, numpy as np, pandas as pd
H=os.path.dirname(os.path.abspath(__file__))
PAIRS=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP','EURJPY','GBPJPY','AUDJPY','EURAUD','EURCHF','CADJPY','AUDNZD','GBPAUD','GBPCAD','GBPNZD']
SPREAD={'stress':dict(EURUSD=1.0,GBPUSD=1.4,AUDUSD=1.2,NZDUSD=1.6,USDJPY=1.0,USDCAD=1.5,USDCHF=1.5,EURGBP=1.2,EURJPY=1.5,GBPJPY=2.0,AUDJPY=1.5,EURAUD=2.0,EURCHF=1.5,CADJPY=1.8,AUDNZD=2.0,GBPAUD=2.5,GBPCAD=2.5,GBPNZD=3.5),
        'base':dict(EURUSD=0.3,GBPUSD=0.6,AUDUSD=0.5,NZDUSD=0.8,USDJPY=0.4,USDCAD=0.6,USDCHF=0.6,EURGBP=0.6,EURJPY=0.8,GBPJPY=1.2,AUDJPY=0.9,EURAUD=1.0,EURCHF=0.9,CADJPY=1.2,AUDNZD=1.2,GBPAUD=1.4,GBPCAD=1.4,GBPNZD=2.5),
        'low':dict(EURUSD=0.1,GBPUSD=0.3,AUDUSD=0.2,NZDUSD=0.4,USDJPY=0.2,USDCAD=0.3,USDCHF=0.3,EURGBP=0.3,EURJPY=0.5,GBPJPY=0.8,AUDJPY=0.5,EURAUD=0.6,EURCHF=0.5,CADJPY=0.7,AUDNZD=0.7,GBPAUD=0.9,GBPCAD=0.9,GBPNZD=1.6)}
COMM_USD_RT={'low':7.0,'base':14.0,'stress':14.0}          # per standard lot
SLIP_SIDE={'low':0.0,'base':0.1,'stress':0.3}; STOP_EXTRA={'low':0.5,'base':0.5,'stress':1.0}; MARKUP={'low':0.005,'base':0.010,'stress':0.020}
TYP_PX=dict(EURUSD=1.09,GBPUSD=1.26,AUDUSD=0.67,NZDUSD=0.61,USDJPY=140.0,USDCAD=1.35,USDCHF=0.90,EURGBP=0.86,EURJPY=152.0,GBPJPY=177.0,AUDJPY=94.0,
            EURAUD=1.63,EURCHF=0.97,CADJPY=104.0,AUDNZD=1.09,GBPAUD=1.88,GBPCAD=1.70,GBPNZD=2.06)
USD_PER_QUOTE=dict(USD=1.0,JPY=1/140.0,CHF=1/0.90,CAD=1/1.35,GBP=1.26,AUD=0.67,NZD=0.61)
def pip(sym): return 0.01 if sym.endswith('JPY') else 0.0001
def comm_pips(sym,tier='base'):
    pv=100000*pip(sym)*USD_PER_QUOTE[sym[3:]]            # USD per pip per standard lot
    return COMM_USD_RT[tier]/pv
def _tier(stress=False,tier=None): return tier or ('stress' if stress else 'base')
def _widen():
    f=pd.read_csv(os.path.join(H,'FX_SPREAD_FLOOR_BY_HOUR_M15_2022_24.csv')); out={}
    for s,g in f.groupby('symbol'):
        norm=g[g.utc_hour.astype(str).isin([str(h) for h in range(7,17)])].min_spread_median_pips.median()
        for r in g.itertuples(): out[(s,str(r.utc_hour))]=(max(0.0,r.min_spread_median_pips-norm),max(0.0,r.min_spread_p90_pips-norm))
    return out
TICK=os.path.join(H,'FX_TICK_COSTS_BY_HOUR.csv')
if os.path.exists(TICK):
    SOURCE='ticks'; _T={(r.symbol,str(r.utc_hour)):(r.spread_p50_pips,r.spread_p90_pips,r.slip_side_pips) for r in pd.read_csv(TICK).itertuples()}
else: SOURCE='fallback'; _T=None
WID=_widen()
def _key(ts):
    ts=pd.Timestamp(ts); wo=(ts.weekday()==6) or (ts.weekday()==0 and ts.hour<1)
    return 'week_open' if wo else str(ts.hour)
def spread_pips(sym, ts, q='p50', tier='base'):
    k=(sym,_key(ts))
    if _T is not None and k in _T:
        v=_T[k][0] if q=='p50' else _T[k][1]; return v*(1.5 if tier=='stress' else 1.0)
    w=WID.get(k,(0.0,0.0)); return SPREAD[tier].get(sym,2.5)+(w[0] if q=='p50' else w[1])
_RATES=None
def _rates():
    global _RATES
    if _RATES is None:
        rt=pd.read_csv(os.environ.get('FX_RATES_CSV','/mnt/project-files/strategy-research/data/fred_rates/rates_monthly_2009_2024.csv'),parse_dates=['date']).set_index('date')
        code={'USD':'US','EUR':'EZ','GBP':'GB','JPY':'JP','AUD':'AU','NZD':'NZ','CAD':'CA','CHF':'CH'}
        r=pd.DataFrame({c:rt[f'IRSTCI01{code[c]}M156N'].fillna(rt[f'IR3TIB01{code[c]}M156N']) for c in code}).ffill()/100
        r.index=r.index+pd.DateOffset(months=2); _RATES=r
    return _RATES
def rollovers(entry, exit):
    """21:00 UTC rollovers crossed in (entry, exit]; Wednesday rollovers count 3. Returns weighted night count."""
    e=pd.Timestamp(entry); x=pd.Timestamp(exit)
    if x<=e: return 0
    days=pd.date_range((e-pd.Timedelta(hours=21)).normalize()+pd.Timedelta(days=1),(x-pd.Timedelta(hours=21)).normalize(),freq='D')
    ro=[d for d in days if d.weekday()<5]          # weekday rollovers only (weekend carried by Wednesday triple)
    return sum(3 if d.weekday()==2 else 1 for d in ro)
def swap_pips(sym, entry, exit, side, tier='base', price=None):
    n=rollovers(entry,exit)
    if n==0 or side is None or side==0: return 0.0
    r=_rates(); d=r[r.index<=pd.Timestamp(entry)]; row=(d.iloc[-1] if len(d) else r.iloc[0])
    diff=row[sym[:3]]-row[sym[3:]]; earn=(diff if side>0 else -diff)-MARKUP[tier]
    px=price or TYP_PX.get(sym,1.0)
    return -earn*px/365/pip(sym)*n          # positive = cost
def round_trip_pips(sym, entry_ts, exit_ts, stress=False, stop_exit=False, tier=None, side=None, price=None):
    t=_tier(stress,tier); q='p90' if t=='stress' else 'p50'
    sp=0.5*spread_pips(sym,entry_ts,q,t)+0.5*spread_pips(sym,exit_ts,q,t)
    sl=SLIP_SIDE[t]
    if _T is not None and (sym,_key(entry_ts)) in _T and not pd.isna(_T[(sym,_key(entry_ts))][2]): sl=_T[(sym,_key(entry_ts))][2]*(1.5 if t=='stress' else 1.0)
    return sp+comm_pips(sym,t)+2*sl+(STOP_EXTRA[t] if stop_exit else 0.0)+swap_pips(sym,entry_ts,exit_ts,side,t,price)
def reprice(ledger, stress=False, tier=None):
    """ledger needs: sym, entry, exit, R, stop_pips, cost_pips_charged (incl. any swap the lane charged); optional side (+1/-1;
    without it swap is NOT charged and swap_charged=False is reported), stop_exit, price. R := R + (charged - shared)/stop_pips."""
    t=ledger.copy(); tier=_tier(stress,tier)
    se=t['stop_exit'] if 'stop_exit' in t else pd.Series(False,index=t.index)
    sd=t['side'] if 'side' in t else pd.Series([None]*len(t),index=t.index)
    px=t['price'] if 'price' in t else pd.Series([None]*len(t),index=t.index)
    c=np.array([round_trip_pips(r.sym,r.entry,r.exit,stop_exit=bool(s),tier=tier,side=d,price=p) for r,s,d,p in zip(t.itertuples(),se,sd,px)])
    t['R_lane']=t.R; t['R']=t.R+(t.cost_pips_charged-c)/t.stop_pips; t['cost_pips_shared']=c; t['cost_tier']=tier
    t['cost_source']=SOURCE; t['swap_charged']='side' in t; return t
