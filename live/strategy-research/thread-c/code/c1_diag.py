"""DIAGNOSTIC ONLY (after C1 NO-GO at D stage): not a verdict input."""
import json, numpy as np, pandas as pd
import c1
s=c1.shiller(); s=s[(s.index>='1926-06-01')&(s.index<='2009-12-31')]
ret=s['SP500'].pct_change().values[1:]; dy=(s['Dividend']/s['SP500']).values[1:]/12
fin=s['Long Interest Rate'].values[1:]/100+0.025
print('D mean ann: price',ret.mean()*12,'div',dy.mean()*12,'financing',fin.mean())
idx=s.index[1:]; starts=[i for i,t in enumerate(idx) if t>=pd.Timestamp('1927-01-01') and t<=pd.Timestamp('2007-12-31')]
rows=[]
for S in c1.SIZINGS:
  for T in c1.TARGETS:
    res=[]
    for st in starts:
      r1,m1=c1.sim_monthly(ret+dy,fin,S,T,st)
      if r1!='pass': res.append((r1,m1));continue
      r2,m2=c1.sim_monthly(ret+dy,fin,S,T,st+m1,target=200.0); res.append(('pass2' if r2=='pass' else r2,m1+m2))
    n=len(res); rows.append(dict(S=S,T=T,pass24=sum(r[0]=='pass2' and r[1]<=24 for r in res)/n,breach=sum('breach' in r[0] for r in res)/n))
print('D WITH dividends credited:');print(pd.DataFrame(rows).to_string())
# V descriptive all variants
R=c1.rates_monthly(); us=c1.daily_close('US500').to_frame('US500')
r=R['US'].reindex(pd.date_range('2009-01-01','2025-01-31',freq='D')).ffill().reindex(us.index).ffill()
starts=[i for i in range(22,len(us)) if us.index[i].month!=us.index[i-1].month and us.index[i]<=pd.Timestamp('2022-12-31')]
rows=[]
for S in c1.SIZINGS:
  for T in c1.TARGETS:
    rows.append(dict(S=S,T=T,**c1.summarize(c1.challenge_daily(us,r,S,T,np.array([0.6]),starts))))
V=pd.DataFrame(rows);print('V 2016-2024 US500 (bull market, price-only, financed):');print(V.to_string())
sr=c1.strategy_daily_returns(us,r,'CONST',0.16,np.array([0.6]));print('US500 1x net ann',sr.mean()*252,'vol',sr.std()*252**.5)
V.to_csv(c1.OUT+'/C1_DIAG_V_variants.csv',index=False)
