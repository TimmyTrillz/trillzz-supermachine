import numpy as np, pandas as pd, json, glob, pickle, itertools
from multiprocessing import Pool
from core import to_utc, sim
from runner import stats, Dd as DD0
from families import gen_daily, atr
from search_pooled import portfolio
SRC='/mnt/user-data/uploads/trillzz-shared/data/mt5_hist_copy2_20261212/'
XFX=['GBPAUD','GBPCAD','GBPJPY','GBPNZD','EURJPY','AUDJPY','EURAUD','EURCHF','AUDNZD','CADJPY']
IDX=['AUS200','EUSTX50','HK50','JPN225','USTEC','UK100']
US=['AAPL','MSFT','NVDA','AMZN','GOOG','META','TSLA','AMD','NFLX','INTC','NKE','KO','BABA']
IPT={'AUS200':0.1,'EUSTX50':0.1,'HK50':0.1,'JPN225':1.0,'UK100':0.1,'USTEC':0.01}
IFX={'AUS200':0.70,'EUSTX50':1.10,'HK50':0.128,'JPN225':1/110,'UK100':1.27,'USTEC':1.0}
QUOTE={'GBPAUD':'AUD','GBPCAD':'CAD','GBPJPY':'JPY','GBPNZD':'NZD','EURJPY':'JPY','AUDJPY':'JPY','EURAUD':'AUD','EURCHF':'CHF','AUDNZD':'NZD','CADJPY':'JPY'}
VS=pd.Timestamp('2022-01-01'); VE=pd.Timestamp('2025-01-01')
def cls(s): return 'fx' if s in XFX else ('idx' if s in IDX else 'stk')
def load(s):
    fs=sorted(glob.glob(SRC+f'{s}_M15_*.csv')); df=pd.concat([pd.read_csv(f) for f in fs])
    st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M'); df.index=pd.DatetimeIndex(to_utc(st.reset_index(drop=True)).values)
    df=df[~df.index.duplicated()].sort_index(); df=df[df.index<'2024-12-31 21:00']
    pt=(1e-3 if s.endswith('JPY') else 1e-5) if cls(s)=='fx' else (IPT.get(s,0.01))
    df['spr']=df.spread_points*pt
    h=df.resample('1h').agg({'open':'first','high':'max','low':'min','close':'last','spr':'first'}).dropna(subset=['open']); h.columns=['o','h','l','c','spr']
    lab=(h.index+pd.Timedelta(hours=3)).floor('D')
    d=h.groupby(lab).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'),spr=('spr','median'),n=('c','size'))
    d=d[d.n>=(5 if cls(s)=='stk' else 12)]
    if s=='META': d=d[d.index>='2022-06-09']
    if s=='GOOG': d=d[d.index>='2014-04-04']
    return d[(d.h>=d.l)&(d.c>0)]
def usd_per_quote(q,idx):
    m={'AUD':('AUDUSD',1),'NZD':('NZDUSD',1),'CAD':('USDCAD',-1),'CHF':('USDCHF',-1),'JPY':('USDJPY',-1)}[q]
    c=DD0[m[0]].c.reindex(idx).ffill().bfill().values
    return c if m[1]>0 else 1/c
def costs(s,d,stress):
    px=d.c.values; n=len(px); k=cls(s); spr=np.nan_to_num(d.spr.values); wd=d.index.weekday.values
    if k=='fx':
        pip=1e-2 if s.endswith('JPY') else 1e-4
        upu=1000*usd_per_quote(QUOTE[s],d.index); com=0.14/upu
        cost=np.maximum(spr,2*pip)*(1.5 if stress else 1)+2*0.3*pip*(5/3 if stress else 1)+com
        sx=pip*(2 if stress else 1); sw=np.full(n,-5*pip/10*(1.5 if stress else 1)); swl=sws=sw
        nights=np.where(wd==2,3.0,1.0)
    elif k=='idx':
        upu=np.full(n,0.1*IFX[s]); med=float(np.nanmedian(spr))
        cost=spr*(1.5 if stress else 1)+2*0.3*(2 if stress else 1); sx=med*(2 if stress else 1)
        swl=sws=-px*0.05/360*(1.5 if stress else 1); nights=np.where(wd==4,3.0,1.0)
    else:
        upu=np.ones(n)
        cost=px*(0.0005*(2 if stress else 1)+2*0.00004+2*0.0003*(2 if stress else 1)); sx=float(np.nanmedian(px))*0.0005*(2 if stress else 1)
        swl=-px*0.08/360*(1.5 if stress else 1); sws=-px*0.03/360*(1.5 if stress else 1); nights=np.where(wd==4,3.0,1.0)
    return cost,float(sx),swl,sws,nights,upu
