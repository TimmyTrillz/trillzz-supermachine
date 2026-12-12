"""C7 M36 macro surprise with the free FF calendar archive. PREREG_C7_M36_MACRO_SURPRISE_20261212.md (sha 56b75e6e...)."""
import numpy as np, pandas as pd, glob, os, sys, re, math
from zoneinfo import ZoneInfo
B=os.path.dirname(os.path.abspath(__file__))+'/..'; SR=B+'/..'
sys.path.insert(0,SR+'/shared'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import challenge_sim as CS
from c5_struct import to_utc
PAIR={'EUR':'EURUSD','GBP':'GBPUSD','AUD':'AUDUSD','NZD':'NZDUSD','CAD':'USDCAD','JPY':'USDJPY','CHF':'USDCHF'}
TAB={'EURUSD':1.0,'GBPUSD':1.4,'AUDUSD':1.2,'NZDUSD':1.6,'USDJPY':1.0,'USDCAD':1.6,'USDCHF':1.6}
MON={m:i for i,m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'],1)}
NEG=['Unemployment Rate','Unemployment Claims','Claimant Count','Unemployment Change']
EXC=['Crude Oil','Natural Gas','Auction','Bond']
ET=ZoneInfo('America/New_York')
def num(x):
    x=str(x).strip()
    if not x: return np.nan
    m=re.search(r'-?\d+(\.\d+)?',x.replace(',',''))
    return float(m.group()) if m else np.nan
def calendar():
    rows=[]
    for f in sorted(glob.glob(f'{B}/data/ff_calendar/20*_*.csv')):
        y=int(os.path.basename(f).split('_')[0]); df=pd.read_csv(f,dtype=str,keep_default_na=False); last_t=None; last_d=None
        for r in df.itertuples():
            ds=r.Date.strip(); mm=re.match(r'([A-Za-z]{3})([A-Za-z]{3}) (\d+)',ds)
            if not mm: continue
            d=(y,MON[mm.group(2)],int(mm.group(3)))
            t=r.Time.strip()
            if t=='' and last_d==d: t=last_t
            last_t=t; last_d=d
            tm=re.match(r'(\d+):(\d+)(am|pm)',t or '')
            if not tm: continue
            h=int(tm.group(1))%12+(12 if tm.group(3)=='pm' else 0)
            ts=pd.Timestamp(year=d[0],month=d[1],day=d[2],hour=h,minute=int(tm.group(2)),tz=ET).tz_convert('UTC').tz_localize(None)
            rows.append(dict(t=ts,ccy=r.Currency,imp=r.Impact,desc=r.Description,a=num(r.Actual),f=num(r.Forecast)))
    c=pd.DataFrame(rows)
    c=c[c.ccy.isin(list(PAIR)+['USD'])&c.imp.str.match('(High|Medium)')&c.a.notna()&c.f.notna()]
    c=c[~c.desc.str.contains('|'.join(EXC))]
    c['dir']=np.where(c.desc.str.contains('|'.join(NEG)),-1,1)
    c['s']=c.dir*(c.a-c.f); c=c.sort_values('t').reset_index(drop=True)
    z=np.full(len(c),np.nan)
    for (cc,ds),g in c.groupby(['ccy','desc']):
        sv=g.s.values
        for k,i in enumerate(g.index):
            if k>=8:
                sd=np.std(sv[:k],ddof=1)
                if sd>0: z[i]=sv[k]/sd
    c['z']=z; c['high']=c.imp.str.startswith('High'); return c
def prices():
    P={}
    for p in TAB:
        fs=sorted(glob.glob(f'{B}/data/mt5_fx/{p}_M15_*.csv')); fs=[f for f in fs if int(f[-8:-4])<=2023]
        df=pd.concat([pd.read_csv(f) for f in fs]); st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M')
        df.index=pd.DatetimeIndex(to_utc(st.reset_index(drop=True)).values); df=df[~df.index.duplicated()].sort_index()
        g=df.groupby(df.index.normalize()); d=pd.DataFrame(dict(h=g.high.max(),l=g.low.min(),c=g.close.last()))
        tr=np.maximum(d.h-d.l,np.maximum(abs(d.h-d.c.shift()),abs(d.l-d.c.shift()))); atr=tr.rolling(20).mean().shift(1)
        P[p]=(df,atr)
    return P
def usdq(p,px): return 1.0 if p.endswith('USD') else 1.0/px
def trade(P,p,side,t_entry,t_exit,stopk,stress,news):
    df,atr=P[p]; ts=df.index.values; i=np.searchsorted(ts,np.datetime64(t_entry))
    if i>=len(ts) or (pd.Timestamp(ts[i])-t_entry)>pd.Timedelta(hours=2): return None
    j=np.searchsorted(ts,np.datetime64(t_exit))
    if j>=len(ts) or j<=i: return None
    a=atr.asof(pd.Timestamp(ts[i]).normalize())
    if not a>0: return None
    pip=0.01 if p.endswith('JPY') else 1e-4; pt=pip/10; o=df.open.values; e=o[i]; stopd=stopk*a; stop=e-side*stopd
    if 1000*stopd*usdq(p,e)>37.5: return None
    seg=df.low.values[i:j] if side>0 else df.high.values[i:j]
    hit=np.nonzero(seg<=stop)[0] if side>0 else np.nonzero(seg>=stop)[0]
    if len(hit): ex=stop; xj=i+hit[0]; stopped=True
    else: ex=o[j]; xj=j; stopped=False
    tE=pd.Timestamp(ts[i]); tX=pd.Timestamp(ts[xj]); nights=0; d=tE.normalize()
    while d<tX.normalize():
        d+=pd.Timedelta(days=1)
        if d.weekday()<5: nights+=3 if d.weekday()==3 else 1
    m1=1.5 if stress else 1; m2=5/3 if stress else 1
    cost=max(df.spread_points.values[i]*pt,TAB[p]*pip)*m1+2*0.3*pip*m2+(news*(2 if stress else 1))*pip+0.14/(1000*usdq(p,e))+((2 if stress else 1)*pip if stopped else 0)+0.5*pip*nights*(1.5 if stress else 1)
    g=side*(ex-e)
    return dict(pair=p,entry=tE,exit=tX,side=side,G=g/stopd,R=(g-cost)/stopd)
def e1(C,P,imp,H,zf,stress):
    ev=C if imp=='HM' else C[C.high]
    if zf: ev=ev[ev.z.abs()>=1]
    ev=ev[ev.s!=0]; out=[]; busy={}
    for r in ev.itertuples():
        te=r.t+pd.Timedelta(minutes=30); hr=te.hour
        if hr>=20 or hr<1: continue
        tgt=[('EURUSD',-1),('USDJPY',1)] if r.ccy=='USD' else [(PAIR[r.ccy],1 if PAIR[r.ccy].startswith(r.ccy) else -1)]
        for p,o in tgt:
            if p not in P or busy.get(p,pd.Timestamp(0))>te: continue
            side=int(np.sign(r.s))*o; x=trade(P,p,side,te,te+pd.Timedelta(hours=H),1.5,stress,1.0)
            if x: out.append(x); busy[p]=x['exit']
    return pd.DataFrame(out)
def e2(C,P,W,K,stress):
    cz=C[C.z.notna()]; mons=pd.date_range('2010-03-01','2023-03-31',freq='W-MON')[::K]; out=[]
    for m in mons:
        t=m+pd.Timedelta(hours=8); w=cz[(cz.t<t)&(cz.t>=t-pd.Timedelta(days=W))]; si=w.groupby('ccy').z.sum()
        sc={}
        for c,p in PAIR.items():
            if p not in P: continue
            b,q=p[:3],p[3:]; sc[p]=si.get(b,0.0)-si.get(q,0.0)
        rk=sorted(sc,key=sc.get)
        for p,side in [(rk[-1],1),(rk[-2],1),(rk[0],-1),(rk[1],-1)]:
            x=trade(P,p,side,t,t+pd.Timedelta(weeks=K),3.0,stress,0.0)
            if x: out.append(x)
    return pd.DataFrame(out)
def mct(df):
    R=df.R.values; n=len(R); mu=R.mean(); mo=df.entry.dt.to_period('M')
    se=math.sqrt(((df.assign(e=R-mu).groupby(mo).e.sum())**2).sum())/n
    return mu/se if se>0 else 0.0
def metrics(v,risk=37.5):
    cum=(v.sort_values('exit').R*risk).cumsum(); dd=float((cum.cummax()-cum).max()) if len(cum) else 0
    months=max(1,(v.entry.max()-v.entry.min()).days/30.44)
    return dict(net=round(float(v.R.sum()*risk),1),maxDD=round(dd,1),tpm=round(len(v)/months,2))
if __name__=='__main__':
    C=calendar(); C.to_csv(f'{B}/results/C7_events.csv',index=False); print('events',len(C),C.groupby(C.t.dt.year).size().to_dict(),flush=True)
    P=prices(); rng=np.random.default_rng(20261212); rows=[]; L={}
    specs=[('E1',imp,H,zf) for imp in ('H','HM') for H in (4,24) for zf in (0,1)]+[('E2',W,K,None) for W in (30,90) for K in (1,4)]
    for sp in specs:
        tb={} 
        for stress in (False,True):
            tb[stress]=e1(C,P,sp[1],sp[2],sp[3],stress) if sp[0]=='E1' else e2(C,P,sp[1],sp[2],stress)
        b,s=tb[False],tb[True]; name='_'.join(map(str,sp)); b.to_csv(f'{B}/results/C7_ledger_{name}.csv',index=False); L[name]=b
        Db=b[b.entry<'2017-01-01']; Vb=b[(b.entry>='2017-01-01')&(b.entry<'2023-04-01')]; Vs=s[(s.entry>='2017-01-01')&(s.entry<'2023-04-01')]
        cost=(Vb.G-Vb.R).values; G=Vb.G.values; act=Vb.R.sum()
        flips=np.array([((np.where(rng.random(len(G))<0.5,1,-1)*G)-cost).sum() for _ in range(1000)])
        yrs=Vb[Vb.entry<'2023-01-01'].groupby(Vb.entry.dt.year).R.sum()
        row=dict(v=name,Dn=len(Db),DmeanR=round(Db.R.mean(),4),Dt=round(mct(Db),2),Vn=len(Vb),VmeanR=round(Vb.R.mean(),4),VgrossR=round(Vb.G.mean(),4),Vt=round(mct(Vb),2),
                 VsmeanR=round(Vs.R.mean(),4),twin_p=float((flips>=act).mean()),Vyears_pos=int((yrs>0).sum()),**{f'V_{k}':v for k,v in metrics(Vb).items()})
        row['p_raw']=0.5*math.erfc(row['Vt']/math.sqrt(2)); rows.append(row); print(row,flush=True)
    R=pd.DataFrame(rows); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run=0
    for rank,i in enumerate(order): run=max(run,min(1,(m-rank)*ps[i])); adj[i]=run
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=4; R['G4']=R.DmeanR>0
    for idx,row in R.sort_values('Vt',ascending=False).head(4).iterrows():
        b=L[row.v]; v=b[(b.entry>='2017-01-01')&(b.entry<'2023-04-01')][['entry','exit','R']]
        bs=CS.bootstrap(v,37.5,365,1500,0); bz=CS.bootstrap(v.assign(R=v.R-v.R.mean()),37.5,365,1500,0)
        R.loc[idx,'pass']=bs['pass_']; R.loc[idx,'breach']=bs['breach']; R.loc[idx,'pass_zero']=bz['pass_']; R.loc[idx,'G5']=(bs['pass_']>=2*bz['pass_']) and bs['breach']<=0.25
    R.to_csv(f'{B}/results/C7_results.csv',index=False); print(R.to_string())
