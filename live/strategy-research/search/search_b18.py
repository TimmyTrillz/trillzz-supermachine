"""Batch 18 (PREREG_BATCH18_FX_CTA_PORTFOLIO, sha d882c897): continuous vol-targeted FX trend/carry portfolio."""
import numpy as np, pandas as pd, itertools
import search_b11 as S
PAIRS={'EUR':('EURUSD',1),'GBP':('GBPUSD',1),'AUD':('AUDUSD',1),'NZD':('NZDUSD',1),'JPY':('USDJPY',-1),'CAD':('USDCAD',-1),'CHF':('USDCHF',-1)}
SPR={'EUR':1.0,'GBP':1.4,'AUD':1.2,'NZD':1.6,'JPY':1.0,'CAD':1.5,'CHF':1.5}
CUR=list(PAIRS); DS,VS,VE=pd.Timestamp('2011-01-01'),pd.Timestamp('2019-01-01'),pd.Timestamp('2025-01-01'); EQ=5000.0
P=pd.DataFrame({c:S.get(PAIRS[c][0])[0].c for c in CUR}).sort_index().ffill().dropna()
P=P[P.index.weekday<5]
val=pd.DataFrame({c:(P[c] if PAIRS[c][1]>0 else 1/P[c]) for c in CUR})        # USD value of 1 unit of c
ret=val.pct_change().fillna(0)
rt=pd.read_csv('/mnt/project-files/strategy-research/data/fred_rates/rates_monthly_2009_2024.csv',parse_dates=['date']).set_index('date')
code={'USD':'US','EUR':'EZ','GBP':'GB','JPY':'JP','AUD':'AU','NZD':'NZ','CAD':'CA','CHF':'CH'}
rate=pd.DataFrame({c:rt[f'IRSTCI01{code[c]}M156N'].fillna(rt[f'IR3TIB01{code[c]}M156N']) for c in code}).ffill()
rate.index=rate.index+pd.DateOffset(months=2)
rate_d=rate.reindex(P.index.union(rate.index)).ffill().reindex(P.index)/100
diff=rate_d[CUR].sub(rate_d['USD'],axis=0)
S1=sum(np.sign(val/val.shift(n)-1) for n in (63,126,252))/3
S2=np.sign(diff)
SIG={'S1_tsmom':S1,'S2_carry':S2,'S3_carry_trend':S2.where(np.sign(S1)==S2,0),'S4_blend':(S1+S2)/2}
vol=ret.rolling(60).std()*np.sqrt(252)
# pip value per base unit in USD-ish terms: cost per unit of USD notional per side
def cost_frac(c,stress):
    p=P[c]; pip=0.01 if c=='JPY' else 0.0001
    spr=SPR[c]*(1.5 if stress else 1)/2+0.3                       # half spread + slippage, in pips, per side
    frac=spr*pip/p                                                 # as a fraction of price = fraction of notional
    comm=7.0/100000*(1/p if PAIRS[c][1]<0 else 1)                  # $7 per 100k base units; per USD notional
    if PAIRS[c][1]>0: comm=7.0/(100000*p)                          # EURUSD: 100k EUR = 100k*p USD
    else: comm=7.0/100000                                          # USDJPY: 100k USD
    return frac+comm
CF={st:pd.DataFrame({c:cost_frac(c,st) for c in CUR}) for st in (False,True)}
unit_usd=pd.DataFrame({c:(1000*P[c] if PAIRS[c][1]>0 else pd.Series(1000.0,index=P.index)) for c in CUR})   # USD notional of 0.01 lot
idx=P.index; tue=pd.Series(idx.weekday==1,index=idx)
first_tue=tue&(pd.Series(idx.to_period('M'),index=idx)!=pd.Series(idx.to_period('M'),index=idx).where(tue).ffill().shift(1).fillna(pd.Period('2000-01','M')))
REB={'weekly':tue.values,'monthly':first_tue.values}
def run(sig,T,reb,stress):
    tgt=(sig*(T/np.sqrt(len(CUR)))/vol*EQ).fillna(0)               # USD notional target, signed
    U=unit_usd.values; tg=np.round(tgt.values/U)*U                # round to 0.01 lot
    held=np.zeros(len(CUR)); pnl=np.zeros(len(idx)); turn=np.zeros(len(idx)); R=ret.values; cf=CF[stress].values
    sw=diff.values; wed=(idx.weekday==2)
    for i in range(1,len(idx)):
        d=held*R[i]                                               # P&L on yesterday's holding
        swp=np.where(held>0,sw[i]-0.01,-sw[i]-0.01)*np.abs(held)/365*(3 if wed[i] else 1)
        pnl[i]=d.sum()+swp.sum()
        if REB[reb][i]:
            t=tg[i]; chg=(np.sign(t)!=np.sign(held))|(t==0)|(np.abs(t-held)>0.25*np.abs(t))
            new=np.where(chg,t,held); tr=np.abs(new-held); pnl[i]-=(tr*cf[i]).sum(); turn[i]=tr.sum(); held=new
    return pd.Series(pnl,index=idx),pd.Series(turn,index=idx)
def st(p):
    n=len(p); mu=p.mean(); sd=p.std()
    return dict(n_days=n,ann_usd=mu*252,sharpe=(mu/sd*np.sqrt(252) if sd>0 else np.nan),t=(mu/sd*np.sqrt(n) if sd>0 else np.nan),
                worst_day=p.min(),maxdd=float((p.cumsum().cummax()-p.cumsum()).max()))
rows=[]; PN={}
for (sn,sig),T,reb in itertools.product(SIG.items(),(0.05,0.08,0.12),('weekly','monthly')):
    r=dict(signal=sn,T=T,reb=reb)
    for stress in (False,True):
        p,tn=run(sig,T,reb,stress); PN[(sn,T,reb,stress)]=p; tag='s' if stress else 'b'
        for per,(a,b) in (('D',(DS,VS)),('V',(VS,VE))):
            m=(p.index>=a)&(p.index<b)
            for k,v in st(p[m]).items(): r[f'{per}_{tag}_{k}']=v
            r[f'{per}_{tag}_turnover_usd_yr']=tn[m].sum()/(m.sum()/252)
    rows.append(r)
L=pd.DataFrame(rows)
from scipy.stats import norm
pv=2*(1-norm.cdf(L.D_b_t.abs())); L['D_p']=pv
o=np.argsort(pv); m=len(pv); thr=0.10*np.arange(1,m+1)/m; kmax=max([i+1 for i in range(m) if pv[o[i]]<=thr[i]],default=0)
L['BH']=False; L.loc[L.index[o[:kmax]],'BH']=True
L['D_pass']=L.BH&(L.D_b_sharpe>=0.7)&(L.D_b_t>=2); L['V_pass']=L.D_pass&(L.V_s_sharpe>0.3)
L.to_csv('LEDGER_BATCH18_FX_CTA.csv',index=False)
import pickle; pickle.dump(PN,open('/tmp/b18_pnl.pkl','wb'))
pd.set_option('display.width',250)
print(L[['signal','T','reb','D_b_sharpe','D_b_t','D_b_ann_usd','D_s_sharpe','V_b_sharpe','V_s_sharpe','V_b_ann_usd','V_b_maxdd','V_b_worst_day','D_b_turnover_usd_yr','D_pass','V_pass']].round(2).to_string())
