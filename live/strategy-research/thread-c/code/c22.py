"""C22 cross-asset momentum into FX. PREREG_C22_CROSS_ASSET_MOMENTUM_FX_20261212.md"""
import numpy as np, pandas as pd, os, sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, B, stats
from c9 import load
from c18 import leg
UNITS={'US500':{'AUDUSD':1,'NZDUSD':1,'USDJPY':1,'AUDJPY':1,'CADJPY':1,'EURJPY':1},'XAUUSD':{'AUDUSD':1,'NZDUSD':1,'USDCAD':-1}}
def dclose(df):
    d=df[df.index.weekday<5]; return d.close.groupby(d.index.normalize()).last()
if __name__=='__main__':
    need=sorted(set(k for u in UNITS.values() for k in u)|{'USDCHF'}); X={}; P={}
    for p in need: X[p]=prep(p); P[p]=X[p][:3]
    idx={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in need}
    DRV={s:np.log(dclose(load(s)[0])) for s in UNITS}
    mondays=pd.date_range('2010-03-01','2024-12-23',freq='W-MON')
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c22',exist_ok=True)
    for drv,unit in UNITS.items():
        for N in (20,60):
            mom=DRV[drv].diff(N); sd=mom.rolling(260,min_periods=150).std()
            for d in ('follow','contrarian'):
                for f in ('none','big'):
                    res={}
                    for st in (False,True):
                        out=[]
                        for mo in mondays:
                            fri=mo-pd.Timedelta(days=3); M=mom[mom.index<=fri]
                            if not len(M) or (fri-M.index[-1]).days>4: continue
                            v=M.iloc[-1]; s_=sd.asof(fri)
                            if not np.isfinite(v) or v==0: continue
                            if f=='big' and not (np.isfinite(s_) and abs(v)>=s_): continue
                            s=int(np.sign(v))*(1 if d=='follow' else -1)
                            t0=mo+pd.Timedelta(hours=7); t1=mo+pd.Timedelta(days=4,hours=19,minutes=45)
                            for p,sg in unit.items():
                                I=idx[p]
                                if t0 not in I.index or t1 not in I.index: continue
                                tr=leg(P,X,p,int(I[t0]),int(I[t1]),s*sg,st)
                                if tr: out.append(tr)
                        res[st]=pd.DataFrame(out).sort_values('entry').reset_index(drop=True)
                    vname=f'{drv}_N{N}_{d}_{f}'; res[False].to_csv(f'{B}/results/c22/C22_ledger_{vname}.csv',index=False)
                    r=stats(vname,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C22_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
