"""C16 intraday currency-strength ranking. PREREG_C16_INTRADAY_CURRENCY_STRENGTH_20261212.md"""
import numpy as np, pandas as pd, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, trade, B, FX7, X10, stats
PAIRS=FX7+X10; CCY=['USD','EUR','GBP','JPY','AUD','NZD','CAD','CHF']
if __name__=='__main__':
    X={}; P={}
    for p in PAIRS: X[p]=prep(p); P[p]=X[p][:3]
    C=pd.concat({p:np.log(X[p][0].close) for p in PAIRS},axis=1)
    # BUG FIX (found on first run, t 16 = look-ahead): index = bar OPEN time, close is known only at bar end.
    # Decision at bar t's open may use closes up to bar t-1 only.
    C=C.shift(1)
    C=C[C.index>='2012-01-02'].dropna()
    idx={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in PAIRS}
    dec=C.index[(C.index.minute==0)&(C.index.hour>=8)&(C.index.hour<=17)&(C.index.weekday<5)]
    ts=C.index.values; gapw=np.r_[True,np.diff(ts).astype('timedelta64[h]').astype(int)>24]; lo=np.maximum.accumulate(np.where(gapw,np.arange(len(ts)),0))
    pos=pd.Series(np.arange(len(C)),index=C.index)
    G={}
    for L in (1,4,24):
        R=C-C.shift(4*L)   # bars are 15 min; shift by row count (gaps make this approximate but identical across pairs)
        S=pd.DataFrame(0.0,index=C.index,columns=CCY); n={c:0 for c in CCY}
        for p in PAIRS:
            S[p[:3]]+=R[p]; S[p[3:]]-=R[p]; n[p[:3]]+=1; n[p[3:]]+=1
        for c in CCY: S[c]/=n[c]
        gap=pd.concat({p:S[p[:3]]-S[p[3:]] for p in PAIRS},axis=1).loc[dec].dropna()
        best=gap.abs().idxmax(axis=1); g=gap.abs().max(axis=1); sg=np.sign(gap.lookup(gap.index,best)) if hasattr(gap,'lookup') else np.sign(np.array([gap.at[t,b] for t,b in best.items()]))
        thr=g.rolling(200,min_periods=100).quantile(0.8).shift(1)
        G[L]=pd.DataFrame(dict(pair=best,g=g,s=sg,thr=thr))
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c16',exist_ok=True)
    for L in (1,4,24):
        for d in ('mom','rev'):
            for H in (1,4):
                for f in ('none','extreme'):
                    res={}
                    for st in (False,True):
                        out=[]; busy=pd.Timestamp(0)
                        for t,r in G[L].iterrows():
                            if t<=busy: continue
                            k=pos[t]
                            if (ts[k]-ts[lo[k]])<np.timedelta64(4,'h'): continue
                            if f=='extreme' and not (r.thr==r.thr and r.g>=r.thr): continue
                            p=r.pair; side=int(r.s if d=='mom' else -r.s)
                            I=idx[p]
                            if t not in I.index: continue
                            i=int(I[t]); tsp=X[p][2][4]; j=min(i+4*H,len(tsp)-1); cap=t.normalize()+pd.Timedelta(hours=19,minutes=45)
                            while j>i+1 and pd.Timestamp(tsp[j])>cap: j-=1
                            if (tsp[j]-tsp[i])>np.timedelta64(4*H*15+60,'m'): continue
                            tr=trade(P,p,i,side,j,st)
                            if tr: out.append(tr); busy=tr['exit']
                        res[st]=pd.DataFrame(out)
                    v=f'L{L}_{d}_H{H}_{f}'; res[False].to_csv(f'{B}/results/c16/C16_ledger_{v}.csv',index=False)
                    r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R['net_raw48']=R.VgrossR-0.48*(R.VgrossR-R.VmeanR)
    R.to_csv(f'{B}/results/C16_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','net_raw48','p_holm','G1','G2','G3','G4']].to_string())
