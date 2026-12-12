import numpy as np, pandas as pd, itertools
import search_b17 as B
import search_b11 as S
from families import atr
rows=[]
for fac,K,k in itertools.product(('carry','mom','value','CM','CMV'),(2,),(2,3)):
    sig=B.signals(fac,K); per={}; perc={}
    for c in B.CUR:
        d,pk=B.G[c]; cost,sx,swl,sws,nt,u,ex=pk[False]
        z=np.zeros(len(d)); g={False:(z,0.0,z,z,nt,u,ex),True:pk[True]}
        per[c]=S.runsig(d,g,atr(d),sig[c],k,5)[False]
        # carry-aware swaps: long base earns (r_base - r_quote - 1%)/365 * price per night; short the opposite
        sym,dirn=B.PAIRS[c]; diff=B.carry[c].reindex(d.index).ffill().values/100*dirn  # base-minus-quote in decimal
        swl2=d.c.values*(diff-0.01)/365; sws2=d.c.values*(-diff-0.01)/365
        g2={False:(cost,sx,swl2,sws2,nt,u,ex),True:pk[True]}
        perc[c]=S.runsig(d,g2,atr(d),sig[c],k,5)[False]
    for nm,P in (('gross',per),('net_carry_swaps',perc)):
        a=B.pool(P,2*K); et=pd.to_datetime(a[:,0].astype('int64')); R=a[:,2]
        for p,(lo,hi) in (('D',(B.DS,B.VS)),('V',(B.VS,B.VE))):
            m=(et>=lo)&(et<hi); n,mu,t=S.stats(R[m]); rows.append(dict(fac=fac,K=K,k=k,kind=nm,per=p,n=n,mR=round(mu,3),t=round(t,2)))
print(pd.DataFrame(rows).pivot_table(index=['fac','k','kind'],columns='per',values=['mR','t']).round(3).to_string())
