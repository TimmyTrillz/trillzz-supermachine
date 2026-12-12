"""Rebuild lane-A/B near-miss trade lists WITH symbol, side and MAE (from daily bars), for challenge_sim v3. No crypto (owner rule)."""
import numpy as np, pandas as pd, sys, pickle
import search_b11 as S, search_b8 as B, search_b9 as B9
from families import atr
from simtrail_mod import simtrail
US=B.US
def with_mae(sym,d,A,k,arr,sig):
    out=[]; idx=d.index; lo=d.l.values; hi=d.h.values; o=d.o.values; Av=A.values; sg=np.asarray(sig,float)
    pos={t:i for i,t in enumerate(idx.values.astype('datetime64[ns]').astype('int64'))}
    for e,x,R in arr:
        i=pos[int(e)]; j=pos[int(x)]; side=int(np.sign(sg[i-1])); sd=k*Av[i-1]; ent=o[i]
        worst=(lo[i:j+1].min()-ent) if side>0 else (ent-hi[i:j+1].max())
        out.append((pd.Timestamp(int(e)),pd.Timestamp(int(x)),R,min(0.0,worst/sd),sym,side))
    return out
def trail(d,pk,A,sig,k,m):
    o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']; stopd=np.nan_to_num((k*A).values); trd=np.nan_to_num((m*A).values)
    sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64); di=d.index.values.astype('datetime64[ns]').astype('int64')
    cost,sx,swl,sws,nt,u,extra=pk[False]; feas=((stopd+cost+sx)*u<=S.BUD)&(stopd>0)&((S.BUD/np.maximum(stopd,1e-9))*c<=2500)
    tr=simtrail(o,h,l,c,sg,stopd,trd,250,cost,sx,swl,sws,nt,feas)
    return np.column_stack([di[tr[:,0].astype(int)],di[tr[:,1].astype(int)],tr[:,3]]) if len(tr) else np.zeros((0,3))
def pool(rows,mx):
    rows=sorted(rows,key=lambda z:(z[0],z[4])); busy={}; acc=[]
    for r in rows:
        busy={k:v for k,v in busy.items() if v>=r[0]}
        if r[4] in busy or len(busy)>=mx: continue
        busy[r[4]]=r[1]; acc.append(r)
    return pd.DataFrame(acc,columns=['entry','exit','R','mae','sym','side'])
G={s:S.get(s) for s in US}; cand={}
def add(name,rows,vs):
    for mx in (2,5): cand[f'{name}|max{mx}']=(pool(rows,mx),vs)
for N in (100,200):
    rows=[]
    for s in US:
        d,pk=G[s]; A=atr(d); c=d.c; sig=(c>c.rolling(N).max().shift(1)).astype(int); rows+=with_mae(s,d,A,3,S.runsig(d,pk,A,sig,3,20)[False],sig)
    add(f'A US13 long breakout N{N} 20d',rows,'2022-01-01')
rows=[]
for s in US:
    d,pk=G[s]; A=atr(d); c=d.c; sig=(np.sign(c.pct_change(120,fill_method=None))*(d.index.weekday==0)).fillna(0).clip(lower=0)
    rows+=with_mae(s,d,A,3,S.runsig(d,pk,A,sig,3,20)[False],sig)
add('A US13 weekly momentum N120',rows,'2022-01-01')
rows=[]
for s in US:
    d,pk=G[s]; A=atr(d); c=d.c; sig=(c>c.rolling(100).max().shift(1)).astype(int); rows+=with_mae(s,d,A,3,trail(d,pk,A,sig,3,3),sig)
add('A US13 long breakout N100 trail',rows,'2022-01-01')
rows=[]
for s in US: B.DATA[s]=B9.load(s)
for s in US:
    d=B.DATA[s]; A=atr(d); C={st:B.costs(s,d,st) for st in (False,True)}; gap=(d.o-d.c.shift(1)); vm=d.v.rolling(50).median().shift(1)
    sig=(np.sign(gap)*((gap.abs()>1.5*A.shift(1))&(d.v>3*vm))).fillna(0)
    rows+=with_mae(s,d,A,2,B.run_sig(s,d,A,sig,2,0,10,C)[False],sig)
add('B PEAD gap follow 10d',rows,'2022-01-01')
c2=pd.read_csv('/mnt/project-files/strategy-research/thread-c/results/C2_DRYRUN_US13_SELECTION_SET_portfolio_trades.csv')
c2=c2.assign(entry=pd.to_datetime(c2.entry),exit=pd.to_datetime(c2.exit),mae=np.nan,side=np.nan)[['entry','exit','R','mae','sym','side']]
cand['C C2 portfolio (dry run, 2 of 3 parts)|as-built']=(c2,'2022-01-01')
pickle.dump(cand,open('/tmp/nearmiss_cand_v3.pkl','wb'))
for k,(t,vs) in cand.items(): print(k,len(t),'mae min',round(t.mae.min(),2) if t.mae.notna().any() else 'n/a','mean mae',round(t.mae.mean(),2) if t.mae.notna().any() else 'n/a')
# NOTE: after build, MAE is capped: a stopped trade's worst point = min(R,-1) (later lows on the exit bar happen after the
# exit); mae = min(mae, R, 0). Applied in the run that produced NEARMISS_CHALLENGE_SCORES_V3.csv.