def run_sig(s,d,A,sig,k,m,T,C):
    o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']
    sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64)
    stopd=np.nan_to_num((k*A).values); tgtd=np.nan_to_num((m*A).values) if m else np.zeros(len(A))
    out={}
    for st in (False,True):
        cost,sx,swl,sws,nt,upu=C[st]
        feas=((stopd+cost+sx)*upu<=25.0)&(stopd>0)
        if cls(s)=='stk': feas&=(25.0/np.maximum(stopd,1e-9))*c<=2500
        tr=sim(o,h,l,c,sg,stopd,tgtd,int(T),cost,sx,swl,sws,nt,feas)
        di=d.index.values.astype('datetime64[ns]').astype('int64')
        out[st]=np.column_stack([di[tr[:,0].astype(int)],di[tr[:,1].astype(int)],tr[:,3]]) if len(tr) else np.zeros((0,3))
    return out
def summ(r,tt,prefix=''):
    for st,a in tt.items():
        tag='s' if st else 'b'; et=pd.to_datetime(a[:,0]) if len(a) else pd.DatetimeIndex([]); R=a[:,2] if len(a) else np.zeros(0)
        for p,msk in (('D',et<VS),('V',(et>=VS)&(et<VE))):
            n,mu,t=stats(R[msk]); r[f'{p}_{tag}_n']=n; r[f'{p}_{tag}_mR']=mu; r[f'{p}_{tag}_t']=t
            if p=='V' and not st and n: r['V_pos_years']=int((pd.Series(R[msk]).groupby(et[msk].year).sum()>0).sum())
        if not st and len(et): r['D_start']=str(et.min().date())
def work(s):
    d=DATA[s]; A=atr(d); C={st:costs(s,d,st) for st in (False,True)}
    drv={'US500':DD0['US500']} if cls(s)!='fx' else {'USDJPY':DD0['USDJPY']}
    vs,_=gen_daily(d,drv); rows=[]; T={}
    for fam,params,sig,k,m,Tm in vs:
        key=fam+'|'+json.dumps(params,sort_keys=True); tt=run_sig(s,d,A,sig,k,m,Tm,C)
        r=dict(sym=s,basket='single',fam=fam,params=key.split('|',1)[1]); summ(r,tt); rows.append(r); T[key]=tt
    return s,rows,T
def f13():
    closes=pd.DataFrame({s:DATA[s].c for s in US}); rows=[]; 
    for lb,mode,Tm,k in itertools.product((20,60,120),('long2','short2','ls1'),(5,10),(1,2,3)):
        ret=closes.pct_change(lb,fill_method=None); mon=ret.index.weekday==0
        rk=ret.rank(axis=1,ascending=False); cnt=ret.notna().sum(axis=1)
        per={}
        for s in US:
            d=DATA[s]; A=atr(d); C=CC[s]; r=rk[s].reindex(d.index); cn=cnt.reindex(d.index); mo=pd.Series(d.index.weekday==0,index=d.index)
            if mode=='long2': sig=((r<=2)&mo&(cn>=6)).astype(int)
            elif mode=='short2': sig=-((r>cn-2)&mo&(cn>=6)).astype(int)
            else: sig=((r<=1)&mo&(cn>=6)).astype(int)-((r>cn-1)&mo&(cn>=6)).astype(int)
            per[s]=run_sig(s,d,A,sig,k,0,Tm,C)
        r=dict(sym='US13',basket='pooled',fam='F13',params=json.dumps(dict(lb=lb,mode=mode,T=Tm,k=k)))
        summ(r,{st:np.array(sorted([(e,x,R) for e,_,R in [(a[0],None,a[2]) for a in []]])) for st in ()})
        for st in (False,True):
            acc=portfolio({s:per[s][st] for s in US}); a=np.array([[e,0,R] for e,_,R in acc]) if acc else np.zeros((0,3))
            summ(r,{st:a})
        rows.append(r)
    return rows
DATA={}; CC={}
if __name__=='__main__':
    for s in XFX+IDX+US: DATA[s]=load(s)
    for s in US: CC[s]={st:costs(s,DATA[s],st) for st in (False,True)}
    print({s:(str(DATA[s].index[0].date()),len(DATA[s])) for s in DATA})
    with Pool(4) as p: res=p.map(work,XFX+IDX+US)
    rows=[r for _,rr,_ in res for r in rr]; T={s:t for s,_,t in res}
    for name,mem in (('XFX10',XFX),('IDX6',IDX),('US13',US)):
        for key in T[mem[0]]:
            r=dict(sym=name,basket='pooled',fam=key.split('|')[0],params=key.split('|',1)[1])
            for st in (False,True):
                acc=portfolio({s:T[s][key][st] for s in mem if key in T[s]}); a=np.array([[e,0,R] for e,_,R in acc]) if acc else np.zeros((0,3))
                summ(r,{st:a})
            rows.append(r)
    rows+=f13()
    L=pd.DataFrame(rows); L.to_csv('ledger_b8.csv',index=False); print(len(L)); print(L.groupby(['basket']).size())
