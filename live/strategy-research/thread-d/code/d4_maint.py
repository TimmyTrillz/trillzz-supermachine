"""TB-EXEC-003: explicitly priced maintenance (keep-alive) trades vs the identical portfolio without them.
Maintenance trade: EURUSD 0.01 lot, opened after 45 idle days, held 2-5 min, closed. Cost per trade: spread 1.0 pip ($0.10)
+ commission $7/lot/side ($0.14 RT) + slippage 0.3 pip/side ($0.06) = $0.30 base (stress x2), plus a random 2-5 min price
move (sd 2 pips = $0.20). Execution failure: each attempt fails with prob pf (requote, disconnect, market closed); retry
the next weekday. If 60 days pass with no completed trade, the account is deactivated (inactivity fail).
Scenarios: STRICT (no maintenance, 60-day rule), EXEMPT (hypothetical: no inactivity rule), MAINT pf=0/5%/30%, base and stress cost."""
import sys, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/shared'); import challenge_sim as CS
sys.path.insert(0,'.'); import d1, d2, dsim
from multiprocessing import Pool
B='/mnt/project-files/strategy-research/thread-d'; RISK=37.5
def maint(tr,start,end,rng,pf,cost_usd):
    e=np.sort(tr.entry.values); add=[]; last=start; nfail=0
    for x in list(e)+[end]:
        while (x-last)/np.timedelta64(1,'D')>45:
            t=np.busday_offset((last+np.timedelta64(45,'D')).astype('datetime64[D]'),0,roll='forward').astype('datetime64[ns]')+np.timedelta64(10,'h')
            ok=False
            while t<min(x,end):
                if rng.random()>=pf: ok=True; break
                nfail+=1; t=np.busday_offset(t.astype('datetime64[D]'),1,roll='forward').astype('datetime64[ns]')+np.timedelta64(10,'h')
            if not ok: break
            pnl=-cost_usd+rng.normal(0,0.20); add.append((t,t+np.timedelta64(3,'m'),pnl/RISK,'MAINT')); last=t
        last=max(last,x)
    k=pd.DataFrame(add,columns=['entry','exit','R','sym']) if add else tr.iloc[:0]
    return pd.concat([tr,k]).sort_values('entry').reset_index(drop=True),len(add),nfail
def run(a):
    bot,cost,scen,pf,cmult=a; tr=d1.combine(REPORT_BOTS[bot],cost,'2022-01-01','2025-01-01',4)[['entry','exit','R','sym']]
    rng=np.random.default_rng(7); rows=[]; dsim.MTOT[:]=[0,0,0.0]
    st=np.datetime64('2040-01-01'); en=st+np.timedelta64(365,'D')
    for _ in range(1000):
        s=CS.resample(tr,365,3,rng)[['entry','exit','R','sym']]
        m=(pf,0.30*cmult,rng) if scen.startswith('MAINT') else None
        rows.append(dsim.challenge(s,d2.RULES['F37.5'],lambda r:4,st,en,inactivity=(scen!='EXEMPT'),maint=m))
    df=pd.DataFrame(rows); r=df.result; N=len(df)
    return dict(bot=bot,cost=cost,scenario=scen,p_fail=pf,maint_cost_usd=0.30*cmult if scen.startswith('MAINT') else 0,
                maint_trades_per_sim=dsim.MTOT[0]/N,failed_attempts_per_sim=dsim.MTOT[1]/N,maint_cost_per_sim_usd=dsim.MTOT[2]/N,
                p1=(~r.str.startswith('P1_')).mean(),pass_=(r=='PASS').mean(),breach=r.str.endswith('breach').mean(),inactive=r.str.endswith('inactive').mean(),
                unresolved=r.str.endswith('open').mean(),median_days=df.days.median(),exp_net=df.payouts.mean()-32.99)
REPORT_BOTS={'D1_full':['K1_GAPFOLLOW','E1_PREFOMC','K2_PEAD','K3_BRK100'],'K3_only':['K3_BRK100'],'CTL_only':['CTL_MON'],'S1':['K1_GAPFOLLOW','E1_PREFOMC']}
if __name__=='__main__':
    J=[]
    for bot in REPORT_BOTS:
        for cost in ('base',):
            J+=[(bot,cost,'STRICT',0,1),(bot,cost,'EXEMPT',0,1),(bot,cost,'MAINT_ideal',0,1),(bot,cost,'MAINT_pf5',0.05,1),(bot,cost,'MAINT_pf30_stresscost',0.30,2)]
    with Pool(4) as p: R=pd.DataFrame(p.map(run,J))
    R.to_csv(f'{B}/results/D4_MAINTENANCE.csv',index=False); pd.set_option('display.width',300); print(R.round(3).to_string())
