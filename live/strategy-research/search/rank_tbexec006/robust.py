import sys, numpy as np, pandas as pd
sys.argv=['x']; exec(open('rank.py').read().split('rows=[]')[0])
out=[]
for k,t in CAND.items():
    t=t.dropna(subset=['R']); V=t[(t.entry>='2018')&(t.entry<'2025')].copy(); V['d']=V.entry.dt.normalize()
    g=V.groupby('d').R.sum(); top=g.sort_values(ascending=False).head(5).index
    w=V.groupby(V.entry.dt.to_period('W')).R.sum()
    out.append(dict(candidate=k,V_sumR=V.R.sum(),V_dates=len(g),date_t=g.mean()/g.std()*np.sqrt(len(g)),sumR_without_top5_dates=V[~V.d.isin(top)].R.sum(),
                    weekly_t=w.mean()/w.std()*np.sqrt(len(w)),top5_share=g.loc[top].sum()/V.R.sum()))
R=pd.DataFrame(out).round(3); R.to_csv('ROBUST_DATE_CLUSTER_TBEXEC006.csv',index=False); print(R.to_string())
