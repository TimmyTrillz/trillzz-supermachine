"""Reprice the best-net variant of C10-C22 with Search A's shared FX cost model (shared/costs/fx_costs.py)."""
import sys, os, numpy as np, pandas as pd
B=os.path.dirname(os.path.abspath(__file__))+'/..'; sys.path.insert(0,B+'/../shared/costs'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import fx_costs
from c9 import load
MULT={'C10':0.5,'C11':0.5,'C12':1.0,'C13':0.5,'C14':0.5,'C16':0.5,'C17':0.5,'C18':1.5,'C19':1.5,'C20':1.0,'C21':1.5,'C22':1.5}
ATR={}
def atr(p):
    if p not in ATR: ATR[p]=load(p)[1]
    return ATR[p]
rows=[]
for c,m in MULT.items():
    R=pd.read_csv(f'{B}/results/{c}_results.csv'); R=R[R.VmeanR.notna()]; best=R.sort_values('VmeanR',ascending=False).iloc[0]
    L=pd.read_csv(f'{B}/results/{c.lower()}/{c}_ledger_{best.v}.csv',parse_dates=['entry','exit'])
    V=L[(L.entry>='2018-01-01')&(L.entry<'2025-01-01')].copy()
    if 'pair' not in V: continue
    V['sym']=V.pair; pip=np.where(V.sym.str.endswith('JPY'),0.01,1e-4)
    V['stop_pips']=[m*atr(s).asof(e.normalize())/pp for s,e,pp in zip(V.sym,V.entry,pip)]
    V['cost_pips_charged']=(V.G-V.R)*V.stop_pips
    b=fx_costs.reprice(V,False); s=fx_costs.reprice(V,True)
    rows.append(dict(batch=c,variant=best.v,Vn=len(V),lane_meanR=round(V.R.mean(),4),shared_base_meanR=round(b.R.mean(),4),shared_stress_meanR=round(s.R.mean(),4),
                     lane_cost_pips=round(V.cost_pips_charged.mean(),2),shared_cost_pips=round(b.cost_pips_shared.mean(),2)))
    print(rows[-1],flush=True)
pd.DataFrame(rows).to_csv(f'{B}/results/C10_C22_SHARED_COST_REPRICE.csv',index=False)
print('source',fx_costs.SOURCE)
