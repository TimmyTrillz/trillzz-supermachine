import pickle, sys, pandas as pd, numpy as np
from multiprocessing import Pool
sys.path.insert(0,'/mnt/project-files/strategy-research/shared')
import challenge_sim as C
cand=pickle.load(open('/tmp/nearmiss_cand.pkl','rb'))
jobs=[]
for name,(t,vs) in cand.items():
    t=t[t.entry<'2025-01-01']
    for per,tt in (('V',t[t.entry>=vs]),('all',t)):
        if len(tt)>=20: jobs.append((name,per,tt))
def work(j):
    name,per,tt=j; r=pd.concat([C.report(tt,risks=(25,37.5),horizons=(365,1095),n=400,**kw).assign(mode=m) for m,kw in (('strict',{}),('lenient_open',{'open_is_active':True}),('keepalive',{'keepalive':True}))]); r.insert(0,'period',per); r.insert(0,'cand',name); return r
if __name__=='__main__':
    with Pool(4) as p: R=pd.concat(p.map(work,jobs))
    R.to_csv('/mnt/project-files/strategy-research/shared/NEARMISS_CHALLENGE_SCORES_V2.csv',index=False)
    pd.set_option('display.width',300); cols=['mode','cand','period','n','mean_R','trades_per_month','maxdd_R','risk','horizon','pass_','breach','halted','inactive','unfinished','median_days_to_funded','p_first_payout','exp_net_per_attempt']
    print(R[cols].sort_values(['mode','period','horizon','pass_'],ascending=[True,False,True,False]).round(2).to_string())
