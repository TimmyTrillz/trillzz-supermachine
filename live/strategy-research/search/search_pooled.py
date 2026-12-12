import numpy as np, pandas as pd, json, pickle
from multiprocessing import Pool
from core import sim_all, cost_arrays, upu_min
from runner import prep, Dd
from families import gen_daily, atr
FX8=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP']; IDX3=['US500','US30','DE40']
def variants(sym):
    P=prep(sym); d=P[0]
    drivers={k:Dd[k] for k in ('XAUUSD','USDJPY','EURUSD') if k!=sym}
    vs,A=gen_daily(d,drivers)
    ratio=(atr(d,20)/atr(d,250))
    extra=[]
    for fam,params,sig,k,m,T in vs:
        if fam in ('F1','F3'):
            for vf,mask in (('hi',ratio>1),('lo',ratio<1)):
                p=dict(params); p['base']=fam; p['vf']=vf
                extra.append(('F12',p,sig*mask.astype(int),k,m,T))
    return P,vs+extra,A
def trades_for(sym):
    P,vs,A=variants(sym); d,o,h,l,c,nt,C=P; upu=upu_min(sym,c); out={}
    for fam,params,sig,k,m,T in vs:
        sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64)
        stopd=np.nan_to_num((k*A).values); tgtd=np.nan_to_num((m*A).values) if m else np.zeros(len(A))
        key=fam+'|'+json.dumps(params,sort_keys=True)
        rr={}
        for st in (False,True):
            cost,sx,swl,sws=C[st]
            feas=((stopd+cost+sx)*upu<=25.0)&(stopd>0)
            tr=sim_all(o,h,l,c,sg,stopd,tgtd,int(T),cost,float(sx),swl,sws,nt,feas)
            rr[st]=np.column_stack([d.index.values.astype('datetime64[ns]')[tr[:,0].astype(int)].astype('int64'), d.index.values.astype('datetime64[ns]')[tr[:,1].astype(int)].astype('int64'), tr[:,3]]) if len(tr) else np.zeros((0,3))
        out[key]=rr
    return sym,out
def portfolio(lists, maxopen=2):
    """lists: {sym: array(entry_ns, exit_ns, R)}; accept chronologically with per-symbol and global limits."""
    ev=[]
    for s,a in lists.items():
        for e,x,r in a: ev.append((e,s,x,r))
    ev.sort(key=lambda z:(z[0],z[1]))
    busy={}; acc=[]
    for e,s,x,r in ev:
        busy={k:v for k,v in busy.items() if v>=e}   # exit day label >= entry day label still overlaps
        if s in busy or len(busy)>=maxopen: continue
        busy[s]=x; acc.append((e,s,r))
    return acc

def stats(r):
    r=np.asarray(r); n=len(r)
    if n<2: return n,np.nan,np.nan
    s=r.std(ddof=1); return n,r.mean(),(r.mean()/s*np.sqrt(n) if s>0 else np.nan)
def evaluate(basket, per, idx=False):
    a,b,e=[pd.Timestamp(x).value for x in (('2017-01-01','2021-01-01','2025-01-01') if idx else ('2010-01-01','2018-01-01','2025-01-01'))]
    keys=set().union(*[set(per[s].keys()) for s in basket])
    rows=[]
    for key in keys:
        r={'basket':'IDX3' if idx else 'FX8','fam':key.split('|')[0],'params':key.split('|',1)[1]}
        for st in (False,True):
            acc=portfolio({s:per[s][key][st] for s in basket if key in per[s]})
            if not acc:
                for p in 'DV': r[f'{p}_{"s" if st else "b"}_n']=0
                continue
            et=np.array([x[0] for x in acc]); R=np.array([x[2] for x in acc])
            for p,(x,y) in zip('DV',((a,b),(b,e))):
                m=(et>=x)&(et<y); n,mu,t=stats(R[m]); tag=f'{p}_{"s" if st else "b"}'
                r[tag+'_n']=n; r[tag+'_mR']=mu; r[tag+'_t']=t
                if not st and p=='V':
                    yrs=pd.to_datetime(et[m]).year; ys=pd.Series(R[m]).groupby(yrs).sum()
                    r['V_pos_years']=int((ys>0).sum()); r['V_years']=len(ys)
        rows.append(r)
    return rows
if __name__=='__main__':
    with Pool(4) as p: res=dict(p.map(trades_for, FX8+IDX3))
    pickle.dump(res,open('/home/claude/research/s2/pooled_trades.pkl','wb'))
    L=pd.DataFrame(evaluate(FX8,res)+evaluate(IDX3,res,idx=True))
    L.to_csv('/home/claude/research/s2/ledger_pooled.csv',index=False); print(len(L),'basket variants')
