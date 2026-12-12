"""V4 (TB-EXEC-003 V3-02): add TIMED floating observations to the v3 near-miss trade lists.
For each trade entered at the open of daily bar i and exited on bar j, one observation per bar k in i..j-1:
  floating R = adverse extreme of bar k vs entry price / stop distance (k_stop*ATR[i-1]), stamped at bar k date + 12h
  (inside that server day, after entry, before exit). The exit bar's pre-exit excursion is NOT observable from daily
  bars; it is covered by realised R and by the lifetime-MAE stress bound. Spread is not in floating R (small; noted).
Lifetime MAE kept (capped: min(mae,R,0), stopped trade worst = min(R,-1)) for the stress bound only. No crypto."""
import numpy as np, pandas as pd, pickle, sys
import search_b11 as S, search_b8 as B, search_b9 as B9
from families import atr
cand=pickle.load(open('/tmp/nearmiss_cand_v3.pkl','rb'))
G={s:S.get(s)[0] for s in B.US}; P={s:B9.load(s) for s in B.US}
def obs_for(t,src,k):
    out=[];bad=0
    for r in t.itertuples():
        d=src[r.sym]; idx=d.index; i=idx.get_indexer([r.entry])[0]; j=idx.get_indexer([r.exit])[0]
        if i<1 or j<i: out.append([]); bad+=1; continue
        A=atr(d).values; sd=k*A[i-1]; ent=d.o.values[i]; ob=[]
        for q in range(i,j):
            w=(d.l.values[q]-ent) if r.side>0 else (ent-d.h.values[q])
            ob.append((idx[q]+pd.Timedelta(hours=12),max(-1.0,min(0.0,w/sd))))
        out.append(ob)
    return out,bad
new={}
for name,(t,vs) in cand.items():
    t=t.copy()
    if t.mae.notna().any():
        stop=t.R<=-0.9; t['mae']=np.minimum(np.minimum(t.mae,t.R),0.0); t.loc[stop,'mae']=np.minimum(t.loc[stop,'mae'].clip(lower=None),np.minimum(t.loc[stop,'R'],-1))
        src=P if name.startswith('B ') else G; k=2 if name.startswith('B ') else 3
        t['obs'],bad=obs_for(t,src,k)
    else: t['obs']=[[] for _ in range(len(t))]; bad=0
    new[name]=(t,vs)
    n=sum(len(o) for o in t.obs); w=min([v for o in t.obs for _,v in o],default=np.nan)
    print(f'{name}: {len(t)} trades, {n} obs, worst obs {w:.2f}, unmatched {bad}')
pickle.dump(new,open('/tmp/nearmiss_cand_v4.pkl','wb'))
