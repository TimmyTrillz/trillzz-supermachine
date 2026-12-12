"""Score Search D's combined bots (thread-d/code/d_report.py BOTS, d1.combine, max 4 open, $37.50, V 2022-24) with challenge_sim V4.
Floating equity: K2/K3/CTL (multi-day, daily bars, D's 3-ATR stop distance and side) get timed daily observations (bar adverse
extreme, stamped bar date + 12h, bars entry..exit-1). K1 (intraday) and E1 (~23h index) have no excursion data:
  variant 'observed_partial' = K1/E1 floating unobserved (equity metrics reported, but flagged partial);
  variant 'bounded' = K1/E1 floating set to -1R from entry+1min (conservative bound: stop distance).
Inactivity: strict / exempt (hypothetical) / maintenance ($0.50) / maintenance_fail5. n=300 per row, seed 0."""
import sys, numpy as np, pandas as pd, json
sys.path.insert(0,'/mnt/project-files/strategy-research/thread-c/code'); import c2
sys.path.insert(0,'/mnt/project-files/strategy-research/thread-d/code'); import d1
sys.path.insert(0,'/mnt/project-files/strategy-research/search'); from families import atr
sys.path.insert(0,'/mnt/project-files/strategy-research/shared'); import challenge_sim as C
from multiprocessing import Pool
SRC='/mnt/project-files/strategy-research/data/mt5_newsymbols'; OUT='/mnt/project-files/strategy-research/shared/'
BOTS={'D1_full':['K1_GAPFOLLOW','E1_PREFOMC','K2_PEAD','K3_BRK100'],'D1_kept(K1+E1)':['K1_GAPFOLLOW','E1_PREFOMC'],
      'control_swap':['K1_GAPFOLLOW','E1_PREFOMC','K2_PEAD','CTL_MON'],'K1_only':['K1_GAPFOLLOW'],'E1_only':['E1_PREFOMC'],
      'K2_only':['K2_PEAD'],'K3_only':['K3_BRK100'],'CTL_only':['CTL_MON']}
MULTI={'K2_PEAD','K3_BRK100','K3_BRK200','CTL_MON'}
ALL=pd.read_csv('/mnt/project-files/strategy-research/thread-d/components/ALL_components_with_mae.csv')
ALL['entry']=pd.to_datetime(ALL.entry,format='mixed'); ALL['exit']=pd.to_datetime(ALL.exit,format='mixed')
SIDE={(r.comp,r.cost,r.sym,r.entry):r.side for r in ALL.itertuples()}; MAE={(r.comp,r.cost,r.sym,r.entry):r.mae for r in ALL.itertuples()}
BARS={}
def bars(s):
    if s not in BARS: d=c2.load(SRC,s); BARS[s]=(d,atr(d).values)
    return BARS[s]
def obs(r,variant):
    if r.comp in MULTI:
        d,A=bars(r.sym); idx=d.index; i=idx.get_indexer([r.entry])[0]; j=idx.get_indexer([r.exit])[0]
        if i<1 or j<i: return []
        side=SIDE.get((r.comp,r.cost,r.sym,r.entry),1.0); sd=3*A[i-1]; ent=d.o.values[i]
        return [(idx[q]+pd.Timedelta(hours=12),max(-1.0,min(0.0,((d.l.values[q]-ent) if side>0 else (ent-d.h.values[q]))/sd))) for q in range(i,j)]
    return [(r.entry+pd.Timedelta(minutes=1),-1.0)] if variant=='bounded' else []
SCEN={'strict':dict(inactivity='strict'),'exempt':dict(inactivity='exempt'),
      'maintenance':dict(inactivity='maintenance',maint_cost=0.50),'maintenance_fail5':dict(inactivity='maintenance',maint_cost=0.50,maint_fail=0.05)}
def ledger(bot,cost,variant):
    t=d1.combine(BOTS[bot],cost,'2022-01-01','2025-01-01',4).copy()
    t['mae']=[MAE.get((r.comp,r.cost,r.sym,r.entry),np.nan) for r in t.itertuples()]
    t['obs']=[obs(r,variant) for r in t.itertuples()]; return t
def work(a):
    bot,cost,variant,sc,h,t=a
    df=C.bootstrap(t[['entry','exit','R','mae','obs']],37.5,h,300,raw=True,maxopen=4,reward='standard',**SCEN[sc])
    s=C.summarize(df); b=C.trade_stats(t[['entry','exit','R','mae']])
    part=bool(t.comp.isin(['K1_GAPFOLLOW','E1_PREFOMC']).any()) and variant=='observed_partial'
    if part:
        for k in ('max_daily_equity_loss_p95','max_total_equity_loss_p95'): s[k]='unknown (K1/E1 unobserved)'
        s['equity_metrics']='partial: K1/E1 intraday floating unobserved'
    row=dict(bot=bot,comps='+'.join(BOTS[bot]),cost=cost,floating_variant=variant,scenario=sc,**b,risk=37.5,horizon=h,maxopen=4,
             net_usd_per_trade=b['mean_R']*37.5,**s)
    keep=[c for c in ('sim','result','p1','days','cash','reward_eligible_14d','max_daily_loss','max_total_loss','stress_result','n_open_at_end','maint_trades','maint_failed') if c in df]
    raw=df[keep].copy(); 
    for k,v in (('horizon',h),('scenario',sc),('floating_variant',variant),('cost',cost),('bot',bot)): raw.insert(0,k,v)
    return row,raw
if __name__=='__main__':
    L={}; jobs=[]; legs=[]
    for bot in BOTS:
        for cost in ('base','stress'):
            for v in ('observed_partial','bounded'):
                t=ledger(bot,cost,v); L[(bot,cost,v)]=t
                if v=='observed_partial': legs.append(t.assign(bot=bot,obs=[json.dumps([(str(a),round(float(b),4)) for a,b in o]) for o in t.obs]))
                for sc in SCEN:
                    for h in (365,1095): jobs.append((bot,cost,v,sc,h,t))
    print('jobs',len(jobs),flush=True)
    with Pool(4) as p: res=p.map(work,jobs,chunksize=1)
    pd.DataFrame([a for a,_ in res]).to_csv(OUT+'D_BOTS_CHALLENGE_SCORES_V4.csv',index=False)
    pd.concat([b for _,b in res]).to_csv(OUT+'D_BOTS_V4_START_LEVEL_OUTCOMES.csv.gz',index=False)
    pd.concat(legs).to_csv(OUT+'D_BOTS_V4_TRADE_LEDGERS.csv.gz',index=False)
    print('done')
