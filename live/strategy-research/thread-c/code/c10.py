"""C10 FX liquidity-shock reversal (L) + Asia-session decomposition (S). PREREG_C10_LIQUIDITY_SHOCK_SESSION_FX_20261212.md (sha 3df8f5d3...)."""
import numpy as np, pandas as pd, glob, os, sys, math, re
from zoneinfo import ZoneInfo
B=os.path.dirname(os.path.abspath(__file__))+'/..'; SR=B+'/..'
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c9 import load, mct
FX7=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']
X10=['AUDJPY','AUDNZD','CADJPY','EURAUD','EURCHF','EURJPY','GBPAUD','GBPCAD','GBPJPY','GBPNZD']
TAB={'EURUSD':1.0,'AUDUSD':1.2,'GBPUSD':1.4,'NZDUSD':1.6,'USDJPY':1.0,'USDCAD':1.6,'USDCHF':1.6}
for x in X10: TAB[x]=2.0
QCONV={'USD':None,'JPY':('USDJPY',-1),'NZD':('NZDUSD',1),'AUD':('AUDUSD',1),'CAD':('USDCAD',-1),'CHF':('USDCHF',-1)}
ET=ZoneInfo('America/New_York'); MON={m:i+1 for i,m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'])}
def news():
    rows=[]
    for f in sorted(glob.glob(f'{B}/data/ff_calendar/20*_*.csv')):
        y=int(os.path.basename(f).split('_')[0]); df=pd.read_csv(f,dtype=str,keep_default_na=False); lt=None; ld=None
        for r in df.itertuples():
            mm=re.match(r'([A-Za-z]{3})([A-Za-z]{3}) (\d+)',r.Date.strip())
            if not mm: continue
            d=(y,MON[mm.group(2)],int(mm.group(3))); t=r.Time.strip()
            if t=='' and ld==d: t=lt
            lt=t; ld=d; tm=re.match(r'(\d+):(\d+)(am|pm)',t or '')
            if not tm or not r.Impact.startswith('High'): continue
            h=int(tm.group(1))%12+(12 if tm.group(3)=='pm' else 0)
            rows.append((pd.Timestamp(year=d[0],month=d[1],day=d[2],hour=h,minute=int(tm.group(2)),tz=ET).tz_convert('UTC').tz_localize(None),r.Currency))
    n=pd.DataFrame(rows,columns=['t','ccy']); return {c:np.sort(g.t.values) for c,g in n.groupby('ccy')}
NEWS_END=np.datetime64('2023-04-01')
def near_news(N,p,t):
    for c in (p[:3],p[3:]):
        a=N.get(c)
        if a is None: continue
        k=np.searchsorted(a,t-np.timedelta64(30,'m'))
        if k<len(a) and a[k]<=t+np.timedelta64(15,'m'): return True
    return False
def qval(P,p,t):
    q=p[3:]
    if q=='USD': return 1.0
    s,sg=QCONV[q]; c=P[s][0].close; v=c.iloc[max(0,c.index.searchsorted(t)-1)]
    return v if sg>0 else 1.0/v
def trade(P,p,i,side,j_exit,stress):
    df,atr,A=P[p]; o,h,l,sp,ts=A; pip=0.01 if p.endswith('JPY') else 1e-4; pt=pip/10
    t=pd.Timestamp(ts[i]); a=atr.asof(t.normalize())
    if not a>0: return None
    stopd=0.5*a; q=qval(P,p,t)
    if 1000*stopd*q>37.5: return None
    e=o[i]; stop=e-side*stopd; seg=l[i:j_exit] if side>0 else h[i:j_exit]
    hit=np.nonzero(seg<=stop)[0] if side>0 else np.nonzero(seg>=stop)[0]
    if len(hit): ex=stop; xj=i+hit[0]; st=True
    else: ex=o[j_exit]; xj=j_exit; st=False
    m1,m2,ss=(1.5,0.5,2) if stress else (1.0,0.3,1)
    cost=max(sp[i]*pt,TAB[p]*pip)*m1+2*m2*pip+0.14/(1000*q)+(ss*pip if st else 0)
    g=side*(ex-e); return dict(pair=p,entry=t,exit=pd.Timestamp(ts[xj]),side=side,G=g/stopd,R=(g-cost)/stopd)
def prep(p):
    df,atr=load(p); ts=df.index.values
    A=(df.open.values,df.high.values,df.low.values,df.spread_points.values.astype(float),ts)
    r=np.log(df.close).diff(); z=(r/r.rolling(1920,min_periods=1000).std().shift(1)).values
    hr=df.index.hour; v=df.tick_volume.astype(float)
    vr=(v/v.groupby(hr).transform(lambda s: s.rolling(20,min_periods=10).median().shift(1))).values
    wk=df.index.weekday.values; mins=(df.index - (df.index.normalize()-pd.to_timedelta(df.index.weekday,'D'))).total_seconds().values/60
    return df,atr,A,z,vr,hr.values,wk,df.index.minute.values,mins
def famL(P,X,p,k,vol,dirn,stress):
    df,atr,A,z,vr,hr,wk,mi,mins=X[p]; ts=A[4]; out=[]; busy=-1
    weekopen=np.r_[True,np.diff(ts).astype('timedelta64[h]').astype(int)>24]
    # first 4h of week: within 4h after a >24h gap
    lastopen=np.maximum.accumulate(np.where(weekopen,np.arange(len(ts)),0))
    idx=np.nonzero((hr>=7)&(hr<=18)&(wk<5)&(np.abs(np.nan_to_num(z))>=k))[0]
    for s in idx:
        i=s+1
        if i<=busy or i+4>=len(ts): continue
        if (ts[s]-ts[lastopen[s]])<np.timedelta64(4,'h'): continue
        if vol=='thin' and not vr[s]<1.25: continue
        if vol=='thick' and not vr[s]>=2.0: continue
        if ts[s]<NEWS_END and near_news(N,p,ts[s]): continue
        if pd.Timestamp(ts[i]).normalize()!=pd.Timestamp(ts[s]).normalize(): continue
        j=i+4; cap=pd.Timestamp(ts[i]).normalize()+pd.Timedelta(hours=19,minutes=45)
        while j>i+1 and pd.Timestamp(ts[j])>cap: j-=1
        if (ts[j]-ts[i])>np.timedelta64(75,'m'): continue   # data gap
        side=-np.sign(z[s]) if dirn=='fade' else np.sign(z[s])
        t=trade(P,p,i,int(side),j,stress)
        if t: out.append(t); busy=j
    return out
def famS(P,X,p,qk,dirn,exit_h,stress):
    df,atr,A,z,vr,hr,wk,mi,mins=X[p]; ts=A[4]; o=A[0]; out=[]
    D=pd.Series(np.arange(len(ts)),index=df.index)
    for day,g in D.groupby(df.index.normalize()):
        if day.weekday()>=5: continue
        t=g.index; ii=g.values
        def at(H,M=0):
            k=np.nonzero((t.hour==H)&(t.minute==M))[0]; return ii[k[0]] if len(k) else None
        a0=at(1); c6=at(6,45); e=at(7); x=at(exit_h)
        if None in (a0,c6,e,x): continue
        if day.weekday()==0: continue  # Asia window inside first 4h of week on Mondays
        Asia=df.close.values[c6]-o[a0]; a=atr.asof(day)
        if not a>0 or abs(Asia)<qk*a: continue
        side=-np.sign(Asia) if dirn=='fade' else np.sign(Asia)
        tr=trade(P,p,e,int(side),x,stress)
        if tr: out.append(tr)
    return out
def stats(v,b,s,rng):
    Db=b[b.entry<'2018-01-01']; Vb=b[(b.entry>='2018-01-01')&(b.entry<'2025-01-01')]; Vs=s[(s.entry>='2018-01-01')&(s.entry<'2025-01-01')]
    if len(Vb)<20 or len(Db)<20: return dict(v=v,Dn=len(Db),Vn=len(Vb))
    G=Vb.G.values; cost=(Vb.G-Vb.R).values; act=Vb.R.sum()
    fl=np.array([((np.where(rng.random(len(G))<0.5,1,-1)*G)-cost).sum() for _ in range(1000)])
    yrs=Vb.groupby(Vb.entry.dt.year).R.sum(); cum=(Vb.R*37.5).cumsum(); Vn=Vb[Vb.entry<'2023-04-01']
    r=dict(v=v,Dn=len(Db),DmeanR=round(Db.R.mean(),4),Dt=round(mct(Db),2),Vn=len(Vb),VmeanR=round(Vb.R.mean(),4),VgrossR=round(Vb.G.mean(),4),Vt=round(mct(Vb),2),
           VsmeanR=round(Vs.R.mean(),4),twin_p=float((fl>=act).mean()),Vyears_pos=int((yrs>0).sum()),tpy=round(len(Vb)/7,1),
           Vnews_meanR=round(Vn.R.mean(),4),net37=round(float(Vb.R.sum()*37.5),1),maxDD37=round(float((cum.cummax()-cum).max()),1),
           PF=round(float(Vb.R[Vb.R>0].sum()/max(1e-9,-Vb.R[Vb.R<0].sum())),3))
    r['p_raw']=0.5*math.erfc(r['Vt']/math.sqrt(2)); return r
if __name__=='__main__':
    N=news(); ALL=FX7+X10; X={}; P={}
    for p in ALL:
        X[p]=prep(p); P[p]=X[p][:3]; print('loaded',p,flush=True)
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c10',exist_ok=True)
    units={'FX7':FX7,'X10':X10}
    specs=[('L',u,k,vol,d) for u in units for k in (3,4) for vol in ('all','thin','thick') for d in ('fade','follow')]+\
          [('S',u,q,d,eh) for u in units for q in (0.25,0.5) for d in ('fade','follow') for eh in (12,16)]
    for sp in specs:
        res={}
        for stress in (False,True):
            tl=[]
            for p in units[sp[1]]:
                tl+=famL(P,X,p,sp[2],sp[3],sp[4],stress) if sp[0]=='L' else famS(P,X,p,sp[2],sp[3],sp[4],stress)
            res[stress]=pd.DataFrame(tl).sort_values('entry').reset_index(drop=True)
        v='_'.join(map(str,sp)); res[False].to_csv(f'{B}/results/c10/C10_ledger_{v}.csv',index=False)
        rows.append(stats(v,res[False],res[True],rng)); print(rows[-1],flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.get('p_raw',pd.Series(1,index=R.index)).fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C10_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
