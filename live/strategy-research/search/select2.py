import pandas as pd, numpy as np, sys
from scipy import stats as ss
f=sys.argv[1]; Dmin=int(sys.argv[2]); Vmin=int(sys.argv[3])
L=pd.read_csv(f)
d1=L[(L.D_b_n>=Dmin)&(L.D_b_mR>0)&(L.D_b_t>=2.0)].copy()
print('variants',len(L),'D-pass',len(d1)); print(d1.groupby([d1.columns[0],'fam']).size().unstack(fill_value=0))
d1['p']=1-ss.norm.cdf(d1.V_b_t.fillna(-9)); m=len(d1)
d1=d1.sort_values('p'); d1['rank']=np.arange(1,m+1)
k=d1.loc[d1.p<=0.10*d1['rank']/m,'rank'].max() if m else 0; k=0 if pd.isna(k) else k
d1['bh_pass']=d1['rank']<=k
ok=d1[d1.bh_pass&(d1.V_b_mR>0)&(d1.V_s_mR>0)&(d1.V_b_n>=Vmin)]
if 'V_pos_years' in ok: ok=ok[ok.V_pos_years>=4]
print('BH threshold rank',k,'-> stage-2 survivors',len(ok))
print('D-passers V mean R',d1[d1.V_b_n>=Vmin].V_b_mR.mean().round(4),'share>0',(d1[d1.V_b_n>=Vmin].V_b_mR>0).mean().round(3))
pd.set_option('display.width',250); pd.set_option('display.max_colwidth',110)
cols=[c for c in [d1.columns[0],'fam','params','D_b_n','D_b_mR','D_b_t','V_b_n','V_b_mR','V_b_t','V_s_mR','V_pos_years','p'] if c in d1]
print(d1.head(15)[cols].round(3).to_string())
d1.to_csv(f.replace('.csv','_stage1.csv'),index=False); ok.to_csv(f.replace('.csv','_survivors.csv'),index=False)
