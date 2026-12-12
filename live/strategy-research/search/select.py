import pandas as pd, numpy as np
from scipy import stats as ss
L=pd.read_csv('ledger_daily.csv')
print('variants',len(L)); print(L[['D_b_n','D_b_mR','V_b_n','V_b_mR']].describe().round(3))
d1=L[(L.D_b_n>=40)&(L.D_b_mR>0)&(L.D_b_t>=2.0)].copy()
print('Stage1 D-pass:',len(d1)); print(d1.groupby(['sym','fam']).size().unstack(fill_value=0))
d1['p']=1-ss.norm.cdf(d1.V_b_t.fillna(-9))
m=len(d1); d1=d1.sort_values('p'); d1['rank']=np.arange(1,m+1); d1['bh']=d1.p<=0.10*d1['rank']/m
# BH: all up to largest rank satisfying
k=d1.loc[d1.bh,'rank'].max() if d1.bh.any() else 0
d1['bh_pass']=d1['rank']<=k
s2=d1[(d1.bh_pass)&(d1.V_b_mR>0)&(d1.V_s_mR>0)&(d1.V_b_n>=30)]
print('Stage2 candidates (before years/robustness):',len(s2))
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',120)
print(d1.head(25)[['sym','fam','params','D_b_n','D_b_mR','D_b_t','V_b_n','V_b_mR','V_b_t','V_s_mR','p']].round(3).to_string())
d1.to_csv('stage1.csv',index=False)
