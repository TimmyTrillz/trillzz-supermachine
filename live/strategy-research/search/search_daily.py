import numpy as np, pandas as pd, json, pickle, sys
from multiprocessing import Pool
from runner import prep, run_variant, summarize, Dd
from families import gen_daily
SYMS=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP','XAGUSD','US500','US30','DE40']
def work(sym):
    P=prep(sym); d=P[0]
    drivers={k:Dd[k] for k in ('XAUUSD','USDJPY','EURUSD') if k!=sym}
    vs,A=gen_daily(d,drivers)
    rows=[]
    for fam,params,sig,k,m,T in vs:
        trs,ninf=run_variant(sym,P,fam,params,sig,k,m,T,A)
        s=summarize(sym,trs,d.index)
        r=dict(sym=sym,fam=fam,params=json.dumps(params,sort_keys=True),n_infeasible=int(ninf))
        for key,(n,mu,t) in s.items(): r[key+'_n']=n; r[key+'_mR']=mu; r[key+'_t']=t
        rows.append(r)
    return rows
if __name__=='__main__':
    with Pool(4) as p: res=p.map(work,SYMS)
    L=pd.DataFrame([r for rr in res for r in rr])
    L.to_csv('/home/claude/research/s2/ledger_daily.csv',index=False)
    print(len(L),'variants'); print(L.groupby('sym').size().to_dict())
