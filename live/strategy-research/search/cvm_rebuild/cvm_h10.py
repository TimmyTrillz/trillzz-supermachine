"""Search A independent rebuild of CVM on FRED H.10 noon rates (thread-c/data/fred_h10), following the sealed prereg text
(OPUS 1, seal 99d60a5a): month-end close fills, stop = $40 incl. round-trip cost checked on daily closes, carry accrual on notional
(0 if a rate is missing), markup = OPUS's published per-night table, spread table + 0.3 pip/side + $0.14. Rates/CPI = OPUS inputs
history (CPI already lagged per the prereg). Own code; compares with OPUS's published totals by period and by currency."""
import os, sys, numpy as np, pandas as pd
H='/mnt/project-files/strategy-research/thread-c/data/fred_h10/'
SER={'AUD':('DEXUSAL',False),'NZD':('DEXUSNZ',False),'GBP':('DEXUSUK',False),'JPY':('DEXJPUS',True),'CHF':('DEXSZUS',True),'CAD':('DEXCAUS',True),'EUR':('DEXUSEU',False)}
PAIR={'AUD':'AUDUSD','NZD':'NZDUSD','GBP':'GBPUSD','JPY':'USDJPY','CHF':'USDCHF','CAD':'USDCAD','EUR':'EURUSD'}
SPREAD={'EURUSD':1.0,'AUDUSD':1.2,'GBPUSD':1.4,'NZDUSD':1.6,'USDJPY':1.0,'USDCHF':1.5,'USDCAD':1.5}
MARKUP={'EURUSD':0.085,'AUDUSD':0.425,'GBPUSD':0.12,'NZDUSD':0.195,'USDJPY':0.035,'USDCHF':0.045,'USDCAD':0.06}
CUR=[c for c in ['AUD','NZD','GBP','JPY','CHF','CAD','EUR'] if os.path.exists(H+f'fred_{SER[c][0]}.csv')]
def pip(p): return 0.01 if p.endswith('JPY') else 0.0001
PX={}
for c in CUR:
    d=pd.read_csv(H+f'fred_{SER[c][0]}.csv',parse_dates=['observation_date']).dropna(); d=d[d.iloc[:,1].astype(str).str.strip()!='.']
    s=pd.Series(d.iloc[:,1].astype(float).values,index=d.observation_date); s=s[s.index<='2024-12-31']; PX[c]=s   # pair price as MT5 quotes it
inp=pd.read_csv('/mnt/project-files/strategy-research/search/cvm_rebuild/cvm_inputs_history_to_2024.csv'); inp['month']=pd.PeriodIndex(inp.month,freq='M'); inp=inp.set_index('month')
ME={c:PX[c].groupby(PX[c].index.to_period('M')).apply(lambda x:(x.index[-1],x.iloc[-1])) for c in CUR}
def S(c,k):   # USD per foreign unit at month-end k
    if k not in ME[c].index: return None
    p=ME[c][k][1]; return 1/p if SER[c][1] else p
def scale(v):
    n=len(v)
    if n<2: return {}
    r=pd.Series(v).rank(method='average'); return {k:(r[k]-(n+1)/2)/((n-1)/2) for k in v}
def g(row,col):
    v=row.get(col,np.nan); return None if pd.isna(v) else float(v)
def select(k,only=None):
    row=inp.loc[k]; row60=inp.loc[k-60] if (k-60) in inp.index else None; raw={'carry':{},'mom':{},'value':{}}
    for c in CUR:
        s=S(c,k)
        if s is None: continue
        if g(row,f'rate_{c}') is not None and g(row,'rate_USD') is not None: raw['carry'][c]=g(row,f'rate_{c}')-g(row,'rate_USD')
        s12=S(c,k-12)
        if s12: raw['mom'][c]=np.log(s/s12)
        s60=S(c,k-60)
        if s60 and row60 is not None and all(x is not None for x in (g(row,f'cpi_{c}'),g(row,'cpi_USD'),g(row60,f'cpi_{c}'),g(row60,'cpi_USD'))):
            raw['value'][c]=-np.log((s*g(row,f'cpi_{c}')/g(row,'cpi_USD'))/(s60*g(row60,f'cpi_{c}')/g(row60,'cpi_USD')))
    R={k_:scale(v) for k_,v in raw.items()}; comb={}
    for c in CUR:
        if S(c,k) is None: continue
        av=[R[s][c] for s in R if c in R[s] and (only is None or s==only)]
        if len(av)>=(1 if only else 2): comb[c]=np.mean(av)
    cand=sorted([(c,v) for c,v in comb.items() if v!=0],key=lambda x:(-abs(x[1]),CUR.index(x[0])))[:3]
    return {c:(1 if v>0 else -1) for c,v in cand}
