"""C12 FX vol-regime transitions. PREREG_C12_VOL_REGIME_TRANSITION_FX_20261212.md"""
import numpy as np, pandas as pd, os, sys, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, B, FX7, X10, TAB, qval
from c9 import mct
from c10 import stats
def daily(df):
    d=df[df.index.weekday<5]; g=d.groupby(d.index.normalize())
    D=pd.DataFrame(dict(o=g.open.first(),h=g.high.max(),l=g.low.min(),c=g.close.last()))
    tr=np.maximum(D.h-D.l,np.maximum(abs(D.h-D.c.shift()),abs(D.l-D.c.shift()))); D['tr']=tr
    D['a20']=tr.rolling(20).mean().shift(1); D['a250']=tr.rolling(250).mean().shift(1); D['a20i']=tr.rolling(20).mean()
    return D
def run(P,X,p,m,reg,dirn,T,stress):
    df=X[p][0]; o,h,l,sp,ts=X[p][2]; D=daily(df); days=D.index; pip=0.01 if p.endswith('JPY') else 1e-4; pt=pip/10
    sh=D[(D.tr>=m*D.a20)&D.a250.notna()]
    if reg=='calm': sh=sh[sh.a20/sh.a250<=0.8]
    out=[]; busy=np.datetime64('1970-01-01')
    m1,m2,ss=(1.5,0.5,2) if stress else (1.0,0.3,1)
    for d,r in sh.iterrows():
        k=days.searchsorted(d,side='right')
        if k+T-1>=len(days): continue
        ed=days[k]; xd=days[k+T-1]
        if (ed-d).days>4: continue
        te=np.datetime64(ed+pd.Timedelta(hours=7)); tx=np.datetime64(xd+pd.Timedelta(hours=19,minutes=45))
        i=np.searchsorted(ts,te); j=np.searchsorted(ts,tx)
        if i>=len(ts) or j>=len(ts) or ts[i]!=te or ts[j]!=tx or te<=busy: continue
        dirn_d=np.sign(r.c-r.o)
        if dirn_d==0: continue
        side=int(dirn_d if dirn=='follow' else -dirn_d); stopd=1.0*r.a20i; t=pd.Timestamp(ts[i]); q=qval(P,p,t)
        if 1000*stopd*q>37.5: continue
        e=o[i]; stop=e-side*stopd; seg=l[i:j] if side>0 else h[i:j]
        hit=np.nonzero(seg<=stop)[0] if side>0 else np.nonzero(seg>=stop)[0]
        if len(hit): ex=stop; xj=i+hit[0]; st=True
        else: ex=o[j]; xj=j; st=False
        nights=0; dd=ed; xday=pd.Timestamp(ts[xj]).normalize()
        while dd<xday:
            dd+=pd.Timedelta(days=1)
            if dd.weekday()<5: nights+=3 if dd.weekday()==3 else 1
        cost=max(sp[i]*pt,TAB[p]*pip)*m1+2*m2*pip+0.14/(1000*q)+(ss*pip if st else 0)+0.5*pip*nights*(1.5 if stress else 1)
        g=side*(ex-e); out.append(dict(pair=p,entry=t,exit=pd.Timestamp(ts[xj]),side=side,G=g/stopd,R=(g-cost)/stopd)); busy=ts[xj]
    return out
if __name__=='__main__':
    X={}; P={}
    for p in FX7+X10: X[p]=prep(p); P[p]=X[p][:3]
    units={'FX7':FX7,'X10':X10}; rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c12',exist_ok=True)
    for u in units:
        for m in (2.0,2.5):
            for reg in ('calm','any'):
                for dirn in ('follow','fade'):
                    for T in (1,3):
                        res={}
                        for st in (False,True):
                            tl=[]
                            for p in units[u]: tl+=run(P,X,p,m,reg,dirn,T,st)
                            res[st]=pd.DataFrame(tl).sort_values('entry').reset_index(drop=True) if tl else pd.DataFrame(columns=['entry','G','R'])
                        v=f'{u}_m{m}_{reg}_{dirn}_T{T}'; res[False].to_csv(f'{B}/results/c12/C12_ledger_{v}.csv',index=False)
                        r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows)
    if 'p_raw' not in R: R['p_raw']=1.0
    R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); mm=len(ps); adj=np.ones(mm); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(mm-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj
    for c in ['VmeanR','VsmeanR','twin_p','Vyears_pos','DmeanR']:
        if c not in R: R[c]=np.nan
    R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C12_results.csv',index=False); pd.set_option('display.width',250)
    print(R[[c for c in ['v','Dn','DmeanR','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4'] if c in R]].to_string())
