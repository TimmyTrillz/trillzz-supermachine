"""C17 FX session clientele persistence. PREREG_C17_SESSION_CLIENTELE_PERSISTENCE_20261212.md"""
import numpy as np, pandas as pd, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, trade, B, FX7, X10, stats
PAIRS=FX7+X10; CCY=['USD','EUR','GBP','JPY','AUD','NZD','CAD','CHF']
SESS={'ASIA':((1,0),(7,0)),'EUUS':((7,0),(19,45))}
if __name__=='__main__':
    X={}; P={}
    for p in PAIRS: X[p]=prep(p); P[p]=X[p][:3]
    O=pd.concat({p:np.log(X[p][0].open) for p in PAIRS},axis=1); O=O[O.index>='2012-01-02']
    idx={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in PAIRS}
    days=pd.DatetimeIndex(sorted(set(O.index.normalize()))); days=days[(days.weekday<5)&(days.weekday>0)]  # Mondays: ASIA inside first 4h of week
    ST={}
    for s,((h0,m0),(h1,m1)) in SESS.items():
        t0=days+pd.Timedelta(hours=h0,minutes=m0); t1=days+pd.Timedelta(hours=h1,minutes=m1)
        a=O.reindex(t0).values; b=O.reindex(t1).values; R=pd.DataFrame(b-a,index=days,columns=PAIRS)
        S=pd.DataFrame(0.0,index=days,columns=CCY); n={c:0 for c in CCY}
        for p in PAIRS: S[p[:3]]+=R[p].fillna(0); S[p[3:]]-=R[p].fillna(0); n[p[:3]]+=1; n[p[3:]]+=1
        for c in CCY: S[c]/=n[c]
        ST[s]=S
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c17',exist_ok=True)
    for N in (10,20):
        for T in ('ASIA','EUUS'):
            for sig in ('same','cross'):
                src=T if sig=='same' else ('EUUS' if T=='ASIA' else 'ASIA')
                # trailing sum over prior N days; for cross with src EUUS traded in ASIA the same-day EUUS is not yet known -> shift(1) always
                Sig=ST[src].rolling(N).sum().shift(1)
                gap=pd.concat({p:Sig[p[:3]]-Sig[p[3:]] for p in PAIRS},axis=1).dropna()
                for d in ('persist','offset'):
                    res={}
                    for st in (False,True):
                        out=[]
                        for day,r in gap.iterrows():
                            p=r.abs().idxmax(); sg=int(np.sign(r[p])); side=sg if d=='persist' else -sg
                            (h0,m0),(h1,m1)=SESS[T]; t0=day+pd.Timedelta(hours=h0,minutes=m0); t1=day+pd.Timedelta(hours=h1,minutes=m1)
                            I=idx[p]
                            if t0 not in I.index or t1 not in I.index: continue
                            tr=trade(P,p,int(I[t0]),side,int(I[t1]),st)
                            if tr: out.append(tr)
                        res[st]=pd.DataFrame(out)
                    v=f'N{N}_{T}_{sig}_{d}'; res[False].to_csv(f'{B}/results/c17/C17_ledger_{v}.csv',index=False)
                    r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R['net_raw48']=R.VgrossR-0.48*(R.VgrossR-R.VmeanR)
    R.to_csv(f'{B}/results/C17_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','net_raw48','p_holm','G1','G2','G3','G4']].to_string())
