import numpy as np, pandas as pd, json, pickle
from multiprocessing import Pool
from core import sim, upu_min
from runner import prep, Dd
from families import gen_daily
from search_pooled import portfolio, stats
SYMS=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP','XAGUSD']
def work(sym):
    P=prep(sym); d,o,h,l,c,nt,C=P
    drivers={k:Dd[k] for k in ('XAUUSD','USDJPY','EURUSD') if k!=sym}
    vs,A=gen_daily(d,drivers); di=d.index.values.astype('datetime64[ns]').astype('int64'); upu=upu_min(sym,c)
    out=[]
    for vid,(fam,params,sig,k,m,T) in enumerate(vs):
        sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64)
        stopd=np.nan_to_num((k*A).values); tgtd=np.nan_to_num((m*A).values) if m else np.zeros(len(A))
        res=[]
        for st in (False,True):
            cost,sx,swl,sws=C[st]; feas=((stopd+cost+sx)*upu<=25.0)&(stopd>0)
            res.append(sim(o,h,l,c,sg,stopd,tgtd,int(T),cost,float(sx),swl,sws,nt,feas))
        b,s=res
        out.append((f'{sym}|{fam}|{json.dumps(params,sort_keys=True)}',sym,di[b[:,0].astype(int)] if len(b) else np.zeros(0,np.int64),
                    di[b[:,1].astype(int)] if len(b) else np.zeros(0,np.int64), b[:,3] if len(b) else np.zeros(0),
                    di[s[:,0].astype(int)] if len(s) else np.zeros(0,np.int64), di[s[:,1].astype(int)] if len(s) else np.zeros(0,np.int64), s[:,3] if len(s) else np.zeros(0)))
    return out
def year_ns(y): return pd.Timestamp(f'{y}-01-01').value
if __name__=='__main__':
    with Pool(4) as p: V=[v for r in p.map(work,SYMS) for v in r]
    print(len(V),'variants in pool')
    rows=[]
    for L in (2,3,5):
        for N in (5,10,20):
            accs={False:[],True:[]}
            for Y in range(2013 if L<5 else 2015, 2025):
                a,b=year_ns(Y-L),year_ns(Y); sc=[]
                for vi,(key,sym,eb,xb,rb,es,xs,rs) in enumerate(V):
                    m=(eb>=a)&(eb<b)
                    if m.sum()>=15: sc.append((rb[m].mean(),vi,sym))
                sc.sort(reverse=True); pick=[]; per={}
                for score,vi,sym in sc:
                    if per.get(sym,0)>=3: continue
                    pick.append(vi); per[sym]=per.get(sym,0)+1
                    if len(pick)>=N: break
                y0,y1=year_ns(Y),year_ns(Y+1)
                for st in (False,True):
                    ev={}
                    for rank,vi in enumerate(pick):
                        key,sym,eb,xb,rb,es,xs,rs=V[vi]
                        e,x,r=(es,xs,rs) if st else (eb,xb,rb)
                        m=(e>=y0)&(e<y1)
                        ev[f'{rank:03d}|{sym}']=np.column_stack([e[m],x[m],r[m]])
                    # portfolio: per-symbol busy (strip rank prefix) and global max 2
                    allev=sorted([(e,k.split('|')[1],x,r,k) for k,arr in ev.items() for e,x,r in arr],key=lambda z:(z[0],z[4]))
                    busy={}
                    for e,sym,x,r,k in allev:
                        busy={s:v for s,v in busy.items() if v>=e}
                        if sym in busy or len(busy)>=2: continue
                        busy[sym]=x; accs[st].append((e,r))
            r={'L':L,'N':N}
            for st in (False,True):
                et=np.array([z[0] for z in accs[st]]); R=np.array([z[1] for z in accs[st]])
                for pn,(x,y) in zip('DV',((year_ns(2013),year_ns(2018)),(year_ns(2018),year_ns(2025)))):
                    msk=(et>=x)&(et<y); n,mu,t=stats(R[msk]); tag=f'{pn}_{"s" if st else "b"}'
                    r[tag+'_n']=n; r[tag+'_mR']=mu; r[tag+'_t']=t
                    if not st and pn=='V':
                        ys=pd.Series(R[msk]).groupby(pd.to_datetime(et[msk]).year).sum(); r['V_pos_years']=int((ys>0).sum())
            rows.append(r)
    L=pd.DataFrame(rows); L.to_csv('ledger_b4.csv',index=False); print(L.round(3).to_string())
