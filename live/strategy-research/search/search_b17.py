import numpy as np, pandas as pd, itertools, json
import search_b11 as S
from families import atr
PAIRS={'EUR':('EURUSD',1),'GBP':('GBPUSD',1),'AUD':('AUDUSD',1),'NZD':('NZDUSD',1),'JPY':('USDJPY',-1),'CAD':('USDCAD',-1),'CHF':('USDCHF',-1)}
CUR=list(PAIRS); DS,VS,VE=pd.Timestamp('2011-01-01'),pd.Timestamp('2019-01-01'),pd.Timestamp('2025-01-01')
G={c:S.get(PAIRS[c][0]) for c in CUR}
# currency value vs USD (price of 1 unit c in USD)
px=pd.DataFrame({c:(G[c][0].c if PAIRS[c][1]>0 else 1/G[c][0].c) for c in CUR}).sort_index().ffill()
mondays=px.index[px.index.weekday==0]
rt=pd.read_csv('/mnt/project-files/strategy-research/data/fred_rates/rates_monthly_2009_2024.csv',parse_dates=['date']).set_index('date')
code={'USD':'US','EUR':'EZ','GBP':'GB','JPY':'JP','AUD':'AU','NZD':'NZ','CAD':'CA','CHF':'CH'}
rate=pd.DataFrame({c:rt[f'IRSTCI01{code[c]}M156N'].fillna(rt[f'IR3TIB01{code[c]}M156N']) for c in code}).ffill()
rate.index=rate.index+pd.DateOffset(months=2)   # 2-month publication lag: month m usable from m+2 start
rate_d=rate.reindex(px.index.union(rate.index)).ffill().reindex(px.index)
carry=rate_d[CUR].sub(rate_d['USD'],axis=0)
mom=px.shift(21)/px.shift(252)-1
val=-(px/px.shift(756)-1)
def z(df): return df.sub(df.mean(axis=1),axis=0).div(df.std(axis=1),axis=0)
F={'carry':z(carry),'mom':z(mom),'value':z(val)}
F['CM']=(F['carry']+F['mom'])/2; F['CMV']=(F['carry']+F['mom']+F['value'])/3
def signals(fac,K):
    sc=F[fac].reindex(mondays).dropna(how='any')
    sig={c:pd.Series(0,index=G[c][0].index) for c in CUR}
    for dt,row in sc.iterrows():
        r=row.sort_values()
        for c in r.index[-K:]: 
            if dt in sig[c].index: sig[c].at[dt]=PAIRS[c][1]
        for c in r.index[:K]:
            if dt in sig[c].index: sig[c].at[dt]=-PAIRS[c][1]
    return sig
def pool(lists,mx):
    ev=sorted(((e,s,x,R) for s,a in lists.items() for e,x,R in a),key=lambda z:(z[0],z[1])); busy={}; acc=[]
    for e,s,x,R in ev:
        busy={k:v for k,v in busy.items() if v>=e}
        if s in busy or len(busy)>=mx: continue
        busy[s]=x; acc.append((e,x,R))
    return np.array(acc) if acc else np.zeros((0,3))
rows=[]; TR={}
for fac,K,k in itertools.product(('carry','mom','value','CM','CMV'),(1,2,3),(2,3)):
    sig=signals(fac,K); r=dict(fac=fac,K=K,k=k)
    for st,tag in ((False,'b'),(True,'s')):
        per={c:S.runsig(G[c][0],G[c][1],atr(G[c][0]),sig[c],k,5)[st] for c in CUR}
        a=pool(per,2*K); TR[(fac,K,k,st)]=a
        et=pd.to_datetime(a[:,0].astype('int64')) if len(a) else pd.DatetimeIndex([]); R=a[:,2] if len(a) else np.zeros(0)
        for p,(lo,hi) in (('D',(DS,VS)),('V',(VS,VE))):
            m=(et>=lo)&(et<hi); n,mu,t=S.stats(R[m]); r.update({f'{p}_{tag}_n':n,f'{p}_{tag}_mR':mu,f'{p}_{tag}_t':t})
            if tag=='b' and p=='V' and n: r['V_pos_years']=int((pd.Series(R[m]).groupby(et[m].year).sum()>0).sum())
    rows.append(r)
L=pd.DataFrame(rows); L.to_csv('/mnt/project-files/strategy-research/search/LEDGER_BATCH17_FX_XS.csv',index=False)
pd.set_option('display.width',250); print(L.round(3).to_string())
import pickle; pickle.dump(TR,open('/tmp/b17_trades.pkl','wb'))
