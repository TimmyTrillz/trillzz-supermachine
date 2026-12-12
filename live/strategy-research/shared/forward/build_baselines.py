"""Historical baselines for the forward dashboard (seen data 2018-2024 only; never 2025-26). Writes FORWARD_BASELINES.csv.
C: thread-c frozen-variant ledgers (lane costs). B: forward_b --parity ledger (fx_costs v2 base, B's code). AFX1: batch 12 V summary."""
import os, numpy as np, pandas as pd
H=os.path.dirname(os.path.abspath(__file__)); C='/mnt/project-files/strategy-research/thread-c/results'
rows=[]
def add(cand,src,r,ent):
    m=(ent>='2018-01-01')&(ent<'2025-01-01'); x=r[m]; months=(pd.Timestamp('2025-01-01')-pd.Timestamp('2018-01-01')).days/30.44
    rows.append(dict(candidate=cand,source=src,period='2018-2024',n=len(x),mean_R=x.mean(),sd_R=x.std(),trades_per_month=len(x)/months))
for cand,f in (('FWD-C12','c12/C12_ledger_FX7_m2.5_any_follow_T3.csv'),('FWD-C20','c20/C20_ledger_FX7_k1.5_news_follow_T3.csv'),('FWD-C22','c22/C22_ledger_US500_N60_contrarian_big.csv')):
    L=pd.read_csv(os.path.join(C,f),parse_dates=['entry']); add(cand,'thread-c '+f,L.R,L.entry)
P=pd.read_csv(os.environ.get('PARITY_B',os.path.join(H,'PARITY_B_LEDGER_2010_2024.csv')),parse_dates=['entry'])
for cand,g in P.groupby('candidate'): add(cand,'forward_b --parity (B code, fx_costs v2 base)',g.R,g.entry)
# AFX1: batch 12 summary row (V 2018-24): n 78, mean +0.0688 R, t 0.636 -> sd = mean*sqrt(n)/t
n,mu,t=78,0.068808,0.63572; rows.append(dict(candidate='FWD-AFX1',source='LEDGER_BATCH12 X3 FX18 N250 z1.0 k3 T20 long, V summary',period='2018-2024',n=n,mean_R=mu,sd_R=mu*np.sqrt(n)/t,trades_per_month=n/(7*12)))
pd.DataFrame(rows).round(5).to_csv(os.path.join(H,'FORWARD_BASELINES.csv'),index=False); print(pd.DataFrame(rows).round(3).to_string())
