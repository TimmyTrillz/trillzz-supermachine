"""V4 rescore (TB-EXEC-003): every near-miss x {strict, exempt, maintenance, maintenance_fail5} x risk x horizon, n=300,
V window 2022-24 only, standard reward option. Writes the summary table and every start-level outcome (raw)."""
import pickle, sys, pandas as pd, numpy as np, time
from multiprocessing import Pool
sys.path.insert(0,'/mnt/project-files/strategy-research/shared')
import challenge_sim as C
OUT='/mnt/project-files/strategy-research/shared/'
SCEN={'strict':dict(inactivity='strict'),'exempt':dict(inactivity='exempt'),
      'maintenance':dict(inactivity='maintenance',maint_cost=0.50,maint_fail=0.0),
      'maintenance_fail5':dict(inactivity='maintenance',maint_cost=0.50,maint_fail=0.05)}
cand=pickle.load(open('/tmp/nearmiss_cand_v4.pkl','rb'))
jobs=[]
for name,(t,vs) in cand.items():
    tt=t[(t.entry>=vs)&(t.entry<'2025-01-01')][['entry','exit','R','mae','obs']].reset_index(drop=True)
    for sc in SCEN:
        for r in (25,37.5):
            for h in (365,1095): jobs.append((name,sc,r,h,tt))
def work(j):
    name,sc,r,h,tt=j
    df=C.bootstrap(tt,r,h,300,raw=True,reward='standard',**SCEN[sc])
    s=C.summarize(df); b=C.trade_stats(tt)
    row=dict(cand=name,scenario=sc,**b,risk=r,horizon=h,reward_option='standard',net_usd_per_trade=b['mean_R']*r,**s)
    keep=[c for c in ('sim','result','p1','days','cash','reward_eligible_14d','max_daily_loss','max_total_loss','equity_known',
          'stress_result','n_open_at_end','censored_floating','maint_trades','maint_failed','first_reward_eligible','days_to_first_reward') if c in df]
    raw=df[keep].copy(); raw.insert(0,'horizon',h); raw.insert(0,'risk',r); raw.insert(0,'scenario',sc); raw.insert(0,'cand',name)
    return row,raw
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='time':
        t0=time.time(); work(jobs[0]); print('one job s',time.time()-t0,len(jobs)); sys.exit()
    with Pool(4) as p: res=p.map(work,jobs,chunksize=1)
    pd.DataFrame([a for a,_ in res]).to_csv(OUT+'NEARMISS_CHALLENGE_SCORES_V4.csv',index=False)
    pd.concat([b for _,b in res]).to_csv(OUT+'NEARMISS_V4_START_LEVEL_OUTCOMES.csv.gz',index=False)
    print(len(res))
