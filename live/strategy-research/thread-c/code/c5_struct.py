"""C5 payoff-structure test on real index brackets. See PREREG_C5_PAYOFF_STRUCTURE_20261212.md."""
import numpy as np, pandas as pd, glob, hashlib, json, sys, os
from numba import njit
BASE=os.path.dirname(os.path.abspath(__file__))+'/..'
SYMS={'US500':dict(t=15,tab=0.6,slip=0.15,sx=0.6),'US30':dict(t=15,tab=2.5,slip=0.6,sx=2.5),'DE40':dict(t=9,tab=1.5,slip=0.4,sx=1.5)}
FEE=32.99
def _dst(y):
    def ls(m):
        d=pd.Timestamp(y,m,31); return d-pd.Timedelta(days=(d.weekday()+1)%7)
    return ls(3)+pd.Timedelta(hours=1), ls(10)+pd.Timedelta(hours=1)
def to_utc(st):
    u2=st-pd.Timedelta(hours=2); off=np.full(len(st),2)
    for y in range(st.dt.year.min(),st.dt.year.max()+1):
        a,b=_dst(y); m=((u2>=a-pd.Timedelta(hours=1))&(u2<b)).values; off[m]=3
    return st-pd.to_timedelta(off,unit='h')
def load(sym):
    fs=sorted(glob.glob(f'{BASE}/data/mt5_idx/{sym}_M15_20*.csv')); fs=[f for f in fs if int(f[-8:-4])>=2017]
    df=pd.concat([pd.read_csv(f) for f in fs]); st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M')
    df.index=pd.DatetimeIndex(to_utc(st.reset_index(drop=True)).values); df=df[~df.index.duplicated()].sort_index()
    df=df[df.index>='2017-10-01']; return df
def trades(sym, D, k, W, r, stress):
    c=SYMS[sym]; m=2.0 if stress else 1.0; df=DATA[sym]
    o,h,l,cl,sp=(df[x].values for x in ['open','high','low','close','spread_points']); ts=df.index.values
    day=df.index.floor('D'); daily=df.groupby(day).agg(o=('open','first'),h=('high','max'),l=('low','min'),c=('close','last'))
    tr=np.maximum(daily.h-daily.l,np.maximum(abs(daily.h-daily.c.shift()),abs(daily.l-daily.c.shift())))
    atr=tr.rolling(20).mean().shift(1); sma=daily.c.rolling(50).mean().shift(1); pc=daily.c.shift(1)
    out=[]; busy_until=np.datetime64('1970-01-01')
    days=daily.index
    for di,d in enumerate(days):
        if d<pd.Timestamp('2018-01-01') or np.isnan(atr.iloc[di]): continue
        t0=np.datetime64(d+pd.Timedelta(hours=c['t'])); i=np.searchsorted(ts,t0)
        if i>=len(ts) or ts[i]>=np.datetime64(d+pd.Timedelta(days=1)) or ts[i]<busy_until: continue
        if D=='LONG': side=1
        elif D=='TREND':
            if np.isnan(sma.iloc[di]): continue
            side=1 if pc.iloc[di]>sma.iloc[di] else -1
        else: side=1 if int(hashlib.sha256(f'{d.date()}{sym}C5'.encode()).hexdigest(),16)%2 else -1
        stopd=k*atr.iloc[di]; units=np.floor(r/stopd/0.1)*0.1
        if units<0.1: continue
        e=o[i]; stop=e-side*stopd; tgt=e+side*W*stopd
        cap=np.searchsorted(ts, np.datetime64(days[min(di+5,len(days)-1)]+pd.Timedelta(hours=c['t']))) if di+5<len(days) else len(ts)-1
        j=i; ex=None; stopped=False
        hs=h[i:cap+1]; ls_=l[i:cap+1]
        if side>0: hit_s=np.nonzero(ls_<=stop)[0]; hit_t=np.nonzero(hs>=tgt)[0]
        else: hit_s=np.nonzero(hs>=stop)[0]; hit_t=np.nonzero(ls_<=tgt)[0]
        a=hit_s[0] if len(hit_s) else 10**9; b=hit_t[0] if len(hit_t) else 10**9
        if a==10**9 and b==10**9: j=min(cap,len(ts)-1); ex=o[j]
        elif a<=b:
            j=i+a; ex=stop if (side>0 and o[j]>stop) or (side<0 and o[j]<stop) or a==0 else o[j]; stopped=True
        else:
            j=i+b; ex=tgt if (side>0 and o[j]<tgt) or (side<0 and o[j]>tgt) or b==0 else o[j]
        nights=(pd.Timestamp(ts[j]).normalize()-d).days
        cost=units*(max(sp[i]*0.01,c['tab'])*m + 2*c['slip']*m + (c['sx']*m if stopped else 0)) + units*e*0.06*m/365*nights
        pnl=units*side*(ex-e)-cost
        out.append((pd.Timestamp(ts[i]),pd.Timestamp(ts[j]),sym,side,pnl,pnl/r, units*stopd))
        busy_until=ts[j]
    return out