def run(smult=1.0,slip=0.3,mk=1.0,only=None):
    pos={}; mon={}; seg=[]
    for k in pd.period_range('1976-01','2024-11',freq='M'):
        sel=select(k,only)
        for c in list(pos):
            if sel.get(c)!=pos[c]['dir']: pos.pop(c)
        for c,d in sel.items():
            if c in pos: continue
            p=PAIR[c]; t0,P0=ME[c][k]; pv=0.10 if p.endswith('USD') else 1000*pip(p)/P0
            cp=SPREAD[p]*smult+2*slip+0.14/pv; sp=40.0/pv-cp; pd_=d if p.endswith('USD') else -d
            pos[c]=dict(dir=d,pd=pd_,stop=P0-pd_*sp*pip(p),open_cost=cp*pv,paid=False,t=t0)
        for c in list(pos):
            p=PAIR[c]; q=pos[c]; t0=ME[c][k][0] if q['paid'] or q['t']<ME[c][k][0] else q['t']
            t1=ME[c][k+1][0] if (k+1) in ME[c].index else PX[c].index[-1]
            w=PX[c][(PX[c].index>t0)&(PX[c].index<=t1)]; Ps=PX[c][t0]
            hit=np.nonzero((w.values<=q['stop']) if q['pd']>0 else (w.values>=q['stop']))[0]
            te,Pe=(w.index[hit[0]],w.values[hit[0]]) if len(hit) else ((w.index[-1],w.values[-1]) if len(w) else (t0,Ps))
            nights=(te-t0).days
            if p.endswith('USD'): gl=1000*(Pe-Ps); notional=1000*Ps; pve=0.10
            else: gl=1000*(Ps-Pe)/Pe; notional=1000.0; pve=1000*pip(p)/Pe
            row=inp.loc[k]; ri,ru=g(row,f'rate_{c}'),g(row,'rate_USD'); gap=(ri-ru)/100 if (ri is not None and ru is not None) else 0.0
            fixed=mk*MARKUP[p]*nights*pve+(0 if q['paid'] else q['open_cost']); q['paid']=True
            net=q['dir']*(gl+notional*gap*nights/365)-fixed; mon[k]=mon.get(k,0)+net; seg.append((k,c,net))
            if len(hit): pos.pop(c)
        mon.setdefault(k,0.0)
    return pd.Series(mon),pd.DataFrame(seg,columns=['k','cur','net'])
def per(m,a,b):
    x=m[(m.index>=pd.Period(f'{a}-01','M'))&(m.index<=pd.Period(f'{b}-12','M'))]; y=x.groupby(x.index.year).sum()
    return dict(net=round(x.sum(),1),per_year=round(12*x.mean(),1),sharpe=round(x.mean()/x.std()*np.sqrt(12),2),pos_years=f'{int((y>0).sum())}/{len(y)}',worst_month=round(x.min(),1))
if __name__=='__main__':
    print('currencies',CUR)
    m,s=run(); out={'decisive':{f'{p[0]}_{p[1]}':per(m,*p) for p in ((1976,2009),(2010,2024),(2015,2024))},'by_currency':s.groupby('cur').net.sum().round(1).to_dict()}
    ms,_=run(1.5,1.0,2.0); out['stress']={f'{p[0]}_{p[1]}':per(ms,*p)['net'] for p in ((1976,2009),(2010,2024))}
    for sg in ('carry','mom','value'):
        mm,_=run(only=sg); out[f'only_{sg}']={f'{p[0]}_{p[1]}':per(mm,*p)['net'] for p in ((1976,2009),(2010,2024))}
    import json; print(json.dumps(out,indent=1,default=str))
    json.dump(out,open(f'/mnt/project-files/strategy-research/search/cvm_rebuild/CVM_H10_{len(CUR)}CUR_RESULT.json','w'),indent=1,default=str)
    m.to_csv(f'/mnt/project-files/strategy-research/search/cvm_rebuild/CVM_H10_{len(CUR)}CUR_MONTHLY.csv')
