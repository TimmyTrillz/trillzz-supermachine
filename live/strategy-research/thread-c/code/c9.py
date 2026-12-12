"""C9 VIX regime -> next-day FX. PREREG_C9_VIX_REGIME_FX_20261212.md (sha 6d3687fb...)."""
import numpy as np, pandas as pd, glob, os, sys, math
B=os.path.dirname(os.path.abspath(__file__))+'/..'; SR=B+'/..'
sys.path.insert(0,SR+'/shared'); sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import challenge_sim as CS
from c5_struct import to_utc
TAB={'AUDJPY':2.0,'AUDUSD':1.2,'USDJPY':1.0}
def load(p):
    fs=sorted(glob.glob(f'{B}/data/mt5_fx/{p}_M15_*.csv'))+sorted(glob.glob(f'{SR}/data/mt5_newsymbols/{p}_M15_*.csv'))
    fs=[f for f in fs if int(f[-8:-4])<=2024]; seen={}; 
    for f in fs: seen.setdefault(os.path.basename(f),f)
    df=pd.concat([pd.read_csv(f) for f in sorted(seen.values(),key=lambda x:x[-8:-4])]); st=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M')
    df.index=pd.DatetimeIndex(to_utc(st.reset_index(drop=True)).values); df=df[~df.index.duplicated()].sort_index()
    g=df.groupby(df.index.normalize()); d=pd.DataFrame(dict(h=g.high.max(),l=g.low.min(),c=g.close.last()))
    tr=np.maximum(d.h-d.l,np.maximum(abs(d.h-d.c.shift()),abs(d.l-d.c.shift()))); return df,tr.rolling(20).mean().shift(1)
def signals():
    v=pd.read_csv(f'{B}/data/cboe/vix_vix9d_vix3m_2004_2024.csv',parse_dates=['date']).set_index('date')
    dl=np.log(v.vix).diff(); z=dl/dl.rolling(60).std().shift(1); ts=v.vix/v.vix3m
    S={}
    S['TS']=pd.Series(np.where(ts>=1.0,1,0),index=v.index)
    S['SF']=pd.Series(np.where(z>=1.5,1,np.where(z<=-1.5,-1,0)),index=v.index)
    S['SM']=-S['SF']
    return S
def usdq(p,px,P): return 1.0 if p.endswith('USD') else 1.0/px
def run(p,P,sig,T,stress):
    df,atr=P[p]; ts=df.index.values; o=df.open.values; h=df.high.values; l=df.low.values; spr=df.spread_points.values
    pip=0.01 if p.endswith('JPY') else 1e-4; pt=pip/10; fxdays=pd.DatetimeIndex(sorted(set(df.index.normalize()))); fxdays=fxdays[fxdays.weekday<5]
    m1,m2,mx,ms=(1.5,5/3,2,1.5) if stress else (1,1,1,1); out=[]; busy=pd.Timestamp(0)
    uj=P['USDJPY'][0].close if 'USDJPY' in P else None
    for d,s in sig[sig!=0].items():
        k=fxdays.searchsorted(d,side='right')
        if k+T-1>=len(fxdays): continue
        e_day=fxdays[k]
        if (e_day-d).days>4 or e_day<=busy: continue
        i=np.searchsorted(ts,np.datetime64(e_day+pd.Timedelta(hours=1))); j=np.searchsorted(ts,np.datetime64(fxdays[k+T-1]+pd.Timedelta(hours=19,minutes=45)))
        if i>=len(ts) or j>=len(ts) or j<=i or pd.Timestamp(ts[i]).normalize()!=e_day: continue
        a=atr.asof(e_day)
        if not a>0: continue
        side=int(s); e=o[i]; stopd=2*a; stop=e-side*stopd
        q=1.0 if p.endswith('USD') else 1.0/(uj.asof(pd.Timestamp(ts[i])) if uj is not None else 110.0)
        if 1000*stopd*q>37.5: continue
        seg=l[i:j] if side>0 else h[i:j]; hit=np.nonzero(seg<=stop)[0] if side>0 else np.nonzero(seg>=stop)[0]
        if len(hit): ex=stop; xj=i+hit[0]; st=True
        else: ex=o[j]; xj=j; st=False
        nights=0; dd=e_day
        while dd<pd.Timestamp(ts[xj]).normalize():
            dd+=pd.Timedelta(days=1)
            if dd.weekday()<5: nights+=3 if dd.weekday()==3 else 1
        cost=max(spr[i]*pt,TAB[p]*pip)*m1+2*0.3*pip*m2+0.14/(1000*q)+(mx*pip if st else 0)+0.5*pip*nights*ms
        g=side*(ex-e); out.append(dict(entry=pd.Timestamp(ts[i]),exit=pd.Timestamp(ts[xj]),side=side,G=g/stopd,R=(g-cost)/stopd)); busy=pd.Timestamp(ts[xj]).normalize()
    return pd.DataFrame(out)
def mct(df):
    R=df.R.values; n=len(R); mu=R.mean(); mo=df.entry.dt.to_period('M')
    se=math.sqrt(((df.assign(e=R-mu).groupby(mo).e.sum())**2).sum())/n
    return mu/se if se>0 else 0.0
if __name__=='__main__':
    P={p:load(p) for p in TAB}; S=signals(); rng=np.random.default_rng(20261212); rows=[]; L={}
    for p in TAB:
        for nm,T in [('TS',1),('TS',5),('SF',1),('SF',3),('SM',1),('SM',3)]:
            sg=S[nm].copy()
            if p=='USDJPY': pass   # risk-on = long USDJPY, same sign as AUD pairs
            b=run(p,P,sg,T,False); s=run(p,P,sg,T,True); v=f'{p}_{nm}_T{T}'; b.to_csv(f'{B}/results/C9_ledger_{v}.csv',index=False); L[v]=b
            Db=b[b.entry<'2018-01-01']; Vb=b[(b.entry>='2018-01-01')&(b.entry<'2025-01-01')]; Vs=s[(s.entry>='2018-01-01')&(s.entry<'2025-01-01')]
            if len(Vb)<20 or len(Db)<5: rows.append(dict(v=v,Vn=len(Vb),Dn=len(Db))); print(rows[-1]); continue
            cost=(Vb.G-Vb.R).values; G=Vb.G.values; act=Vb.R.sum()
            fl=np.array([((np.where(rng.random(len(G))<0.5,1,-1)*G)-cost).sum() for _ in range(1000)])
            yrs=Vb.groupby(Vb.entry.dt.year).R.sum(); cum=(Vb.R*37.5).cumsum()
            row=dict(v=v,Dn=len(Db),DmeanR=round(Db.R.mean(),4),Vn=len(Vb),VmeanR=round(Vb.R.mean(),4),VgrossR=round(Vb.G.mean(),4),Vt=round(mct(Vb),2),
                     VsmeanR=round(Vs.R.mean(),4),twin_p=float((fl>=act).mean()),Vyears_pos=int((yrs>0).sum()),tpy=round(len(Vb)/7,1),
                     net=round(float(Vb.R.sum()*37.5),1),maxDD=round(float((cum.cummax()-cum).max()),1))
            row['p_raw']=0.5*math.erfc(row['Vt']/math.sqrt(2)); rows.append(row); print(row,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C9_results.csv',index=False); print(R[['v','Dn','DmeanR','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','p_holm','G1','G2','G3','G4']].to_string())
