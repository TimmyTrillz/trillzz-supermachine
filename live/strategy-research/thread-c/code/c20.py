"""C20 FX news vs no-news big-day drift. PREREG_C20_NEWS_VS_NONEWS_DRIFT_FX_20261212.md"""
import numpy as np, pandas as pd, os, sys, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import c10
from c10 import prep, B, FX7, X10
from c9 import mct
from c18 import leg
from c12 import daily
def stats(v,b,s,rng):
    Db=b[b.entry<'2018-01-01']; Vb=b[(b.entry>='2018-01-01')&(b.entry<'2023-04-01')]; Vs=s[(s.entry>='2018-01-01')&(s.entry<'2023-04-01')]
    if len(Vb)<20 or len(Db)<20: return dict(v=v,Dn=len(Db),Vn=len(Vb))
    G=Vb.G.values; cost=(Vb.G-Vb.R).values; act=Vb.R.sum()
    fl=np.array([((np.where(rng.random(len(G))<0.5,1,-1)*G)-cost).sum() for _ in range(1000)])
    yrs=Vb.groupby(Vb.entry.dt.year).R.sum()
    r=dict(v=v,Dn=len(Db),DmeanR=round(Db.R.mean(),4),Dt=round(mct(Db),2),Vn=len(Vb),VmeanR=round(Vb.R.mean(),4),VgrossR=round(Vb.G.mean(),4),Vt=round(mct(Vb),2),
           VsmeanR=round(Vs.R.mean(),4),twin_p=float((fl>=act).mean()),Vyears_pos=int((yrs>0).sum()),tpy=round(len(Vb)/5.25,1),
           PF=round(float(Vb.R[Vb.R>0].sum()/max(1e-9,-Vb.R[Vb.R<0].sum())),3))
    r['p_raw']=0.5*math.erfc(r['Vt']/math.sqrt(2)); return r
if __name__=='__main__':
    N=c10.news(); X={}; P={}
    for p in FX7+X10: X[p]=prep(p); P[p]=X[p][:3]
    newsdays={}
    for c,arr in N.items():
        a=pd.DatetimeIndex(arr); a=a[a.hour<20]; newsdays[c]=set(a.normalize())
    units={'FX7':FX7,'X10':X10}; rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c20',exist_ok=True)
    DD={p:daily(X[p][0]) for p in FX7+X10}
    idx={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in FX7+X10}
    for u in units:
        for k in (1.0,1.5):
            for nw in ('news','nonews'):
                for d in ('follow','fade'):
                    for T in (1,3):
                        res={}
                        for st in (False,True):
                            out=[]
                            for p in units[u]:
                                D=DD[p]; days=D.index; nd=newsdays.get(p[:3],set())|newsdays.get(p[3:],set()); busy=pd.Timestamp(0)
                                big=D[(abs(D.c-D.o)>=k*D.a20)&(D.index<'2023-04-01')]
                                for day,r in big.iterrows():
                                    isn=day in nd
                                    if (nw=='news')!=isn: continue
                                    kk=days.searchsorted(day,side='right')
                                    if kk+T-1>=len(days): continue
                                    ed=days[kk]; xd=days[kk+T-1]
                                    if (ed-day).days>4 or ed<=busy: continue
                                    t0=ed+pd.Timedelta(hours=7); t1=xd+pd.Timedelta(hours=19,minutes=45); I=idx[p]
                                    if t0 not in I.index or t1 not in I.index: continue
                                    s0=int(np.sign(r.c-r.o)); side=s0 if d=='follow' else -s0
                                    tr=leg(P,X,p,int(I[t0]),int(I[t1]),side,st,sk=1.0)
                                    if tr: out.append(tr); busy=tr['exit'].normalize()
                            res[st]=pd.DataFrame(out).sort_values('entry').reset_index(drop=True)
                        v=f'{u}_k{k}_{nw}_{d}_T{T}'; res[False].to_csv(f'{B}/results/c20/C20_ledger_{v}.csv',index=False)
                        r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=4; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C20_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
