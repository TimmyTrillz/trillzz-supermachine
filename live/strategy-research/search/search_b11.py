import numpy as np, pandas as pd, json, itertools
from multiprocessing import Pool
import search_b8 as B, search_b6 as C6
from core import sim, cost_arrays, upu_min, SPEC
from runner import stats, Dd as DD0
from families import atr
from search_pooled import portfolio
BUD=37.5
MAJ=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP']
CLS={'METALS':['XAUUSD','XAGUSD'],'FX18':MAJ+B.XFX,'CRYPTO4':C6.CR4,'US13':B.US,'IDX':['US500','US30','DE40','AUS200','EUSTX50','JPN225','HK50']}
PER={'METALS':('2010-01-01','2018-01-01'),'FX18':('2010-01-01','2018-01-01'),'CRYPTO4':('2017-09-01','2020-01-01'),'US13':('2010-01-01','2022-01-01'),'IDX':('2018-01-01','2022-01-01')}
def get(s):
    if s in DD0:
        d=DD0[s]
        if s in ('US500','US30','DE40'): d=d[d.index>='2018-01-01']
        px=d.c.values; pk={}
        for st in (False,True):
            cost,sx,swl,sws=cost_arrays(s,d,st); u=upu_min(s,px); u=np.full(len(px),u) if np.ndim(u)==0 else u
            if s=='XAUUSD': cost=cost+0.30
            elif s not in ('US500','US30','DE40'): cost=cost+2*SPEC[s]['tab']*(1.5 if st else 1)
            pk[st]=(cost,float(sx),swl,sws,np.where(d.index.weekday==2,3.0,1.0),u,None)
        return d,pk
    if s in C6.CR4:
        d=C6.load(s); pk={}
        for st in (False,True):
            cost,sxr,swl,sws,nt=C6.costs(s,d,st); pk[st]=(cost,float(np.nanmedian(d.c.values)*sxr),swl,sws,nt,np.full(len(d),0.01),1250.0)
        return d,pk
    d=B.load(s); pk={}
    for st in (False,True):
        cost,sx,swl,sws,nt,u=B.costs(s,d,st)
        if B.cls(s)=='fx': cost=cost+2*2*(1e-2 if s.endswith('JPY') else 1e-4)*(1.5 if st else 1)
        pk[st]=(cost,sx,swl,sws,nt,u,'stk' if B.cls(s)=='stk' else None)
    return d,pk
def runsig(d,pk,A,sig,k,T):
    o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']; stopd=np.nan_to_num((k*A).values)
    sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64); di=d.index.values.astype('datetime64[ns]').astype('int64'); out={}
    for st in (False,True):
        cost,sx,swl,sws,nt,u,extra=pk[st]; feas=((stopd+cost+sx)*u<=BUD)&(stopd>0)
        if extra=='stk': feas&=(BUD/np.maximum(stopd,1e-9))*c<=2500
        elif isinstance(extra,float): feas&=c*0.01<=extra
        tr=sim(o,h,l,c,sg,stopd,np.zeros(len(o)),int(T),cost,sx,swl,sws,nt,feas)
        out[st]=np.column_stack([di[tr[:,0].astype(int)],di[tr[:,1].astype(int)],tr[:,3]]) if len(tr) else np.zeros((0,3))
    return out
def gen(d):
    c=d.c; mon=pd.Series(d.index.weekday==0,index=d.index); out=[]
    for N,mode,T,k in itertools.product((60,120,250),('long','ls'),(20,60),(3,5)):
        sgn=np.sign(c.pct_change(N,fill_method=None)); s=(sgn*mon).fillna(0)
        if mode=='long': s=s.clip(lower=0)
        out.append(('T1',dict(N=N,mode=mode,T=T,k=k),s,k,T))
    for N,side,k,T in itertools.product((50,100,200),(1,-1),(3,5),(20,60,120)):
        hi=c.rolling(N).max().shift(1); lo=c.rolling(N).min().shift(1)
        s=((c>hi).astype(int) if side>0 else -(c<lo).astype(int))
        out.append(('T2',dict(N=N,side=side,k=k,T=T),s,k,T))
    return out
def work(s):
    d,pk=get(s); A=atr(d); rows=[]; tt={}
    for fam,p,sig,k,T in gen(d):
        key=fam+'|'+json.dumps(p,sort_keys=True); tt[key]=runsig(d,pk,A,sig,k,T)
    return s,tt
def summ(r,a_tr,a,b,e):
    for st,x in a_tr.items():
        tag='s' if st else 'b'; et=pd.to_datetime(x[:,0]) if len(x) else pd.DatetimeIndex([]); R=x[:,2] if len(x) else np.zeros(0)
        for p,(lo,hi) in zip('DV',((a,b),(b,e))):
            m=(et>=lo)&(et<hi); n,mu,t=stats(R[m]); r[f'{p}_{tag}_n']=n; r[f'{p}_{tag}_mR']=mu; r[f'{p}_{tag}_t']=t
            if p=='V' and not st and n: r['V_pos_years']=int((pd.Series(R[m]).groupby(et[m].year).sum()>0).sum()); r['V_years']=int(len(set(et[m].year)))
if __name__=='__main__':
    allsym=[s for v in CLS.values() for s in v]
    with Pool(4) as p: res=dict(p.map(work,allsym))
    rows=[]; E=pd.Timestamp('2025-01-01')
    for cl,mem in CLS.items():
        a,b=[pd.Timestamp(x) for x in PER[cl]]
        for key in res[mem[0]]:
            if cl!='CRYPTO4':
                for s in mem:
                    r=dict(cls=cl,sym=s,basket='single',fam=key.split('|')[0],params=key.split('|',1)[1]); summ(r,res[s][key],a,b,E); rows.append(r)
            r=dict(cls=cl,sym=cl,basket='pooled',fam=key.split('|')[0],params=key.split('|',1)[1])
            pt={st:(lambda acc: np.array([[e_,0,R_] for e_,_,R_ in acc]) if acc else np.zeros((0,3)))(portfolio({s:res[s][key][st] for s in mem})) for st in (False,True)}
            summ(r,pt,a,b,E); rows.append(r)
    L=pd.DataFrame(rows); L.to_csv('ledger_b11.csv',index=False); print(len(L))
