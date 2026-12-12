import pickle, sys, pandas as pd, numpy as np
from multiprocessing import Pool
sys.path.insert(0,'/mnt/project-files/strategy-research/shared')
import challenge_sim as C
cand=pickle.load(open('/tmp/nearmiss_cand_v3.pkl','rb'))
jobs=[]
for name,(t,vs) in cand.items():
    tt=t[(t.entry>=vs)&(t.entry<'2025-01-01')][['entry','exit','R','mae']]
    for mode,kw in (('strict',{}),('keepalive',{'keepalive':True})):
        jobs.append((name,mode,kw,tt))
def work(j):
    name,mode,kw,tt=j
    r=C.report(tt,risks=(25,37.5),horizons=(365,1095),n=300,rewards=('standard',),**kw); r.insert(0,'inactivity_mode',mode); r.insert(0,'cand',name); return r
if __name__=='__main__':
    with Pool(4) as p: R=pd.concat(p.map(work,jobs))
    R.to_csv('/mnt/project-files/strategy-research/shared/NEARMISS_CHALLENGE_SCORES_V3.csv',index=False)
    print(len(R))
