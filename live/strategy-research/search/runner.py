import numpy as np, pandas as pd, pickle, sys, json
from core import sim, cost_arrays, upu_min
from families import gen_daily
H,Dd=pickle.load(open('/home/claude/research/s2/bars.pkl','rb'))
IDX=('US500','US30','DE40')
def periods(sym):
    if sym in IDX: return ('2017-01-01','2021-01-01','2025-01-01')
    return ('2010-01-01','2018-01-01','2025-01-01')
def nights_daily(d):
    wd=d.index.weekday.values; return np.where(wd==2,3.0,1.0)
def prep(sym):
    d=Dd[sym]; o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']
    nt=nights_daily(d)
    C={st:cost_arrays(sym,d,st) for st in (False,True)}
    return d,o,h,l,c,nt,C
def stats(R):
    n=len(R)
    if n<2: return n,np.nan,np.nan
    m=R.mean(); s=R.std(ddof=1); return n,m,(m/s*np.sqrt(n) if s>0 else np.nan)
def run_variant(sym,P,fam,params,sig,k,m,T,A):
    d,o,h,l,c,nt,C=P
    sig=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64)
    stopd=(k*A).values; tgtd=(m*A).values if m else np.zeros(len(A))
    stopd=np.nan_to_num(stopd)
    res={}
    upu=upu_min(sym,c)
    for st in (False,True):
        cost,sx,swl,sws=C[st]
        feas=((stopd+cost+sx)*upu<=25.0)&(stopd>0)
        tr=sim(o,h,l,c,sig,stopd,tgtd,int(T),cost,float(sx),swl,sws,nt,feas)
        res[st]=tr
    return res, ((stopd*upu)>25).sum()
def summarize(sym,trs,dates):
    a,b,e=[pd.Timestamp(x) for x in periods(sym)]
    out={}
    for st,tr in trs.items():
        if len(tr)==0:
            for p in 'DV': out[f'{p}_{"s" if st else "b"}']=(0,np.nan,np.nan)
            continue
        et=dates[tr[:,0].astype(int)]
        for p,(x,y) in zip('DV',((a,b),(b,e))):
            msk=(et>=x)&(et<y); out[f'{p}_{"s" if st else "b"}']=stats(tr[msk,3])
    return out
if __name__=='__main__':
    # self-test: random signals should lose ~ cost/stop on average; zero-cost check
    sym='EURUSD'; P=prep(sym); d=P[0]
    from families import atr
    A=atr(d); rng=np.random.default_rng(0)
    sig=pd.Series(rng.choice([0,1,-1],len(d),p=[.9,.05,.05]),index=d.index)
    trs,_=run_variant(sym,P,'T',{},sig,1.5,0,5,A)
    tr=trs[False]
    cost=P[6][False][0]; print('trades',len(tr),'meanR',tr[:,3].mean().round(4),'gross meanR',tr[:,5].mean().round(4),
          'expected cost R ~',(np.nanmean(cost)/np.nanmean(1.5*A)).round(4))
    print('exit kinds',np.unique(tr[:,4],return_counts=True))
