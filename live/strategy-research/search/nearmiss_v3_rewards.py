import pickle, sys, pandas as pd
from multiprocessing import Pool
sys.path.insert(0,'/mnt/project-files/strategy-research/shared')
import challenge_sim as C
cand=pickle.load(open('/tmp/nearmiss_cand_v3.pkl','rb'))
pick=['A US13 long breakout N200 20d|max2','A US13 weekly momentum N120|max2','C C2 portfolio (dry run, 2 of 3 parts)|as-built']
def work(a):
    name,rw=a; t,vs=cand[name]; tt=t[(t.entry>=vs)&(t.entry<'2025-01-01')][['entry','exit','R','mae']]
    r=C.report(tt,risks=(37.5,),horizons=(1095,),n=300,rewards=(rw,),keepalive=True); r.insert(0,'cand',name); return r
if __name__=='__main__':
    with Pool(4) as p: R=pd.concat(p.map(work,[(n,rw) for n in pick for rw in ('standard','three_day','on_demand')]))
    R.to_csv('/mnt/project-files/strategy-research/shared/NEARMISS_REWARD_OPTIONS_V3.csv',index=False)
    print(R[['cand','reward_option','combined_pass','reward_eligible_14d','exp_cash_if_rewards_paid','exp_net_after_fee']].round(3).to_string(index=False))
