"""TB-EXEC-002 mandatory metrics for Search D bots (F37.5, max 4, A's guard limits)."""
import sys, numpy as np, pandas as pd
sys.path.insert(0,'.'); import d1, d2, dsim
from multiprocessing import Pool
B='/mnt/project-files/strategy-research/thread-d'
BOTS={'D1_full':['K1_GAPFOLLOW','E1_PREFOMC','K2_PEAD','K3_BRK100'],'D1_kept(K1+E1)':['K1_GAPFOLLOW','E1_PREFOMC'],
      'control_swap':['K1_GAPFOLLOW','E1_PREFOMC','K2_PEAD','CTL_MON'],'K1_only':['K1_GAPFOLLOW'],'E1_only':['E1_PREFOMC'],'K2_only':['K2_PEAD'],'K3_only':['K3_BRK100'],'CTL_only':['CTL_MON']}
def job(a):
    bot,cost,keep=a; tr=d1.combine(BOTS[bot],cost,'2022-01-01','2025-01-01',4); yrs=3.0
    w=tr.R[tr.R>0].sum(); l=-tr.R[tr.R<0].sum(); risk=37.5
    dl=tr.groupby(tr.exit.dt.normalize()).R.sum(); cum=tr.sort_values('exit').R.cumsum()
    base=dict(bot=bot,cost=cost,keepalive=keep,n=len(tr),trades_month=len(tr)/yrs/12,trades_year=len(tr)/yrs,mean_R=tr.R.mean(),
              net_usd_year=tr.R.sum()*risk/yrs,profit_factor=w/l if l>0 else np.nan,worst_day_usd=float(dl.min()*risk),maxdd_usd=float((cum.cummax()-cum).max()*risk))
    b=dsim.boot(tr[['entry','exit','R','sym']],d2.RULES['F37.5'],d2.MO,365,1000,0,keep=keep,ka_cost_R=0.25/37.5)
    return dict(base,**b)
if __name__=='__main__':
    jobs=[(b,c,k) for b in BOTS for c in ('base','stress') for k in (True,False)]
    with Pool(4) as p: R=pd.DataFrame(p.map(job,jobs))
    R.to_csv(f'{B}/results/D_REPORT_TBEXEC002.csv',index=False); pd.set_option('display.width',300)
    print(R.round(3).to_string())
