"""C6 M80 rebuild. See PREREG_C6_M80_REBUILD_20261212.md (sha 203771e4...)."""
import numpy as np, pandas as pd, glob, os, sys, json, math
B=os.path.dirname(os.path.abspath(__file__))+'/..'; SR=B+'/..'
sys.path.insert(0,SR+'/shared'); import challenge_sim as CS
TAB={'AUDJPY':2.0,'CADJPY':2.0,'AUDUSD':1.2,'NZDUSD':1.6,'USDJPY':1.0,'USDCHF':1.6}
SIGN={'AUDJPY':-1,'CADJPY':-1,'AUDUSD':-1,'NZDUSD':-1,'USDJPY':-1,'USDCHF':-1}  # position = SIGN*sign(r): r>0 -> sell all
LEGS={'AJ':['AUDJPY'],'XJ2':['AUDJPY','CADJPY'],'M4':['AUDUSD','NZDUSD','USDJPY','USDCHF']}
def rd(fs):
    df=pd.concat([pd.read_csv(f) for f in fs]); df.index=pd.to_datetime(df.server_time,format='%Y.%m.%d %H:%M')
    return df[~df.index.duplicated()].sort_index()
def files(sym):
    fs=glob.glob(f'{B}/data/mt5_fx/{sym}_M15_*.csv')+glob.glob(f'{SR}/data/mt5_newsymbols/{sym}_M15_*.csv')
    if sym=='US500': fs=[f for f in glob.glob(f'{B}/data/mt5_fx/US500_M15_*.csv') if int(f[-8:-4])<=2015]+glob.glob(f'{B}/data/mt5_idx/US500_M15_*.csv')
    fs=[f for f in fs if 2012<=int(f[-8:-4])<=2024]; return sorted(set(fs),key=lambda f:f[-8:-4])
def load_all():
    D={s:rd(files(s)) for s in ['US500']+list(TAB)}
    return D
def daily(df):
    g=df.groupby(df.index.normalize()); return pd.DataFrame(dict(o=g.open.first(),h=g.high.max(),l=g.low.min(),c=g.close.last()))
def usdq(sym,D,t):
    q=sym[3:]
    if q=='USD': return 1.0
    if q=='JPY': return 1.0/D['USDJPY'].close.asof(t)
    if q=='CHF': return 1.0/D['USDCHF'].close.asof(t)
def build(D,stress):
    us=daily(D['US500']).c; r=us.pct_change(); z=r/r.rolling(60).std().shift(1)
    sig=pd.DataFrame(dict(r=r,z=z)).dropna(); sig=sig[sig.r!=0]
    m=2 if False else 1
    sp_m=1.5 if stress else 1.0; sl_m=5/3 if stress else 1.0; sx=2 if stress else 1; sw_m=1.5 if stress else 1.0
    legrec={}
    for s in TAB:
        df=D[s]; dd=daily(df); tr=np.maximum(dd.h-dd.l,np.maximum(abs(dd.h-dd.c.shift()),abs(dd.l-dd.c.shift()))); atr=tr.rolling(20).mean()
        days=dd.index; ts=df.index.values; o=df.open.values; h=df.high.values; l=df.low.values; spr=df.spread_points.values
        pip=0.01 if s.endswith('JPY') else 1e-4; pt=0.001 if s.endswith('JPY') else 1e-5
        rec={}
        for d in sig.index:
            k=days.searchsorted(d,side='right')
            if k>=len(days)-1: continue
            ed=days[k]; 
            if (ed-d).days>4: continue
            a=atr.iloc[k-1]
            if np.isnan(a): continue
            for T in (1,2):
                xd=days[k] if T==1 else days[k+1]
                i=np.searchsorted(ts,np.datetime64(ed+pd.Timedelta(hours=4))); j=np.searchsorted(ts,np.datetime64(xd+pd.Timedelta(hours=22)))
                if i>=len(ts) or j>=len(ts) or j<=i or pd.Timestamp(ts[i]).normalize()!=ed: continue
                rec[(d,T)]=(i,j,a)
        legrec[s]=(rec,ts,o,h,l,spr,pip,pt)
    out=[]
    for d,row in sig.iterrows():
        dirn=np.sign(row.r)
        for L,legs in LEGS.items():
            for T in (1,2):
                if not all((d,T) in legrec[s][0] for s in legs): continue
                Rs=[]; Gs=[]; feas=True; et=None; xt=None
                for s in legs:
                    rec,ts,o,h,l,spr,pip,pt=legrec[s]; i,j,a=rec[(d,T)]; side=SIGN[s]*dirn
                    stopd=2*a; e=o[i]; stop=e-side*stopd
                    if 1000*stopd*usdq(s,D,pd.Timestamp(ts[i]))>37.5/len(legs): feas=False; break
                    seg_h=h[i:j]; seg_l=l[i:j]
                    hit=np.nonzero(seg_l<=stop)[0] if side>0 else np.nonzero(seg_h>=stop)[0]
                    if len(hit): ex=stop; stopped=True; xj=i+hit[0]
                    else: ex=o[j]; stopped=False; xj=j
                    nights=0
                    if T==2:
                        nights=1; wd=pd.Timestamp(ts[i]).weekday()
                        if wd==2: nights=3
                    com=0.14/(1000*usdq(s,D,pd.Timestamp(ts[i])))
                    cost=max(spr[i]*pt,TAB[s]*pip)*sp_m+2*0.3*pip*sl_m+com+(sx*pip if stopped else 0)+0.5*pip*nights*sw_m
                    g=side*(ex-e); Gs.append(g/stopd/len(legs)); Rs.append((g-cost)/stopd/len(legs))
                    et=pd.Timestamp(ts[i]) if et is None else min(et,pd.Timestamp(ts[i])); xt=pd.Timestamp(ts[xj]) if xt is None else max(xt,pd.Timestamp(ts[xj]))
                if not feas: continue
                out.append(dict(sig=d,entry=et,exit=xt,L=L,T=T,az=abs(row.z),R=sum(Rs),G=sum(Gs)))
    return pd.DataFrame(out)
