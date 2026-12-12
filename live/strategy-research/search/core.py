import numpy as np, pandas as pd, numba as nb, glob
D='/mnt/user-data/uploads/trillzz-shared/data/'
SPEC = {  # point, table spread (price), commission RT (price units), slip/side (price), slip extra on stop, min-lot USD per price unit (None = USDxxx), swaps (long, short) price units/night or 'rate'
 'EURUSD':dict(pt=1e-5,tab=1.0e-4,com=1.4e-4,slip=0.3e-4,sx=1.0e-4,upu=1000,sw=(-0.7e-5,-1.0e-5)),
 'GBPUSD':dict(pt=1e-5,tab=1.4e-4,com=1.4e-4,slip=0.3e-4,sx=1.0e-4,upu=1000,sw=(-0.2e-5,-2.2e-5)),
 'AUDUSD':dict(pt=1e-5,tab=1.2e-4,com=1.4e-4,slip=0.3e-4,sx=1.0e-4,upu=1000,sw=(6.3e-5,-14.8e-5)),
 'NZDUSD':dict(pt=1e-5,tab=1.6e-4,com=1.4e-4,slip=0.3e-4,sx=1.0e-4,upu=1000,sw=(2.8e-5,-6.7e-5)),
 'USDJPY':dict(pt=1e-3,tab=1.0e-2,com=None,slip=0.3e-2,sx=1.0e-2,upu=None,sw=(-5e-3,-5e-3)),
 'USDCAD':dict(pt=1e-5,tab=1.6e-4,com=None,slip=0.3e-4,sx=1.0e-4,upu=None,sw=(-5e-5,-5e-5)),
 'USDCHF':dict(pt=1e-5,tab=1.6e-4,com=None,slip=0.3e-4,sx=1.0e-4,upu=None,sw=(-5e-5,-5e-5)),
 'EURGBP':dict(pt=1e-5,tab=1.5e-4,com=None,slip=0.3e-4,sx=1.0e-4,upu='GBP',sw=(-5e-5,-5e-5)),
 'XAUUSD':dict(pt=1e-2,tab=0.0,com=0.0,slip=0.0,sx=0.10,upu=1,sw='gold'),
 'XAGUSD':dict(pt=1e-3,tab=0.03,com=0.0,slip=0.005,sx=0.01,upu=50,sw='rate5'),
 'US500':dict(pt=1e-2,tab=0.6,com=0.0,slip=0.15,sx=0.6,upu=0.1,sw='rate5'),
 'US30':dict(pt=1e-2,tab=2.5,com=0.0,slip=0.6,sx=2.5,upu=0.1,sw='rate5'),
 'DE40':dict(pt=1e-2,tab=1.5,com=0.0,slip=0.4,sx=1.5,upu=0.1,sw='rate5'),
}
def _dst(y):
    def ls(m):
        d=pd.Timestamp(y,m,31); return d-pd.Timedelta(days=(d.weekday()+1)%7)
    return ls(3)+pd.Timedelta(hours=1), ls(10)+pd.Timedelta(hours=1)
def to_utc(st):
    u2=st-pd.Timedelta(hours=2); off=np.full(len(st),2)
    for y in range(st.dt.year.min(),st.dt.year.max()+1):
        a,b=_dst(y); m=((u2>=a-pd.Timedelta(hours=1))&(u2<b)).values; off[m]=3
    return st-pd.to_timedelta(off,unit='h')
def load_m15(sym):
    fs=sorted(glob.glob(D+f'mt5_hist_copy_20261212/{sym}_M15_*.csv'))
    fs+=sorted(glob.glob(D+f'mt5_r01_copy_20261212/*{sym}*'))
    parts=[]
    for f in fs:
        df=pd.read_csv(f); df.columns=[x.strip().lower() for x in df.columns]
        tcol=[x for x in df.columns if 'time' in x][0]
        st=pd.to_datetime(df[tcol].astype(str).str.replace('-','.'),format='%Y.%m.%d %H:%M',errors='coerce')
        df=df.assign(st=st).dropna(subset=['st'])
        parts.append(df)
    df=pd.concat(parts); df.index=pd.DatetimeIndex(to_utc(df.st.reset_index(drop=True)).values)
    df=df[~df.index.duplicated(keep='first')].sort_index()
    sp=df['spread_points'] if 'spread_points' in df else df.get('spread',0)
    df['spr']=sp*SPEC[sym]['pt']
    return df
def hourly(sym):
    df=load_m15(sym)
    h=df.resample('1h').agg({'open':'first','high':'max','low':'min','close':'last','spr':'first'}).dropna(subset=['open'])
    h.columns=['o','h','l','c','spr']; return h
def daily(h):
    lab=(h.index+pd.Timedelta(hours=3)).floor('D')
    d=h.groupby(lab).agg(o=('o','first'),h=('h','max'),l=('l','min'),c=('c','last'),spr=('spr','median'),n=('c','size'))
    return d[d.n>=12]

