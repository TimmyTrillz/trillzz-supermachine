import sys, os, importlib.util, numpy as np, pandas as pd
B='/mnt/project-files/strategy-research/thread-c'; sys.path.insert(0,B+'/code'); sys.path.insert(0,'/mnt/project-files/strategy-research/shared/costs')
from c9 import load
def mod(path,name):
    sp=importlib.util.spec_from_file_location(name,path); m=importlib.util.module_from_spec(sp); sp.loader.exec_module(m); return m
C='/mnt/project-files/strategy-research/shared/costs/'
v2=mod(C+'fx_costs_v2_20261212.py','fxv2'); import fx_costs as v3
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
    d=dict(batch=c,variant=best.v,Vn=len(V),lane_meanR=V.R.mean())
    for nm,M in (('v2',v2),('v3',v3)):
        for t in ('low','base','stress'):
            r=M.reprice(V,tier=t); x=r.R; d[f'{nm}_{t}']=x.mean(); d[f'{nm}_{t}_t']=x.mean()/x.std()*np.sqrt(len(x))
    rows.append(d); print({k:(round(v,3) if isinstance(v,float) else v) for k,v in d.items()},flush=True)
pd.DataFrame(rows).round(4).to_csv('/home/claude/sens/C_V3_SENS.csv',index=False)
