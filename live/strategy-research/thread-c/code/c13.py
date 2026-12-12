"""C13 daily fix USD pattern. PREREG_C13_DAILY_FIX_USD_PATTERN_20261212.md"""
import numpy as np, pandas as pd, os, sys
from zoneinfo import ZoneInfo
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, trade, B, FX7, stats
FIX={'LDN':(ZoneInfo('Europe/London'),16,0),'ECB':(ZoneInfo('Europe/Berlin'),14,15)}
def run(P,X,p,fix,leg,W,dayset,stress):
    df=X[p][0]; ts=df.index.values; usd_side=-1 if p.endswith('USD') else 1   # long USD
    tz,H,M=FIX[fix]; days=pd.DatetimeIndex(sorted(set(df.index.normalize()))); days=days[days.weekday<5]
    if dayset=='xme':
        me=set(); s=pd.Series(days,index=days)
        for _,g in s.groupby([days.year,days.month]): me.update(g.index[-2:])
        days=pd.DatetimeIndex([d for d in days if d not in me])
    out=[]
    for d in days:
        f=pd.Timestamp(year=d.year,month=d.month,day=d.day,hour=H,minute=M,tz=tz).tz_convert('UTC').tz_localize(None)
        if leg=='pre': t0=f-pd.Timedelta(hours=W); t1=f; side=usd_side
        else:
            t0=f+pd.Timedelta(minutes=15); t0=t0.ceil('15min'); t1=t0+pd.Timedelta(hours=W); side=-usd_side
        i=np.searchsorted(ts,np.datetime64(t0)); j=np.searchsorted(ts,np.datetime64(t1))
        if i>=len(ts) or j>=len(ts) or ts[i]!=np.datetime64(t0) or ts[j]!=np.datetime64(t1): continue
        tr=trade(P,p,i,side,j,stress)
        if tr: out.append(tr)
    return out
if __name__=='__main__':
    X={}; P={}
    for p in FX7: X[p]=prep(p); P[p]=X[p][:3]
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c13',exist_ok=True)
    for fix in FIX:
        for leg in ('pre','post'):
            for W in (1,2):
                for ds in ('all','xme'):
                    res={}
                    for st in (False,True):
                        tl=[]
                        for p in FX7: tl+=run(P,X,p,fix,leg,W,ds,st)
                        res[st]=pd.DataFrame(tl).sort_values('entry').reset_index(drop=True)
                    v=f'{fix}_{leg}_W{W}_{ds}'; res[False].to_csv(f'{B}/results/c13/C13_ledger_{v}.csv',index=False)
                    r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C13_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