def mct(df):
    R=df.R.values; n=len(R); mu=R.mean(); mo=df.entry.dt.to_period('M')
    se=math.sqrt(((df.assign(e=R-mu).groupby(mo).e.sum())**2).sum())/n
    return mu/se if se>0 else 0.0
def pval_t(t):  # two-sided normal approx
    return math.erfc(abs(t)/math.sqrt(2))
def metrics(v,risk=37.5):
    cum=(v.sort_values('exit').R*risk).cumsum(); dd=float((cum.cummax()-cum).max()) if len(cum) else 0
    months=max(1,(v.entry.max()-v.entry.min()).days/30.44)
    return dict(net=round(float(v.R.sum()*risk),1),maxDD=round(dd,1),tpm=round(len(v)/months,2))
if __name__=='__main__':
    res=[]; ledgers={}
    if '--reuse' in sys.argv:
        tb=pd.read_csv(f'{B}/results/C6_ledger_base.csv',parse_dates=['sig','entry','exit']); ts_=pd.read_csv(f'{B}/results/C6_ledger_stress.csv',parse_dates=['sig','entry','exit'])
    else:
        D=load_all(); tb=build(D,False); ts_=build(D,True)
    tb.to_csv(f'{B}/results/C6_ledger_base.csv',index=False); ts_.to_csv(f'{B}/results/C6_ledger_stress.csv',index=False)
    rng=np.random.default_rng(20261212)
    for L in LEGS:
        for q in (0,1.0,1.5):
            for T in (1,2):
                sel=lambda t:t[(t.L==L)&(t['T']==T)&(t.az>=q)]
                b=sel(tb); s=sel(ts_)
                Db=b[(b.entry>='2012-09-01')&(b.entry<'2018-01-01')]; Vb=b[(b.entry>='2018-01-01')&(b.entry<'2025-01-01')]
                Vs=s[(s.entry>='2018-01-01')&(s.entry<'2025-01-01')]
                if len(Vb)<20: res.append(dict(L=L,q=q,T=T,Vn=len(Vb))); continue
                cost=(Vb.G-Vb.R).values; G=Vb.G.values; act=Vb.R.sum()
                flips=np.array([((np.where(rng.random(len(G))<0.5,1,-1)*G)-cost).sum() for _ in range(1000)])
                yrs=Vb.groupby(Vb.entry.dt.year).R.sum()
                row=dict(L=L,q=q,T=T,Dn=len(Db),DmeanR=round(Db.R.mean(),4),Dt=round(mct(Db),2),Vn=len(Vb),VmeanR=round(Vb.R.mean(),4),VgrossR=round(Vb.G.mean(),4),
                         Vt=round(mct(Vb),2),VsmeanR=round(Vs.R.mean(),4),Vst=round(mct(Vs),2),twin_p=float((flips>=act).mean()),Vyears_pos=int((yrs>0).sum()),Vyears=len(yrs))
                row.update({f'V_{k}':v for k,v in metrics(Vb).items()})
                row['p_raw']=pval_t(row['Vt'])/2 if row['Vt']>0 else 1.0
                res.append(row); print(row,flush=True)
    R=pd.DataFrame(res)
    # Holm
    ps=R.p_raw.fillna(1).values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run=0
    for rank,i in enumerate(order): run=max(run,min(1,(m-rank)*ps[i])); adj[i]=run
    R['p_holm']=adj
    # challenge sim only for variants passing G1-G4 cheaply, plus best 3 by V t
    R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    top=R.sort_values('Vt',ascending=False).head(4)
    for idx,row in top.iterrows():
        v=tb[(tb.L==row.L)&(tb['T']==row['T'])&(tb.az>=row.q)&(tb.entry>='2018-01-01')&(tb.entry<'2025-01-01')][['entry','exit','R']]
        bs=CS.bootstrap(v,37.5,365,1500,0); z=v.assign(R=v.R-v.R.mean()); bz=CS.bootstrap(z,37.5,365,1500,0)
        R.loc[idx,'pass']=bs['pass_']; R.loc[idx,'breach']=bs['breach']; R.loc[idx,'pass_zero']=bz['pass_']; R.loc[idx,'breach_zero']=bz['breach']
        R.loc[idx,'G5']=(bs['pass_']>=2*bz['pass_']) and bs['breach']<=0.25
        print(row.L,row.q,row.T,bs,bz,flush=True)
    R.to_csv(f'{B}/results/C6_results.csv',index=False); print(R.to_string())
