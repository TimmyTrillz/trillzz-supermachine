import numpy as np, pandas as pd, json, itertools
from multiprocessing import Pool
from runner import prep, run_variant, stats, Dd
from families import atr
from search_b6 import load
from search_pooled import portfolio
SYMS=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP','XAGUSD','US500','US30','DE40']
A_,B_,E_=[pd.Timestamp(x) for x in ('2018-01-01','2021-01-01','2025-01-01')]
btc=load('BTCUSDT').c
def btc_on(idx):
    s=btc.copy(); s.index=s.index+pd.Timedelta(days=1)          # BTC day X attached to MT5 label X+1
    return s
def gen(d):
    idx=d.index; out=[]
    b=btc_on(idx)
    r1=b.pct_change(); sd=r1.rolling(60).std().shift(1)
    def onidx(x): return x.reindex(idx)                           # exact label match (Mon gets Sun)
    for N in (1,3,5,10):
        rN=b.pct_change(N); thr=sd*np.sqrt(N)
        for t in (1.0,1.5,2.0):
            for ddir in (1,-1):
                trig=onidx((rN>t*thr) if ddir>0 else (rN<-t*thr)).fillna(False)
                for side in (1,-1):
                    for k,T in itertools.product((1,2),(1,3,5)):
                        out.append(('L1' if N==1 else 'L2',dict(N=N,t=t,ddir=ddir,side=side,k=k,T=T),trig.astype(int)*side,k,0,T))
    for n in (20,50,100):
        ma=b.rolling(n).mean()
        for reg in (1,-1):
            st=onidx((b>ma) if reg>0 else (b<ma)).fillna(False)
            for side in (1,-1):
                for k,T in itertools.product((1,2),(5,10)):
                    out.append(('L3',dict(n=n,reg=reg,side=side,k=k,T=T),st.astype(int)*side,k,0,T))
    return out
def work(sym):
    P=prep(sym); d=P[0]; A=atr(d); di=d.index
    rows=[]; trades={}
    for fam,params,sig,k,m,T in gen(d):
        trs,ninf=run_variant(sym,P,fam,params,sig,k,m,T,A)
        key=fam+'|'+json.dumps(params,sort_keys=True)
        r=dict(sym=sym,fam=fam,params=key.split('|',1)[1]); tt={}
        for st,tr in trs.items():
            tag='s' if st else 'b'
            et=di[tr[:,0].astype(int)] if len(tr) else pd.DatetimeIndex([])
            xt=di[tr[:,1].astype(int)] if len(tr) else pd.DatetimeIndex([])
            R=tr[:,3] if len(tr) else np.zeros(0)
            tt[st]=np.column_stack([et.values.astype('datetime64[ns]').astype('int64'),xt.values.astype('datetime64[ns]').astype('int64'),R]) if len(tr) else np.zeros((0,3))
            for p,(x,y) in zip('DV',((A_,B_),(B_,E_))):
                msk=(et>=x)&(et<y); n,mu,t=stats(R[msk]); r[f'{p}_{tag}_n']=n; r[f'{p}_{tag}_mR']=mu; r[f'{p}_{tag}_t']=t
                if p=='V' and not st and n: r['V_pos_years']=int((pd.Series(R[msk]).groupby(et[msk].year).sum()>0).sum())
        rows.append(r); trades[key]=tt
    return rows,trades
if __name__=='__main__':
    with Pool(4) as p: res=p.map(work,SYMS)
    L=pd.DataFrame([r for rr,_ in res for r in rr]); L['basket']='single'
    per={s:t for s,(_,t) in zip(SYMS,res)}
    a,b,e=[x.value for x in (A_,B_,E_)]; prow=[]
    for key in per[SYMS[0]]:
        r=dict(sym='POOL12',fam=key.split('|')[0],params=key.split('|',1)[1],basket='pooled')
        for st in (False,True):
            acc=portfolio({s:per[s][key][st] for s in SYMS}); et=np.array([x[0] for x in acc]); R=np.array([x[2] for x in acc]); tag='s' if st else 'b'
            for pn,(x,y) in zip('DV',((a,b),(b,e))):
                msk=(et>=x)&(et<y) if len(et) else np.zeros(0,bool); n,mu,t=stats(R[msk]) if len(et) else (0,np.nan,np.nan)
                r[f'{pn}_{tag}_n']=n; r[f'{pn}_{tag}_mR']=mu; r[f'{pn}_{tag}_t']=t
                if pn=='V' and not st and n: r['V_pos_years']=int((pd.Series(R[msk]).groupby(pd.to_datetime(et[msk]).year).sum()>0).sum())
        prow.append(r)
    L=pd.concat([L,pd.DataFrame(prow)]); L.to_csv('ledger_b7.csv',index=False); print(len(L))
