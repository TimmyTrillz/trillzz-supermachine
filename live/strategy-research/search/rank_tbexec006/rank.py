"""TB-EXEC-006: rank recovered FX candidates on five separate axes with challenge_sim V4 (seen data only, 2025-26 sealed).
Ledgers: B23 (b23_core, exact B parity), B24/B22 (forward_b parity ledgers, B's code at fx_costs base), C12/C20/C22 (thread-c lane
ledgers), CVM (Search A independent rebuild, EXEC mode, 2015-24, R = net $ / $40). Challenge window: 2018-24 block bootstrap."""
import sys, numpy as np, pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/shared'); import challenge_sim as CS
C='/mnt/project-files/strategy-research/thread-c/results/'
def L(df,e,x,r): return pd.DataFrame({'entry':pd.to_datetime(df[e]),'exit':pd.to_datetime(df[x]),'R':df[r].astype(float),'mae':np.nan})
b=pd.read_pickle('/home/claude/b23_base.pkl'); P=pd.read_csv('/mnt/project-files/strategy-research/shared/forward/PARITY_B_LEDGER_2010_2024.csv')
cv=pd.read_csv('/mnt/project-files/strategy-research/search/cvm_rebuild/CVM_REBUILD_EXEC_2015_2024.csv'); cv['R']=cv.net/40.0
CAND={'B23 US-news follow 10d':L(b,'entry_t','exit_t','R'),
      'B24 CB rate-change 10d':L(P[P.candidate=='FWD-B24'],'entry','exit','R'),
      'B22 CPI straddle 60m':L(P[P.candidate=='FWD-B22'],'entry','exit','R'),
      'C12 range-shock follow 3d':L(pd.read_csv(C+'c12/C12_ledger_FX7_m2.5_any_follow_T3.csv'),'entry','exit','R'),
      'C20 news big-day follow 3d':L(pd.read_csv(C+'c20/C20_ledger_FX7_k1.5_news_follow_T3.csv'),'entry','exit','R'),
      'C22 US500-mom contrarian FX wk':L(pd.read_csv(C+'c22/C22_ledger_US500_N60_contrarian_big.csv'),'entry','exit','R'),
      'CVM monthly carry/value/mom':L(cv,'entry_t','exit_t','R')}
rows=[]
for k,t in CAND.items():
    t=t.dropna(subset=['R']).sort_values('entry'); E=t[t.entry<'2018']; V=t[(t.entry>='2018')&(t.entry<'2025')]
    st=lambda x:(len(x),x.R.mean(),x.R.mean()/x.R.std()*np.sqrt(len(x)) if len(x)>2 else np.nan)
    nE,mE,tE=st(E); nV,mV,tV=st(V); ts=CS.trade_stats(V)
    r=dict(candidate=k,early_period=f'{E.entry.min():%Y}-2017' if len(E) else 'none',early_n=nE,early_meanR=mE,early_t=tE,
           V_n=nV,V_meanR=mV,V_t=tV,V_trades_per_yr=ts['trades_per_year'],V_usd_per_yr_at_37_50=mV*37.5*ts['trades_per_year'],V_maxDD_R=ts['maxdd_R_closed'])
    for h in (365,1095):
        for inact in ('strict','maintenance'):
            s=CS.bootstrap(V,37.5,horizon=h,n=300,seed=1,inactivity=inact)
            r[f'pass_{h}_{inact}']=s['combined_pass']; r[f'breach_{h}_{inact}']=s['breach']
            if inact=='maintenance': r[f'reward14d_{h}']=s['reward_eligible_14d']; r[f'exp_net_after_fee_{h}']=s['exp_net_after_fee']; r[f'median_days_funded_{h}']=s['median_days_to_funded']
    rows.append(r); print(k,{a:(round(b_,3) if isinstance(b_,float) else b_) for a,b_ in r.items() if a!='candidate'},flush=True)
R=pd.DataFrame(rows); R.round(4).to_csv('RANK_TBEXEC006_FX_CANDIDATES.csv',index=False)
