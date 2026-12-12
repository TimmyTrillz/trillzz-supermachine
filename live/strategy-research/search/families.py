import numpy as np, pandas as pd, itertools

def atr(d,n=20):
    pc=d.c.shift(1); tr=np.maximum(d.h-d.l, np.maximum((d.h-pc).abs(),(d.l-pc).abs())); return tr.rolling(n).mean()

def gen_daily(d, drivers=None):
    """Yield (family, params dict, sig array, stop_mult_atr, tgt_mult_atr, maxhold). Signals use info up to close of bar i."""
    c=d.c; A=atr(d)
    out=[]
    # F1 Donchian
    for N in (10,20,55,100):
        hi=d.h.rolling(N).max().shift(1); lo=d.l.rolling(N).min().shift(1)
        for side in (1,-1):
            s=((c>hi) if side>0 else (c<lo)).astype(int)*side
            for k,m,T in itertools.product((1,2,3),(0,2,4),(5,20,60)):
                out.append(('F1',dict(N=N,side=side,k=k,m=m,T=T),s,k,m,T))
    # F2 MA cross
    for f,sl in ((10,50),(20,100),(50,200)):
        up=(c.rolling(f).mean()>c.rolling(sl).mean()).astype(int)
        cross=up.diff()
        for side in (1,-1):
            s=((cross==1) if side>0 else (cross==-1)).astype(int)*side
            for k,T in itertools.product((2,3,4),(20,60,120)):
                out.append(('F2',dict(fs=f,side=side,k=k,T=T),s,k,0,T))
    # F3 z-score mean reversion
    sma200=c.rolling(200).mean()
    for n in (5,10,20):
        z=(c-c.rolling(n).mean())/c.rolling(n).std()
        for t in (1.5,2.0,2.5):
            for flt in (0,1):
                for side in (1,-1):
                    cond=(z<-t) if side>0 else (z>t)
                    if flt: cond=cond&((c>sma200) if side>0 else (c<sma200))
                    s=cond.astype(int)*side
                    for k,m,T in itertools.product((1,2),(0,1.5),(3,5,10)):
                        out.append(('F3',dict(n=n,t=t,flt=flt,side=side,k=k,m=m,T=T),s,k,m,T))
    # F4 consecutive closes
    r=np.sign(c.diff())
    for K in (3,4,5):
        upK=(r.rolling(K).sum()==K); dnK=(r.rolling(K).sum()==-K)
        for mode in ('fade','follow'):
            for side in (1,-1):
                if mode=='fade': cond=dnK if side>0 else upK
                else: cond=upK if side>0 else dnK
                s=cond.astype(int)*side
                for k,m,T in itertools.product((1,2),(0,1.5),(1,3,5)):
                    out.append(('F4',dict(K=K,mode=mode,side=side,k=k,m=m,T=T),s,k,m,T))
    # F5 compression: NRk / inside day, trade in direction of the compressed day's close vs open
    rng=d.h-d.l
    for typ in ('NR4','NR7','IN'):
        if typ=='IN': comp=(d.h<d.h.shift(1))&(d.l>d.l.shift(1))
        else:
            kk=int(typ[2]); comp=rng==rng.rolling(kk).min()
        for mode in ('with','against'):
            dirn=np.sign(c-d.o)*(1 if mode=='with' else -1)
            for side in (1,-1):
                s=(comp&(dirn==side)).astype(int)*side
                for k,m,T in itertools.product((1,2),(0,2),(1,3,5)):
                    out.append(('F5',dict(typ=typ,mode=mode,side=side,k=k,m=m,T=T),s,k,m,T))
    # F6 calendar: day-of-week (signal at prior close, hold 1 day) and turn of month
    wd=pd.Series(d.index.weekday,index=d.index)   # label weekday = trading day
    nxt=wd.shift(-1)                              # next bar's weekday known by calendar
    for dow in range(5):
        for side in (1,-1):
            s=((nxt==dow).astype(int)*side)
            for k in (1,2):
                out.append(('F6',dict(dow=dow,side=side,k=k),s,k,0,1))
    mon=pd.Series(d.index.month,index=d.index)
    last_of_month=(mon!=mon.shift(-1))
    for back in (0,1,2):
        sigd=last_of_month.shift(-back).fillna(False)
        for T in (1,2,3,5):
            for side in (1,-1):
                s=sigd.astype(int)*side
                out.append(('F6',dict(tom_back=back,side=side,T=T),s,2,0,T))
    # F9 cross-asset driver move -> this symbol next day
    if drivers:
        for dn,dd in drivers.items():
            dr=dd.c.reindex(d.index).pct_change(); sd=dr.rolling(60).std().shift(1)
            for t in (1.0,1.5,2.0):
                for ddir in (1,-1):
                    trig=(dr>t*sd) if ddir>0 else (dr<-t*sd)
                    for side in (1,-1):
                        s=trig.astype(int)*side
                        for k,T in itertools.product((1,2),(1,3,5)):
                            out.append(('F9',dict(drv=dn,t=t,ddir=ddir,side=side,k=k,T=T),s,k,0,T))
    return out, A
