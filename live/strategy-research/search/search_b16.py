"""Batch 16: frozen crypto long breakout+trail on out-of-universe coins (prereg sha 20455681)."""
import numpy as np, pandas as pd, sys, os, glob
sys.path.insert(0,'/mnt/project-files/strategy-research/shared')
import challenge_sim as CS
from families import atr
from simtrail_mod import simtrail
import search_b11 as S
BUDS=(25.0,37.5); CAP=1250.0; END=pd.Timestamp('2025-01-01')
def load(f):
    d=pd.read_csv(f); d['date']=pd.to_datetime(d.date); d=d.set_index('date').sort_index(); d=d[d.index<END]
    d=d.rename(columns={'open':'o','high':'h','low':'l','close':'c','volume':'v'}); return d[(d.c>0)&(d.h>=d.l)]
def run(d,sig,bud,stress):
    o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']; A=atr(d).values; stopd=np.nan_to_num(3*A); trd=stopd.copy()
    m=2.0 if stress else 1.0; cost=c*(0.0015*m+2*0.0004); sx=float(np.nanmedian(c))*0.0010*m
    swl=-c*0.25/365*(1.5 if stress else 1); nt=np.ones(len(c))
    # fractional units: R is size-free; feasibility = notional at risk-size <= cap
    feas=(stopd>0)&((bud/np.maximum(stopd+cost,1e-12))*c<=CAP)
    sg=np.nan_to_num(np.asarray(sig,float)).astype(np.int64); di=d.index.values.astype('datetime64[ns]').astype('int64')
    tr=simtrail(o,h,l,c,sg,stopd,trd,250,cost,sx,swl,swl,nt,feas)
    return pd.DataFrame({'entry':pd.to_datetime(di[tr[:,0].astype(int)]),'exit':pd.to_datetime(di[tr[:,1].astype(int)]),'R':tr[:,3]}) if len(tr) else pd.DataFrame(columns=['entry','exit','R'])
def sigs(d):
    c=d.c; brk=(c>c.rolling(100).max().shift(1)).astype(int)
    ctl=pd.Series(0,index=d.index); ctl.iloc[100::20]=1
    return {'RULE':brk,'CTRL':ctl}
def pool(lists,mx):
    ev=sorted(((r.entry,s,r.exit,r.R) for s,t in lists.items() for r in t.itertuples()),key=lambda z:(z[0],z[1])); busy={}; acc=[]
    for e,s,x,R in ev:
        busy={k:v for k,v in busy.items() if v>=e}
        if s in busy or len(busy)>=mx: continue
        busy[s]=x; acc.append((e,x,R))
    return pd.DataFrame(acc,columns=['entry','exit','R'])
def st(R): R=np.asarray(R,float); n=len(R); return n,(R.mean() if n else np.nan),(R.mean()/R.std(ddof=1)*np.sqrt(n) if n>2 else np.nan)
if __name__=='__main__':
    folder=sys.argv[1]; files=[f for f in sorted(glob.glob(folder+'/*.csv')) if 'MANIFEST' not in f]
    D={os.path.basename(f)[:-4]:load(f) for f in files}; D={k:v for k,v in D.items() if (v.index[-1]-v.index[0]).days>=730}
    print('coins',list(D))
    out=[]; T={}
    for bud in BUDS:
        for stress in (False,True):
            for nm in ('RULE','CTRL'):
                L={s:run(d,sigs(d)[nm],bud,stress) for s,d in D.items()}; T[(bud,stress,nm)]=L
                allt=pd.concat(L.values()); n,m,t=st(allt.R); yrs=allt.groupby(allt.entry.dt.year).R.mean()
                out.append(dict(bud=bud,stress=stress,rule=nm,n=n,mR=m,t=t,pos_years=f'{int((yrs>0).sum())}/{len(yrs)}'))
    R=pd.DataFrame(out)
    for bud in BUDS:
        for stress in (False,True):
            a=pd.concat(T[(bud,stress,'RULE')].values()).R.values; b=pd.concat(T[(bud,stress,'CTRL')].values()).R.values
            se=np.sqrt(a.var(ddof=1)/len(a)+b.var(ddof=1)/len(b)); R.loc[(R.bud==bud)&(R.stress==stress)&(R.rule=='RULE'),'vsC_t']=(a.mean()-b.mean())/se
    print(R.round(3).to_string()); R.to_csv('/mnt/project-files/strategy-research/search/LEDGER_BATCH16_CRYPTO_OOU.csv',index=False)
    for s,t in T[(37.5,False,'RULE')].items(): print(s,st(t.R))
