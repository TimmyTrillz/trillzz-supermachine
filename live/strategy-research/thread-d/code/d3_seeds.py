import sys,pickle,numpy as np,pandas as pd
sys.path.insert(0,'/mnt/project-files/strategy-research/shared'); import challenge_sim as CS
sys.path.insert(0,'.'); import d1
from multiprocessing import Pool
c=pickle.load(open('/tmp/nearmiss_cand_v3.pkl','rb'))['A US13 weekly momentum N120|max5'][0]
W=c[(c.entry>='2022-01-01')&(c.entry<'2025-01-01')][['entry','exit','R']]
S={'A weekly mom max5 (A best 1-yr)':(W,5),'D1 full bot':(d1.combine(['K1_GAPFOLLOW','E1_PREFOMC','K2_PEAD','K3_BRK100'],'base','2022-01-01','2025-01-01',4)[['entry','exit','R']],4),
   'CTL always-long US13':(d1.combine(['CTL_MON'],'base','2022-01-01','2025-01-01',4)[['entry','exit','R']],4),'D1 kept K1+E1':(d1.combine(['K1_GAPFOLLOW','E1_PREFOMC'],'base','2022-01-01','2025-01-01',4)[['entry','exit','R']],4)}
def job(a):
    nm,seed=a; t,mo=S[nm]; s=CS.bootstrap(t,37.5,365,1000,seed,maxopen=mo,keepalive=True); return dict(cand=nm,seed=seed,pass_=s['combined_pass'],breach=s['breach'])
if __name__=='__main__':
    with Pool(4) as p: R=pd.DataFrame(p.map(job,[(n,s) for n in S for s in range(10)]))
    R.to_csv('/mnt/project-files/strategy-research/thread-d/results/D3_SEEDS_v4.csv',index=False)
    print(R.groupby('cand').agg(pass_mean=('pass_','mean'),pass_min=('pass_','min'),pass_max=('pass_','max'),breach=('breach','mean')).round(3))
