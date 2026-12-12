"""C21 gold -> commodity FX catch-up. PREREG_C21_GOLD_COMMODITY_FX_GAP_20261212.md"""
import numpy as np, pandas as pd, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, B, stats
from c9 import load
from c18 import leg
SGN={'AUDUSD':1,'NZDUSD':1,'USDCAD':-1}
def dclose(df):
    d=df[df.index.weekday<5]; return d.close.groupby(d.index.normalize()).last()
if __name__=='__main__':
    X={}; P={}
    for p in ['AUDUSD','NZDUSD','USDCAD']: X[p]=prep(p); P[p]=X[p][:3]
    g,_=load('XAUUSD'); G=np.log(dclose(g))
    idx={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in SGN}
    SIG={}
    for p in SGN:
        F=SGN[p]*np.log(dclose(X[p][0])); j=pd.concat([F,G],axis=1,keys=['f','g']).dropna(); r=j.diff()
        beta=r.f.rolling(120).cov(r.g)/r.g.rolling(120).var()
        for N in (5,10):
            gap=j.f.diff(N)-beta*j.g.diff(N); z=gap/gap.rolling(250).std(); SIG[(p,N)]=z.dropna()
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c21',exist_ok=True)
    for unit,pairs in (('AUD1',['AUDUSD']),('COMM3',list(SGN))):
        for N in (5,10):
            for k in (1.0,1.5):
                for T in (3,5):
                    for d in ('catchup','follow'):
                        res={}
                        for st in (False,True):
                            out=[]
                            for p in pairs:
                                z=SIG[(p,N)]; days=pd.DatetimeIndex(sorted(set(X[p][0].index.normalize()))); days=days[days.weekday<5]; busy=pd.Timestamp(0)
                                for day,zz in z[(z.abs()>=k)].items():
                                    kk=days.searchsorted(day,side='right')
                                    if kk+T-1>=len(days): continue
                                    ed=days[kk]; xd=days[kk+T-1]
                                    if (ed-day).days>4 or ed<=busy: continue
                                    s=-int(np.sign(zz))   # catch-up in oriented space
                                    if d=='follow': s=-s
                                    side=s*SGN[p]
                                    t0=ed+pd.Timedelta(hours=7); t1=xd+pd.Timedelta(hours=19,minutes=45); I=idx[p]
                                    if t0 not in I.index or t1 not in I.index: continue
                                    tr=leg(P,X,p,int(I[t0]),int(I[t1]),side,st)
                                    if tr: out.append(tr); busy=tr['exit'].normalize()
                            res[st]=pd.DataFrame(out).sort_values('entry').reset_index(drop=True)
                        v=f'{unit}_N{N}_k{k}_T{T}_{d}'; res[False].to_csv(f'{B}/results/c21/C21_ledger_{v}.csv',index=False)
                        r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C21_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
