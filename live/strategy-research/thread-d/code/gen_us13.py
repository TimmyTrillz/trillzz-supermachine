"""Thread D: regenerate frozen US13 component streams with lane A's own code (via thread C's c2 helpers).
K2 PEAD g1.5 v3 T10 k3, K3 T2 long N100 T20 k3, K3b N200, CTL long-every-Monday T20 k3. Base + stress."""
import sys, pandas as pd, numpy as np
sys.path.insert(0,'/mnt/project-files/strategy-research/thread-c/code')
import c2
from families import atr
SRC='/mnt/project-files/strategy-research/data/mt5_newsymbols'; OUT='/mnt/project-files/strategy-research/thread-d/components'
US13=['AAPL','MSFT','NVDA','AMZN','GOOG','META','TSLA','AMD','NFLX','INTC','NKE','KO','BABA']
rows=[]
for s in US13:
    d=c2.load(SRC,s); pk=c2.pack(s,d); A=atr(d); c=d.c
    sigs={'K3_BRK100':((c>c.rolling(100).max().shift(1)).astype(int),3,20),
          'K3_BRK200':((c>c.rolling(200).max().shift(1)).astype(int),3,20),
          'CTL_MON':(pd.Series((d.index.weekday==0).astype(int),index=d.index),3,20)}
    gap=d.o-c.shift(1); vm=d.v.rolling(50).median().shift(1); ev=(gap.abs()>1.5*A.shift(1))&(d.v>3*vm)
    sigs['K2_PEAD']=((np.sign(gap)*ev).fillna(0),3,10)
    for name,(sg,k,T) in sigs.items():
        r=c2.A11.runsig(d,pk,A,sg,k,T)
        for st in (False,True):
            for e,x,R in r[st]: rows.append((name,'stress' if st else 'base',s,pd.Timestamp(int(e)),pd.Timestamp(int(x)),R))
    print(s,flush=True)
L=pd.DataFrame(rows,columns=['comp','cost','sym','entry','exit','R'])
L.to_csv(f'{OUT}/US13_components.csv',index=False)
print(L.groupby(['comp','cost',L.entry.dt.year>=2022]).R.agg(['size','mean']).round(3))
