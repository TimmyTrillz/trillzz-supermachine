import pandas as pd,challenge_sim as c
s=pd.Timestamp("2024-01-02")
def trade(i):return (s+pd.Timedelta(hours=i),s+pd.Timedelta(hours=i+1),1,0)
def prep(t):return c._prep(pd.DataFrame(t,columns=['entry','exit','R','mae']))
print('one day three profitable closes',c._phase(prep([trade(i) for i in (1,3,5)]),25,0,start=s,end=s+pd.Timedelta(days=5),funded=True,reward='three_day')['rewards'])
print('post-cutoff adverse excursion',c._phase(prep([(s,s+pd.Timedelta(days=8),1,-9)]),25,400,start=s,end=s+pd.Timedelta(days=1)))
d=pd.read_csv('NEARMISS_CHALLENGE_SCORES_V3.csv')
for (h,m),g in d.groupby(['horizon','inactivity_mode']):
 r=g.loc[g.combined_pass.idxmax()]
 print(h,m,r['cand'],round(r.combined_pass*r.n_sims),r.n_sims,r.combined_ci)
