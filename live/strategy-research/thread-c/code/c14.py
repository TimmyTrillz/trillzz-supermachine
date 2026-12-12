"""C14 FX round-number clustering. PREREG_C14_ROUND_NUMBER_FX_20261212.md"""
import numpy as np, pandas as pd, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, trade, B, FX7, X10, stats
def run(P,X,p,lev,rule,H,stress):
    df,atr,A,z,vr,hr,wk,mi,mins=X[p]; o,h,l,sp,ts=A; c=df.close.values
    pip=0.01 if p.endswith('JPY') else 1e-4; step=(100 if lev=='big' else 50)*pip; xb=(3 if p in FX7 else 5)*pip
    gap=np.r_[True,np.diff(ts).astype('timedelta64[h]').astype(int)>24]; lastopen=np.maximum.accumulate(np.where(gap,np.arange(len(ts)),0))
    out=[]; busy=-1
    up_L=(np.floor(c/step)+1)*step   # next level above previous close
    dn_L=np.floor(c/step)*step       # level below/at previous close
    for s in range(5,len(ts)-2):
        if not (7<=hr[s]<=18 and wk[s]<5) or s+1<=busy: continue
        if (ts[s]-ts[lastopen[s]])<np.timedelta64(4,'h'): continue
        Lu=up_L[s-1]; Ld=dn_L[s-1]
        if abs(c[s-1]-Ld)<1e-12: Ld=Ld-step
        side=0
        if rule=='fade':
            if h[s]>=Lu and c[s]<Lu and h[s-5:s].max()<Lu: side=-1
            elif l[s]<=Ld and c[s]>Ld and l[s-5:s].min()>Ld: side=1
        else:
            if c[s]>=Lu+xb: side=1
            elif c[s]<=Ld-xb: side=-1
        if side==0: continue
        i=s+1; j=min(i+4*H,len(ts)-1); cap=pd.Timestamp(ts[i]).normalize()+pd.Timedelta(hours=19,minutes=45)
        if pd.Timestamp(ts[i]).normalize()!=pd.Timestamp(ts[s]).normalize(): continue
        while j>i+1 and pd.Timestamp(ts[j])>cap: j-=1
        if (ts[j]-ts[i])>np.timedelta64(4*H*15+60,'m'): continue
        tr=trade(P,p,i,side,j,stress)
        if tr: out.append(tr); busy=j
    return out
if __name__=='__main__':
    X={}; P={}
    for p in FX7+X10: X[p]=prep(p); P[p]=X[p][:3]
    units={'FX7':FX7,'X10':X10}; rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c14',exist_ok=True)
    for u in units:
        for lev in ('big','half'):
            for rule in ('fade','follow'):
                for H in (1,4):
                    res={}
                    for st in (False,True):
                        tl=[]
                        for p in units[u]: tl+=run(P,X,p,lev,rule,H,st)
                        res[st]=pd.DataFrame(tl).sort_values('entry').reset_index(drop=True)
                    v=f'{u}_{lev}_{rule}_H{H}'; res[False].to_csv(f'{B}/results/c14/C14_ledger_{v}.csv',index=False)
                    r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R['net_raw48']=R.VgrossR-0.48*(R.VgrossR-R.VmeanR)
    R.to_csv(f'{B}/results/C14_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','net_raw48','p_holm','G1','G2','G3','G4']].to_string())
