"""Shared runner for C25/C26 (weekly official-flow signals). sig: pd.Series of z indexed by ENTRY timestamp (07:00 UTC)."""
import numpy as np, pandas as pd, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, B, stats
from c18 import leg
def run(tag,sig,units,out_dir):
    pairs=sorted({p for u in units.values() for p in u})
    X={p:prep(p) for p in pairs}; P={p:X[p][:3] for p in pairs}
    idx={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in pairs}
    rng=np.random.default_rng(20261215); rows=[]; os.makedirs(out_dir,exist_ok=True)
    for un,plist in units.items():
        for k in (0,1):
            for H in (1,2):
                for dirn in ('follow','fade'):
                    res={}
                    for st in (False,True):
                        out=[]; busy={p:pd.Timestamp('1900') for p in plist}
                        for t0,z in sig.items():
                            if not np.isfinite(z) or z==0 or (k==1 and abs(z)<1): continue
                            side=int(np.sign(z))*(1 if dirn=='follow' else -1)
                            fri=t0.normalize()+pd.Timedelta(days=4-t0.weekday()+7*(H-1),hours=19,minutes=45)
                            for p in plist:
                                if t0<=busy[p]: continue
                                I=idx[p]
                                if t0 not in I.index or fri not in I.index: continue
                                tr=leg(P,X,p,int(I[t0]),int(I[fri]),side,st)
                                if tr: tr['z']=z; out.append(tr); busy[p]=fri
                        res[st]=pd.DataFrame(out).sort_values('entry').reset_index(drop=True) if out else pd.DataFrame(columns=['entry','G','R'])
                    v=f'{un}_k{k}_H{H}_{dirn}'
                    res[False].to_csv(f'{out_dir}/{tag}_ledger_{v}.csv',index=False)
                    r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.get('p_raw',pd.Series(1.0,index=R.index)).fillna(1.0)
    ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj
    for c in ('VmeanR','VsmeanR','twin_p','Vyears_pos','DmeanR'):
        if c not in R: R[c]=np.nan
    R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R['PASS']=R.G1&R.G2&R.G3&R.G4; return R
