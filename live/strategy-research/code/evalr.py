import pandas as pd, numpy as np
out=pd.read_pickle('results.pkl')
rng=np.random.default_rng(12)
def per(df,a,b):
    t=df[(df.status=='filled')&(df.entry_time>=a)&(df.entry_time<b)]; return t
rows=[]
for (h,tag),df in out.items():
    if len(df)==0: print(h,tag,'no signals'); continue
    df=df.copy(); df['entry_time']=pd.to_datetime(df.entry_time)
    A0='2015-01-01' if h=='H3' else '2010-01-01'
    A=per(df,A0,'2018-01-01'); B=per(df,'2018-01-01','2025-01-01'); AB=pd.concat([A,B])
    inf=((df.status=='size_infeasible')&(df.entry_time>=A0)&(df.entry_time<'2025-01-01')).sum()
    r=AB.R.values; t=r.mean()/r.std(ddof=1)*np.sqrt(len(r)) if len(r)>1 else np.nan
    yrs=AB.groupby(AB.entry_time.dt.year)
    ys=yrs.pnl_usd.sum()[yrs.size()>=3]
    # year-block bootstrap
    groups=[g.R.values for _,g in yrs]
    bs=[np.concatenate([groups[i] for i in rng.integers(0,len(groups),len(groups))]).mean() for _ in range(10000)]
    rows.append(dict(cand=h,cost=tag,nA=len(A),meanR_A=A.R.mean(),nB=len(B),meanR_B=B.R.mean(),n=len(r),meanR=r.mean(),t=t,
        boot_lo=np.percentile(bs,2.5),pos_years=f"{(ys>0).sum()}/{len(ys)}",infeasible=inf,
        net_usd=AB.pnl_usd.sum(),usd_per_month=AB.pnl_usd.sum()/((pd.Timestamp('2025-01-01')-pd.Timestamp(A0)).days/30.44),
        cost_per_trade=(AB.fixed_usd-AB.swap_usd).mean(), win=(AB.pnl_usd>0).mean()))
res=pd.DataFrame(rows); pd.set_option('display.width',250)
print(res.round(3).to_string())
res.to_csv('summary.csv',index=False)
