import numpy as np, pandas as pd, json, itertools
import search_b11 as S
from families import atr
from search_pooled import portfolio
SYMS=['XAUUSD','XAGUSD']; DS,VS,VE=pd.Timestamp('2010-01-01'),pd.Timestamp('2018-01-01'),pd.Timestamp('2025-01-01')
def gen(d):
    c=d.c; out=[]; sd=c.pct_change(fill_method=None).rolling(20).std(); r5=c.pct_change(5,fill_method=None)
    for N in (100,200):
        tr=np.sign(c.pct_change(N,fill_method=None)); sma=c.rolling(N).mean(); tr=tr.where(np.sign(c-sma)==tr,0)
        trig={}
        for z in (0.5,1.0,1.5): trig[f'z{z}']=(r5*tr< -z*sd*np.sqrt(5))
        for x in (3,5): trig[f'x{x}']=((tr>0)&(c<=c.rolling(x).min()))|((tr<0)&(c>=c.rolling(x).max()))
        for pn,pb in trig.items():
            for k,T,side in itertools.product((1.0,1.5,2.0),(5,10,20),('long','both')):
                s=(tr*pb).fillna(0)
                if side=='long': s=s.clip(lower=0)
                out.append(dict(N=N,pb=pn,k=k,T=T,side=side),s,k,T) if False else out.append((dict(N=N,pb=pn,k=k,T=T,side=side),s,k,T))
    return out
def summ(r,tt):
    for st,x in tt.items():
        tag='s' if st else 'b'; et=pd.to_datetime(x[:,0]) if len(x) else pd.DatetimeIndex([]); R=x[:,2] if len(x) else np.zeros(0)
        for p,(lo,hi) in (('D',(DS,VS)),('V',(VS,VE))):
            m=(et>=lo)&(et<hi); n,mu,t=S.stats(R[m]); r[f'{p}_{tag}_n']=n; r[f'{p}_{tag}_mR']=mu; r[f'{p}_{tag}_t']=t
            if p=='V' and not st and n: r['V_pos_years']=int((pd.Series(R[m]).groupby(et[m].year).sum()>0).sum())
if __name__=='__main__':
    per={}; inf={}
    for s in SYMS:
        d,pk=S.get(s); A=atr(d); per[s]={}
        for p,sig,k,T in gen(d): per[s][json.dumps(p,sort_keys=True)]=S.runsig(d,pk,A,sig,k,T)
        # feasibility diagnostic
        for k in (1.0,1.5,2.0):
            cost,sx,_,_,_,u,_=pk[False]; sd_=(k*A); f=((sd_+cost+sx)*u<=S.BUD)
            for nm,(lo,hi) in (('D',(DS,VS)),('V',(VS,VE))):
                m=(d.index>=lo)&(d.index<hi); inf[(s,k,nm)]=round(float(f[m].mean()),3)
    print('feasible-day share',inf)
    rows=[]
    for key in per[SYMS[0]]:
        for s in SYMS:
            r=dict(sym=s,params=key); summ(r,per[s][key]); rows.append(r)
        pooled={st:(lambda acc: np.array([[e,0,R] for e,_,R in acc]) if acc else np.zeros((0,3)))(portfolio({s:per[s][key][st] for s in SYMS})) for st in (False,True)}
        r=dict(sym='METALS',params=key); summ(r,pooled); rows.append(r)
    L=pd.DataFrame(rows); L.to_csv('ledger_b14.csv',index=False); print(len(L),'variants')
    dp=L[(L.D_b_n>=60)&(L.D_b_mR>0)&(L.D_b_t>=2)]; print('D-passers',len(dp)); print(dp.to_string())
    print(L.describe()[['D_b_n','D_b_mR','D_b_t','V_b_n','V_b_mR','V_b_t']].to_string())