def daily_series(tr, lo, hi):
    df=pd.DataFrame(tr,columns=['entry','exit','sym','side','pnl','R','risk'])
    df=df[(df.entry>=lo)&(df.entry<hi)]
    days=pd.bdate_range(lo,pd.Timestamp(hi)-pd.Timedelta(days=1))
    real=df.groupby(df.exit.dt.normalize()).pnl.sum().reindex(days,fill_value=0.0)
    risk=np.zeros(len(days))
    for e,x,rk in zip(df.entry.dt.normalize(),df.exit.dt.normalize(),df.risk):
        a=days.searchsorted(e); b=days.searchsorted(x); risk[a:b]+=rk
    mon=np.array([d.year*12+d.month for d in days])
    return real.values.astype(np.float64), risk, mon, df
@njit(cache=True)
def sim(real, risk, mstart, mlen, npaths, horizon, seed):
    np.random.seed(seed); res=np.zeros(npaths); att=np.zeros(npaths); nm=len(mstart)
    for p in range(npaths):
        # build path
        R=np.zeros(horizon+40); K=np.zeros(horizon+40); n=0
        while n<horizon:
            q=np.random.randint(nm); s=mstart[q]
            for z in range(mlen[q]):
                if n<horizon+40: R[n]=real[s+z]; K[n]=risk[s+z]; n+=1
        cash=0.0; d=0; a=0
        while d<horizon:
            a+=1; cash-=FEE; ok=True
            for ph in range(2):
                tgt=400.0 if ph==0 else 200.0; bal=5000.0; td=0
                while True:
                    if d>=horizon: ok=False; break
                    x=R[d]; kk=K[d]; d+=1
                    worst=min(x,0.0)-kk
                    if worst<=-200.0 or bal+min(x,0.0)-kk<=4600.0: ok=False; break
                    bal+=x
                    if x!=0.0: td+=1
                    if bal>=5000.0+tgt and td>=5: break
                if not ok: break
            if not ok: continue
            bal=5000.0; t=0; nxt=15; npay=0
            while d<horizon:
                x=R[d]; kk=K[d]; d+=1; t+=1
                if min(x,0.0)-kk<=-200.0 or bal+min(x,0.0)-kk<=4600.0: break
                bal+=x
                if t>=nxt:
                    if bal>5000.0:
                        cash+=0.8*(bal-5000.0); bal=5000.0; npay+=1
                        if npay==3: cash+=FEE
                    nxt+=10
        res[p]=cash; att[p]=a
    return res, att
def score(tr, lo, hi, npaths=5000):
    real,risk,mon,df=daily_series(tr,lo,hi)
    ch=np.r_[0,np.nonzero(np.diff(mon))[0]+1]; ml=np.diff(np.r_[ch,len(mon)])
    res,att=sim(real,risk,ch.astype(np.int64),ml.astype(np.int64),npaths,504,7)
    Rm=df.R.mean() if len(df) else np.nan
    return dict(n=len(df),meanR=round(float(Rm),4),EV=round(float(res.mean()),1),Pprofit=round(float((res>0).mean()),3),att=round(float(att.mean()),2))
if __name__=='__main__':
    DATA={s:load(s) for s in SYMS}
    rows=[]
    for D in ['RAND','LONG','TREND']:
        for k in [0.5,1.0]:
            for W in [1,2,3]:
                for r in [25,37.5]:
                    row=dict(D=D,k=k,W=W,r=r)
                    for stress in [False,True]:
                        tr=sum([trades(s,D,k,W,r,stress) for s in SYMS],[])
                        tr.sort(key=lambda z:z[0])
                        for nm,lo,hi in [('D','2018-01-01','2021-01-01'),('V','2021-01-01','2025-01-01')]:
                            sc=score(tr,lo,hi)
                            for kk,v in sc.items(): row[f'{nm}{"s" if stress else ""}_{kk}']=v
                    rows.append(row); print(row,flush=True)
    pd.DataFrame(rows).to_csv(f'{BASE}/results/C5_struct_results.csv',index=False)
