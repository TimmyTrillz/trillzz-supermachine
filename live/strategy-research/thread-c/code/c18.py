"""C18 FX rate-change momentum. PREREG_C18_RATE_CHANGE_MOMENTUM_FX_20261212.md"""
import numpy as np, pandas as pd, os, sys, itertools
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, B, SR, FX7, X10, TAB, qval, stats
PAIRS=FX7+X10; CCY=['USD','EUR','GBP','JPY','AUD','NZD','CAD','CHF']
CC={'USD':'US','EUR':'EZ','GBP':'GB','JPY':'JP','AUD':'AU','NZD':'NZ','CAD':'CA','CHF':'CH'}
def leg(P,X,p,i,j,side,stress,sk=1.5):
    df=X[p][0]; o,h,l,sp,ts=X[p][2]; pip=0.01 if p.endswith('JPY') else 1e-4; pt=pip/10
    t=pd.Timestamp(ts[i]); a=X[p][1].asof(t.normalize())
    if not a>0: return None
    stopd=sk*a; q=qval(P,p,t)
    if 1000*stopd*q>37.5: return None
    e=o[i]; stop=e-side*stopd; seg=l[i:j] if side>0 else h[i:j]
    hit=np.nonzero(seg<=stop)[0] if side>0 else np.nonzero(seg>=stop)[0]
    if len(hit): ex=stop; xj=i+hit[0]; st=True
    else: ex=o[j]; xj=j; st=False
    nights=0; dd=t.normalize(); xd=pd.Timestamp(ts[xj]).normalize()
    while dd<xd:
        dd+=pd.Timedelta(days=1)
        if dd.weekday()<5: nights+=3 if dd.weekday()==3 else 1
    m1,m2,ss=(1.5,0.5,2) if stress else (1.0,0.3,1)
    cost=max(sp[i]*pt,TAB[p]*pip)*m1+2*m2*pip+0.14/(1000*q)+(ss*pip if st else 0)+0.5*pip*nights*(1.5 if stress else 1)
    g=side*(ex-e); return dict(pair=p,entry=t,exit=pd.Timestamp(ts[xj]),side=side,G=g/stopd,R=(g-cost)/stopd)
if __name__=='__main__':
    X={}; P={}
    for p in PAIRS: X[p]=prep(p); P[p]=X[p][:3]
    idx={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in PAIRS}
    RT=pd.read_csv(f'{SR}/data/fred_rates/rates_monthly_2009_2024.csv',parse_dates=['date']).set_index('date')
    mondays=pd.date_range('2010-01-04','2024-12-23',freq='W-MON')
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c18',exist_ok=True)
    for ser in ('IR3TIB01','IRSTCI01'):
        R=pd.DataFrame({c:RT[f'{ser}{CC[c]}M156N'] for c in CCY}).ffill()
        for W in (3,6):
            for n in (1,2):
                for H in (1,2):
                    for arm in ('mom','rev','level'):
                        res={}
                        for st in (False,True):
                            out=[]
                            for k,mo in enumerate(mondays):
                                if H==2 and k%2: continue
                                mref=(mo.to_period('M')-2).to_timestamp()
                                if mref not in R.index: continue
                                im=R.index.get_loc(mref)
                                if im-W<0: continue
                                sig=(R.iloc[im] if arm=='level' else R.iloc[im]-R.iloc[im-W]).dropna()
                                if arm=='rev': sig=-sig
                                order=sig.sort_values(); longs=list(order.index[-n:]); shorts=list(order.index[:n])
                                t0=mo+pd.Timedelta(hours=7); t1=mo+pd.Timedelta(days=4+7*(H-1),hours=19,minutes=45)
                                for p in PAIRS:
                                    b,qc=p[:3],p[3:]
                                    if b in longs and qc in shorts: side=1
                                    elif b in shorts and qc in longs: side=-1
                                    else: continue
                                    I=idx[p]
                                    if t0 not in I.index or t1 not in I.index: continue
                                    tr=leg(P,X,p,int(I[t0]),int(I[t1]),side,st)
                                    if tr: out.append(tr)
                            res[st]=pd.DataFrame(out).sort_values('entry').reset_index(drop=True) if out else pd.DataFrame(columns=['entry','G','R'])
                        v=f'{ser}_W{W}_n{n}_H{H}_{arm}'
                        if arm=='level' and W==6: continue   # level arm does not depend on W
                        res[False].to_csv(f'{B}/results/c18/C18_ledger_{v}.csv',index=False)
                        r=stats(v,res[False],res[True],rng); r['arm']=arm; rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); T=R[R.arm!='level'].copy(); T['p_raw']=T.p_raw.fillna(1); ps=T.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    T['p_holm']=adj; R=R.merge(T[['v','p_holm']],on='v',how='left')
    R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C18_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
