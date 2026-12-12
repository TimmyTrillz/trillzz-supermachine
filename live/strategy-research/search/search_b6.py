import numpy as np, pandas as pd, json, glob
from core import sim_all
from families import gen_daily
from search_pooled import portfolio, stats
D='/mnt/user-data/uploads/trillzz-shared/data/binance_daily_20261212/'
US13='aapl.us amzn.us goog.us msft.us nvda.us tsla.us amd.us meta.us baba.us nflx.us intc.us nke.us ko.us'.split()
EU6='mbg.de bayn.de vow3.de ads.de bmw.de mc.fr'.split()
CR4='BTCUSDT ETHUSDT XRPUSDT LTCUSDT'.split()
CSPR={'BTCUSDT':0.0006,'ETHUSDT':0.0010,'XRPUSDT':0.0020,'LTCUSDT':0.0020}
def load(sym):
    if sym in CR4:   # Binance kline CSV, no header, open_time in ms (UTC midnight)
        d=pd.read_csv(D+sym+'_1d_2017_2024.csv',header=None).iloc[:,:5]; d.columns=['t','open','high','low','close']
        assert d.t.max()<1e13, 'unexpected timestamp unit'
        d['date']=pd.to_datetime(d.t,unit='ms').dt.normalize()
    else:
        d=pd.read_csv(D+sym+'.csv'); d.columns=[c.lower() for c in d.columns]; d['date']=pd.to_datetime(d['date'])
    d=d.set_index('date').sort_index(); assert d.index.is_unique
    d=d[d.index<='2024-12-31']                      # holdout sealed
    d=d.rename(columns={'open':'o','high':'h','low':'l','close':'c'})[['o','h','l','c']].dropna()
    d=d[(d.h>=d.l)&(d.c>0)]
    return d
def costs(sym,d,stress):
    px=d.c.values; crypto=sym in CR4
    m2=2.0 if stress else 1.0
    if crypto:
        cost=px*(CSPR[sym]*m2+2*0.0004+2*0.0003*m2); sx=float(np.nanmedian(px))*0  # per-bar stop slip handled below
        sxr=0.0010*m2; swl=-px*0.25/365*(1.5 if stress else 1); sws=swl.copy()
        nights=np.ones(len(px))
    else:
        spr=np.maximum(px*0.0006,0.02)*m2
        cost=spr+px*(2*0.00004)+px*2*0.0002*m2; sxr=0.0005*m2
        swl=-px*0.08/360*(1.5 if stress else 1); sws=-px*0.03/360*(1.5 if stress else 1)
        nights=np.where(d.index.weekday==4,3.0,1.0)
    return cost,sxr,swl,sws,nights
def upu(sym): return 0.01 if sym in CR4 else (1.10 if sym in EU6 else 1.0)
def cap(sym): return 1250.0 if sym in CR4 else 2500.0
def trades(sym,d,vs,A):
    out={}; di=d.index.values.astype('datetime64[ns]').astype('int64')
    o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']; u=upu(sym)
    C={st:costs(sym,d,st) for st in (False,True)}
    for fam,params,sig,k,m,T in vs:
        sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64)
        stopd=np.nan_to_num((k*A).values); tgtd=np.nan_to_num((m*A).values) if m else np.zeros(len(A))
        key=fam+'|'+json.dumps(params,sort_keys=True); rr={}
        for st in (False,True):
            cost,sxr,swl,sws,nt=C[st]
            sx=float(np.nanmedian(c)*sxr)   # stop slippage in price units (median-price approximation)
            feas=((stopd+cost+sx)*u<=25.0)&(stopd>0)&(c*u<=cap(sym))
            tr=sim_all(o,h,l,c,sg,stopd,tgtd,int(T),cost,sx,swl,sws,nt,feas)
            rr[st]=np.column_stack([di[tr[:,0].astype(int)],di[tr[:,1].astype(int)],tr[:,3]]) if len(tr) else np.zeros((0,3))
        out[key]=rr
    return out
def run():
    rows=[]
    data={s:load(s) for s in CR4}   # stocks postponed (Amendment 3)
    for name,mem,driver,per,yrs_min in (('CRYPTO4',CR4,'BTCUSDT',('2017-09-01','2020-01-01','2025-01-01'),3),):
        per_sym={}
        for s in mem:
            d=data[s]; drv={driver:data[driver]} if s!=driver else {}
            vs,A=gen_daily(d,drv); per_sym[s]=trades(s,d,vs,A)
        keys=set().union(*[set(v.keys()) for v in per_sym.values()])
        a,b,e=[pd.Timestamp(x).value for x in per]
        for key in keys:
            r={'basket':name,'fam':key.split('|')[0],'params':key.split('|',1)[1]}
            for st in (False,True):
                acc=portfolio({s:per_sym[s][key][st] for s in mem if key in per_sym[s]})
                et=np.array([x[0] for x in acc]); R=np.array([x[2] for x in acc])
                for pn,(x,y) in zip('DV',((a,b),(b,e))):
                    msk=(et>=x)&(et<y) if len(et) else np.zeros(0,bool)
                    n,mu,t=stats(R[msk]) if len(et) else (0,np.nan,np.nan); tag=f'{pn}_{"s" if st else "b"}'
                    r[tag+'_n']=n; r[tag+'_mR']=mu; r[tag+'_t']=t
                    if not st and pn=='V' and n:
                        ys=pd.Series(R[msk]).groupby(pd.to_datetime(et[msk]).year).sum(); r['V_pos_years']=int((ys>0).sum()); r['V_years_min']=yrs_min
            rows.append(r)
    return pd.DataFrame(rows)
if __name__=='__main__':
    L=run(); L.to_csv('ledger_b6.csv',index=False); print(len(L)); print(L.groupby(['basket','fam'])[['D_b_n','D_b_mR','V_b_mR']].median().round(3))
