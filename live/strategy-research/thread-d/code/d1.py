"""Thread D batch D1 runner (PREREG_D1_PORTFOLIO_20261212.md)."""
import sys, json, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/shared'); import challenge_sim as CS
B='/mnt/project-files/strategy-research/thread-d'
L=pd.concat([pd.read_csv(f'{B}/components/US13_components.csv'),pd.read_csv(f'{B}/components/EVENTS_K1_components.csv')],ignore_index=True)  # fixed 13:40: duplicate index labels made combine() return unaccepted rows
L['entry']=pd.to_datetime(L.entry,format='mixed'); L['exit']=pd.to_datetime(L.exit,format='mixed')
PRI={'K1_GAPFOLLOW':0,'E1_PREFOMC':1,'K2_PEAD':2,'K3_BRK100':3,'CTL_MON':3,'K3_BRK200':3}
def combine(comps,cost,start,end,maxopen=4):
    t=L[L.comp.isin(comps)&(L.cost==cost)&(L.entry>=start)&(L.entry<end)].copy()
    t['p']=t.comp.map(PRI); t=t.sort_values(['entry','p']); busy={}; keep=[]
    for r in t.itertuples():
        busy={k:v for k,v in busy.items() if v>r.entry}
        if r.sym in busy or len(busy)>=maxopen: continue
        busy[r.sym]=r.exit; keep.append(r.Index)
    return t.loc[keep].reset_index(drop=True) if keep else t.iloc[:0]
def mct(df):
    mu=df.R.mean(); g=(df.R-mu).groupby(df.entry.dt.to_period('M')).sum(); se=np.sqrt((g**2).sum())/len(df); return mu/se
def score(comps,cost,start,end,n=1000,risks=((37.5,4),(25,6)),hz=(365,1095)):
    out=[]
    for risk,mo in risks:
        p=combine(comps,cost,start,end,mo)
        yrs=(pd.Timestamp(end)-pd.Timestamp(start)).days/365.25; cum=p.sort_values('exit').R.cumsum()
        base=dict(comps='+'.join(comps),cost=cost,window=f'{start[:4]}-{int(end[:4])-1}',risk=risk,n=len(p),mean_R=p.R.mean(),t_month=mct(p),
                  trades_month=len(p)/yrs/12,net_usd=p.R.sum()*risk,net_usd_per_year=p.R.sum()*risk/yrs,maxdd_usd=float((cum.cummax()-cum).max()*risk),
                  comp_mean=json.dumps(p.groupby('comp').R.mean().round(3).to_dict()),comp_n=json.dumps(p.groupby('comp').size().to_dict()))
        for h in hz:
            b=CS.bootstrap(p[['entry','exit','R']],risk,h,n,maxopen=mo,keepalive=True); out.append(dict(base,horizon=h,**b))
    return out
if __name__=='__main__':
    from multiprocessing import Pool
    FULL=['K1_GAPFOLLOW','E1_PREFOMC','K2_PEAD','K3_BRK100']
    sets=[FULL]+[[c for c in FULL if c!=x] for x in FULL]+[[c if c!='K3_BRK100' else 'CTL_MON' for c in FULL]]
    jobs=[(s,c,w0,w1) for s in sets for c in ('base','stress') for (w0,w1) in (('2022-01-01','2025-01-01'),('2018-01-01','2025-01-01'))]
    with Pool(4) as pool: R=sum(pool.starmap(score,jobs),[])
    R=pd.DataFrame(R); R.to_csv(f'{B}/results/D1_scores.csv',index=False)
    # correlation of daily R (2018-24, base, unconstrained streams)
    t=L[(L.cost=='base')&(L.entry>='2018-01-01')]; dly=t.groupby([t.exit.dt.normalize(),'comp']).R.sum().unstack().fillna(0)
    dly.corr().round(3).to_csv(f'{B}/results/D1_daily_corr.csv'); print(dly.corr().round(2))
    pd.set_option('display.width',300)
    print(R[R.horizon==365][['comps','cost','window','risk','n','mean_R','t_month','trades_month','net_usd_per_year','maxdd_usd','pass_','breach','halted','unfinished','median_days_to_funded','exp_net_per_attempt']].round(3).to_string())
