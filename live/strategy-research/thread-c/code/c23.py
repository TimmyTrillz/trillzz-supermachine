"""C23 daily 2y yield-differential momentum into FX. PREREG_C23_DAILY_2Y_DIFFERENTIAL_FX_20261212.md (sha 74bae843...).
UK yields unavailable (BoE refused automated download) -> GBPUSD dropped; 5 pairs."""
import numpy as np, pandas as pd, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, B, stats
from c18 import leg
sys.path.insert(0,B+'/../shared/costs'); import fx_costs
PAIRS={'EURUSD':('DE',1),'AUDUSD':('AU',1),'USDJPY':('JP',-1),'USDCAD':('CA',-1),'USDCHF':('CH',-1)}  # side to BUY the foreign ccy
if __name__=='__main__':
    Y=pd.read_csv(f'{B}/data/yields2y/yields2y_daily_2009_2024.csv',parse_dates=['date']).set_index('date')
    X={}; P={}
    for p in list(PAIRS)+['NZDUSD']: X[p]=prep(p); P[p]=X[p][:3]
    idx={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in PAIRS}
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c23',exist_ok=True)
    for N in (5,20):
        SIG={}
        for p,(c,_) in PAIRS.items():
            d=(Y[c]-Y['US']).dropna()           # only days with both closes
            delta=d-d.shift(N); SIG[p]=pd.DataFrame(dict(delta=delta,sd=delta.rolling(250,min_periods=150).std())).dropna(subset=['delta'])
        for dirn in ('mom','rev'):
            for f in ('none','big'):
                for H in (1,5):
                    res={}
                    for st in (False,True):
                        out=[]
                        for p,(c,fs) in PAIRS.items():
                            S=SIG[p]; I=idx[p]; days=pd.DatetimeIndex(sorted(set(X[p][0].index.normalize()))); days=days[(days.weekday<5)&(days>='2010-01-04')]
                            if H==5: days=days[days.weekday==0]
                            for d in days:
                                ref=d-pd.Timedelta(days=1) if H==1 else d-pd.Timedelta(days=3)
                                k=S.index.searchsorted(ref,side='right')-1
                                if k<0 or (ref-S.index[k]).days>5: continue
                                r=S.iloc[k]
                                if r.delta==0 or not np.isfinite(r.delta): continue
                                if f=='big' and not (np.isfinite(r.sd) and abs(r.delta)>=r.sd): continue
                                side=int(np.sign(r.delta))*fs*(1 if dirn=='mom' else -1)
                                t0=d+pd.Timedelta(hours=7); t1=d+pd.Timedelta(days=0 if H==1 else 4,hours=19,minutes=45)
                                if t0 not in I.index or t1 not in I.index: continue
                                tr=leg(P,X,p,int(I[t0]),int(I[t1]),side,st,sk=1.0 if H==1 else 1.5)
                                if tr: out.append(tr)
                        res[st]=pd.DataFrame(out).sort_values('entry').reset_index(drop=True)
                    v=f'N{N}_{dirn}_{f}_H{H}'; b=res[False]; b.to_csv(f'{B}/results/c23/C23_ledger_{v}.csv',index=False)
                    r=stats(v,b,res[True],rng)
                    # shared cost model reprice (V only)
                    V=b[(b.entry>='2018-01-01')&(b.entry<'2025-01-01')].copy()
                    if len(V):
                        V['sym']=V.pair; pip=np.where(V.sym.str.endswith('JPY'),0.01,1e-4); mult=1.0 if H==1 else 1.5
                        V['stop_pips']=[mult*X[s][1].asof(e.normalize())/pp for s,e,pp in zip(V.sym,V.entry,pip)]
                        V['cost_pips_charged']=(V.G-V.R)*V.stop_pips
                        r['V_shared_base']=round(fx_costs.reprice(V,False).R.mean(),4); r['V_shared_stress']=round(fx_costs.reprice(V,True).R.mean(),4)
                    rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.V_shared_stress>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C23_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','V_shared_base','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
