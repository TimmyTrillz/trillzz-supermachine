"""C19 equity-flow rebalancing into FX. PREREG_C19_EQUITY_REBALANCING_FX_20261212.md"""
import numpy as np, pandas as pd, os, sys, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, B
from c9 import load, mct
from c18 import leg
MAP={'EURUSD':('DE40',-1),'USDJPY':('JPN225',1),'AUDUSD':('AUS200',-1)}  # sign: rebalance side when foreign outperformed
def dclose(sym):
    df,_=load(sym); d=df[df.index.weekday<5]; return d.close.groupby(d.index.normalize()).last()
def stats(v,b,s,rng):
    Db=b[b.entry<'2021-01-01']; Vb=b[(b.entry>='2021-01-01')&(b.entry<'2025-01-01')]; Vs=s[(s.entry>='2021-01-01')&(s.entry<'2025-01-01')]
    if len(Vb)<20 or len(Db)<20: return dict(v=v,Dn=len(Db),Vn=len(Vb))
    G=Vb.G.values; cost=(Vb.G-Vb.R).values; act=Vb.R.sum()
    fl=np.array([((np.where(rng.random(len(G))<0.5,1,-1)*G)-cost).sum() for _ in range(1000)])
    yrs=Vb.groupby(Vb.entry.dt.year).R.sum(); cum=(Vb.R*37.5).cumsum()
    r=dict(v=v,Dn=len(Db),DmeanR=round(Db.R.mean(),4),Dt=round(mct(Db),2),Vn=len(Vb),VmeanR=round(Vb.R.mean(),4),VgrossR=round(Vb.G.mean(),4),Vt=round(mct(Vb),2),
           VsmeanR=round(Vs.R.mean(),4),twin_p=float((fl>=act).mean()),Vyears_pos=int((yrs>0).sum()),tpy=round(len(Vb)/4,1),
           net37=round(float(Vb.R.sum()*37.5),1),maxDD37=round(float((cum.cummax()-cum).max()),1),PF=round(float(Vb.R[Vb.R>0].sum()/max(1e-9,-Vb.R[Vb.R<0].sum())),3))
    r['p_raw']=0.5*math.erfc(r['Vt']/math.sqrt(2)); return r
if __name__=='__main__':
    X={}; P={}
    for p in ['EURUSD','USDJPY','AUDUSD','USDCAD','USDCHF','NZDUSD']: X[p]=prep(p); P[p]=X[p][:3]
    idx={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in MAP}
    US=dclose('US500'); EQ={p:dclose(MAP[p][0]) for p in MAP}
    mondays=pd.date_range('2016-02-01','2024-12-23',freq='W-MON')
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c19',exist_ok=True)
    for N in (20,60):
        REL={}
        for p in MAP:
            j=pd.concat([np.log(EQ[p]),np.log(US)],axis=1,keys=['f','u']).dropna()
            rel=(j.f.diff(N)-j.u.diff(N)); REL[p]=pd.DataFrame(dict(rel=rel,sd=rel.rolling(52*5,min_periods=100).std()))
        for d in ('rebalance','follow'):
            for f in ('none','big'):
                for unit in ('EUR1','ALL3'):
                    pairs=['EURUSD'] if unit=='EUR1' else list(MAP)
                    res={}
                    for st in (False,True):
                        out=[]
                        for mo in mondays:
                            fri=mo-pd.Timedelta(days=3)
                            for p in pairs:
                                R=REL[p]; R=R[R.index<=fri]
                                if not len(R) or (fri-R.index[-1]).days>4: continue
                                r=R.iloc[-1]
                                if not np.isfinite(r.rel) or r.rel==0: continue
                                if f=='big' and not (np.isfinite(r.sd) and abs(r.rel)>=r.sd): continue
                                side=int(np.sign(r.rel))*MAP[p][1]
                                if d=='follow': side=-side
                                t0=mo+pd.Timedelta(hours=7); t1=mo+pd.Timedelta(days=4,hours=19,minutes=45); I=idx[p]
                                if t0 not in I.index or t1 not in I.index: continue
                                tr=leg(P,X,p,int(I[t0]),int(I[t1]),side,st)
                                if tr: out.append(tr)
                        res[st]=pd.DataFrame(out).sort_values('entry').reset_index(drop=True)
                    v=f'N{N}_{d}_{f}_{unit}'; res[False].to_csv(f'{B}/results/c19/C19_ledger_{v}.csv',index=False)
                    r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=3; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C19_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