@nb.njit(cache=True)
def sim(o,h,l,c,sig,stopd,tgtd,maxhold,cost,sx,swl,sws,nights,feas):
    """sig[i] in {-1,0,1}: signal at close of bar i, enter open i+1. Returns trades (entry_i, exit_i, side, R, kind)."""
    n=len(o); out=np.zeros((n,6)); k=0; i=0
    while i < n-1:
        s=sig[i]
        if s==0 or not feas[i]:
            i+=1; continue
        e=o[i+1]; sd=stopd[i]; td=tgtd[i]
        if sd<=0 or e!=e:
            i+=1; continue
        stop=e-s*sd; tgt=e+s*td
        j=i+1; ex=np.nan; kind=0; swp=0.0
        last=min(i+maxhold, n-1)
        while True:
            if s>0:
                if o[j]<=stop and j>i+1: ex=o[j]-sx; kind=1; break
                if l[j]<=stop: ex=stop-sx; kind=1; break
                if td>0 and h[j]>=tgt: ex=tgt; kind=2; break
            else:
                if o[j]>=stop and j>i+1: ex=o[j]+sx; kind=1; break
                if h[j]>=stop: ex=stop+sx; kind=1; break
                if td>0 and l[j]<=tgt: ex=tgt; kind=2; break
            if j>=last: ex=c[j]; kind=3; break
            swp+= nights[j]*(swl[j] if s>0 else sws[j])
            j+=1
        R=(s*(ex-e)-cost[i]+swp)/sd
        out[k,0]=i+1; out[k,1]=j; out[k,2]=s; out[k,3]=R; out[k,4]=kind; out[k,5]=(s*(ex-e))/sd
        k+=1; i=j
    return out[:k]

def cost_arrays(sym, bars, stress=False):
    sp=SPEC[sym]; px=bars.c.values; spr=np.nan_to_num(bars.spr.values)
    m=1.5 if stress else 1.0
    if sym=='XAUUSD':
        cost=np.maximum(spr+0.000036*px,0.35); cost=np.full_like(px,0.69) if stress else cost
        sx=0.10*(2 if stress else 1)
    else:
        com=sp['com'] if sp['com'] is not None else 0.14/1000*(px if sym.startswith('USD') else 1/0.85)  # USDxxx: $0.14 -> quote units
        if sym=='EURGBP': com=0.14/1000*0.79
        if sym in ('XAGUSD','US500','US30','DE40'): com=0.0
        slip=sp['slip']*(5/3 if stress and sp['com'] is not None else (2 if stress else 1))
        cost=np.maximum(spr,sp['tab'])*m+2*slip+com
        sx=sp['sx']*(2 if stress else 1)
    if sp['sw']=='gold': swl=-px*0.065/360; sws=-px*0.02/360
    elif sp['sw']=='rate5': swl=-px*0.05/360; sws=-px*0.05/360
    else:
        swl=np.full_like(px,sp['sw'][0]); sws=np.full_like(px,sp['sw'][1])
    if stress:
        swl=np.where(swl<0,swl*1.5,swl); sws=np.where(sws<0,sws*1.5,sws)
    return cost, sx, swl, sws

def upu_min(sym, px):
    u=SPEC[sym]['upu']
    if u is None: return 1000/px
    if u=='GBP': return 1000*1.27
    return float(u)*np.ones_like(px) if np.ndim(px) else float(u)

@nb.njit(cache=True)
def sim_all(o,h,l,c,sig,stopd,tgtd,maxhold,cost,sx,swl,sws,nights,feas):
    """Like sim but evaluates EVERY signal independently (no one-position rule). Returns (entry_i, exit_i, side, R, kind, grossR)."""
    n=len(o); out=np.zeros((n,6)); k=0
    for i in range(n-1):
        s=sig[i]
        if s==0 or not feas[i]: continue
        e=o[i+1]; sd=stopd[i]; td=tgtd[i]
        if sd<=0 or e!=e: continue
        stop=e-s*sd; tgt=e+s*td
        j=i+1; ex=np.nan; kind=0; swp=0.0
        last=min(i+maxhold, n-1)
        while True:
            if s>0:
                if o[j]<=stop and j>i+1: ex=o[j]-sx; kind=1; break
                if l[j]<=stop: ex=stop-sx; kind=1; break
                if td>0 and h[j]>=tgt: ex=tgt; kind=2; break
            else:
                if o[j]>=stop and j>i+1: ex=o[j]+sx; kind=1; break
                if h[j]>=stop: ex=stop+sx; kind=1; break
                if td>0 and l[j]<=tgt: ex=tgt; kind=2; break
            if j>=last: ex=c[j]; kind=3; break
            swp+= nights[j]*(swl[j] if s>0 else sws[j])
            j+=1
        out[k,0]=i+1; out[k,1]=j; out[k,2]=s; out[k,3]=(s*(ex-e)-cost[i]+swp)/sd; out[k,4]=kind; out[k,5]=(s*(ex-e))/sd
        k+=1
    return out[:k]
