import numpy as np, pandas as pd, sys
sys.path.insert(0,'/mnt/project-files/strategy-research/shared')
import challenge_sim as CS
import search_b11 as S, search_b8 as B, search_b9 as B9
from families import atr
def portfolio(lists,maxopen=2):
    ev=sorted(((e,s,x,r) for s,a in lists.items() for e,x,r in a),key=lambda z:(z[0],z[1])); busy={}; acc=[]
    for e,s,x,r in ev:
        busy={k:v for k,v in busy.items() if v>=e}
        if s in busy or len(busy)>=maxopen: continue
        busy[s]=x; acc.append((e,x,r))
    return acc
from simtrail_mod import simtrail
US=B.US; CR=S.CLS['CRYPTO4']
def trail(d,pk,A,sig,k,m,st=False):
    o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']; stopd=np.nan_to_num((k*A).values); trd=np.nan_to_num((m*A).values)
    sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64); di=d.index.values.astype('datetime64[ns]').astype('int64')
    cost,sx,swl,sws,nt,u,extra=pk[st]; feas=((stopd+cost+sx)*u<=S.BUD)&(stopd>0)
    if extra=='stk': feas&=(S.BUD/np.maximum(stopd,1e-9))*c<=2500
    elif isinstance(extra,float): feas&=c*0.01<=extra
    tr=simtrail(o,h,l,c,sg,stopd,trd,250,cost,sx,swl,sws,nt,feas)
    return np.column_stack([di[tr[:,0].astype(int)],di[tr[:,1].astype(int)],tr[:,3]]) if len(tr) else np.zeros((0,3))
G={s:S.get(s) for s in US+CR}
cand={}
def add(name,per,vs):
    for mx in (2,5):
        acc=portfolio(per,maxopen=mx); cand[f'{name}|max{mx}']=(pd.DataFrame([(pd.Timestamp(int(e)),pd.Timestamp(int(x)),R) for e,x,R in acc],columns=['entry','exit','R']),vs)
for N in (100,200):
    per={}
    for s in US:
        d,pk=G[s]; A=atr(d); c=d.c; sig=(c>c.rolling(N).max().shift(1)).astype(int); per[s]=S.runsig(d,pk,A,sig,3,20)[False]
    add(f'A US13 long breakout N{N} 20d',per,'2022-01-01')
per={}
for s in US:
    d,pk=G[s]; A=atr(d); c=d.c; per[s]=S.runsig(d,pk,A,(np.sign(c.pct_change(120,fill_method=None))*(d.index.weekday==0)).fillna(0).clip(lower=0),3,20)[False]
add('A US13 weekly momentum N120',per,'2022-01-01')
for nm,mem in (('US13',US),('CRYPTO4',CR)):
    per={}
    for s in mem:
        d,pk=G[s]; A=atr(d); c=d.c; per[s]=trail(d,pk,A,(c>c.rolling(100).max().shift(1)).astype(int),3,3)
    add(f'A {nm} long breakout N100 trail',per,'2022-01-01' if nm=='US13' else '2020-01-01')
# B PEAD (batch 9 rule)
per={}
for s in US:
    d=B9.load(s); B.DATA[s]=d
for s in US:
    d=B.DATA[s]; A=atr(d); C={st:B.costs(s,d,st) for st in (False,True)}; gap=(d.o-d.c.shift(1)); vm=d.v.rolling(50).median().shift(1)
    ev=(gap.abs()>1.5*A.shift(1))&(d.v>3*vm); sig=(np.sign(gap)*ev).fillna(0)
    per[s]=B.run_sig(s,d,A,sig,2,0,10,C)[False]
add('B PEAD gap follow 10d',per,'2022-01-01')
rows=[]
for name,(t,vs) in cand.items():
    t=t[t.entry<'2025-01-01']
    for per_,tt in (('V',t[t.entry>=vs]),('all',t)):
        if len(tt)<10: continue
        for risk,hz in ((25,365),(37.5,365),(25,1095),(37.5,1095)):
            rp=CS.replay(tt,risk,horizon=hz) if (tt.entry.max()-tt.entry.min()).days>hz+60 else pd.DataFrame({'result':[]}); bs=CS.bootstrap(tt,risk,horizon=hz,n=1500)
            rows.append(dict(cand=name,period=per_,n=len(tt),tr_per_yr=round(len(tt)/max((tt.entry.max()-tt.entry.min()).days/365,0.5),1),mR=round(tt.R.mean(),3),risk=risk,horizon=hz,
                replay_n=len(rp),replay_pass=round(float(rp.result.eq('PASS').mean()),2) if len(rp) else np.nan,replay_breach=round(float(rp.result.str.contains('breach').mean()),2) if len(rp) else np.nan,
                boot_pass=round(bs['pass_'],2),boot_breach=round(bs['breach'],2),boot_unfinished=round(bs['unfinished'],2)))
R=pd.DataFrame(rows); R.to_csv('/mnt/project-files/strategy-research/shared/NEARMISS_CHALLENGE_SCORES.csv',index=False)
pd.set_option('display.width',250); print(R.sort_values(['period','horizon','boot_pass'],ascending=[False,True,False]).to_string())
