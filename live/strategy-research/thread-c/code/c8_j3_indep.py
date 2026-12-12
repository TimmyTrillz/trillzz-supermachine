"""Thread C independent re-implementation of B's J3/batch-9 gap-follow rule (g 1.0, R 30, no volume filter, hold close),
written from PREREG_HR_BATCH9 text only (not from gc9.py), to cross-check B's code. Selection set US13 2015-2024 only."""
import numpy as np, pandas as pd, glob, os, sys
from zoneinfo import ZoneInfo
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from c5_struct import to_utc
SRC='/mnt/project-files/strategy-research/data/mt5_newsymbols'; OUT=os.path.dirname(os.path.abspath(__file__))+'/../results'
US13=['AAPL','MSFT','NVDA','AMZN','GOOG','META','TSLA','AMD','NFLX','INTC','NKE','KO','BABA']
SKIP={'META':'2022-06-09','GOOG':'2014-04-04'}; ET=ZoneInfo('America/New_York')
def load(s):
    fs=sorted(glob.glob(f'{SRC}/{s}_M15_*.csv')); df=pd.concat([pd.read_csv(f) for f in fs])
    st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M'); u=pd.DatetimeIndex(to_utc(st.reset_index(drop=True)).values)
    df.index=u.tz_localize('UTC').tz_convert(ET).tz_localize(None); df=df[~df.index.duplicated()].sort_index()
    tod=df.index.hour*60+df.index.minute; df=df[(tod>=570)&(tod<960)]   # 09:30-16:00 ET cash session
    if s in SKIP: df=df[df.index>=SKIP[s]]
    return df
def run(s, g=1.0, R=30, spread=0.0005, stress=False, delay=0):
    df=load(s); day=df.index.normalize(); out=[]
    d=df.groupby(day).agg(o=('open','first'),h=('high','max'),l=('low','min'),c=('close','last'),n=('open','size'))
    d=d[d.n>=20]
    tr=np.maximum(d.h-d.l,np.maximum(abs(d.h-d.c.shift()),abs(d.l-d.c.shift()))); atr=tr.rolling(14).mean().shift(1); pc=d.c.shift(1)
    sp=spread*(2 if stress else 1); sl=0.0003; com=0.00004
    for dt in d.index:
        if dt<pd.Timestamp('2015-01-01') or np.isnan(atr[dt]) or np.isnan(pc[dt]): continue
        bars=df[day==dt]
        if bars.index[0].hour*60+bars.index[0].minute!=570: continue
        gap=bars.open.iloc[0]-pc[dt]
        if abs(gap)<g*atr[dt]: continue
        side=1 if gap>0 else -1; nb=R//15; orb=bars.iloc[:nb]; ORH,ORL=orb.high.max(),orb.low.min()
        win=bars.iloc[nb:nb+12+delay]; rest=bars.iloc[nb:]
        e=None
        for k in range(len(win)):
            b=win.iloc[k]
            if (side>0 and b.high>=ORH) or (side<0 and b.low<=ORL):
                if delay:
                    if k+delay>=len(rest): break
                    k=k+delay; e=rest.open.iloc[k]
                else:
                    e=max(ORH,b.open) if side>0 else min(ORL,b.open)
                break
        if e is None: continue
        stop=ORL if side>0 else ORH; stopd=side*(e-stop)
        if stopd<=0: continue
        units=min(37.5/stopd,5000.0/e)
        seg=rest.iloc[k:]; ex=None; stopped=False
        for j in range(len(seg)):
            b=seg.iloc[j]
            if (side>0 and b.low<=stop) or (side<0 and b.high>=stop):
                ex=stop if j>0 or delay else stop; 
                if j>0 and ((side>0 and b.open<stop) or (side<0 and b.open>stop)): ex=b.open
                stopped=True; break
        if ex is None: ex=seg.close.iloc[-1]
        cost=e*(sp+2*sl*(5/3 if stress else 1)+2*com)+(e*sl if stopped else 0)
        pnl=units*(side*(ex-e)-cost)
        out.append(dict(sym=s,date=dt,side=side,entry=e,exit=ex,R=pnl/37.5,capped=units<37.5/stopd-1e-9))
    return out
if __name__=='__main__':
    res={}
    for tag,kw in [('base',{}),('stress',{'stress':True}),('delay1',{'delay':1}),('opencost',{'spread':0.0015})]:
        L=pd.DataFrame(sum([run(s,**kw) for s in US13],[]))
        L.to_csv(f'{OUT}/C8_J3_INDEP_US13_{tag}.csv',index=False)
        D=L[L.date<'2022-01-01']; V=L[L.date>='2022-01-01']
        t=lambda x: round(x.R.mean()/x.R.std()*np.sqrt(len(x)),2)
        res[tag]=dict(n=len(L),mean=round(L.R.mean(),4),t=t(L),D_n=len(D),D_mean=round(D.R.mean(),4),V_n=len(V),V_mean=round(V.R.mean(),4),V_t=t(V),
                      drop_top5=round(L.drop(L.R.nlargest(5).index).R.mean(),4),no_NVDA_TSLA=round(L[~L.sym.isin(['NVDA','TSLA','AMD','META'])].R.mean(),4),
                      by_sym=L.groupby('sym').R.sum().round(1).to_dict())
        print(tag,res[tag],flush=True)
    pd.DataFrame(res).T.to_csv(f'{OUT}/C8_J3_INDEP_US13_summary.csv')
