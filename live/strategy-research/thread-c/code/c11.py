"""C11 intraday equity -> FX transmission. PREREG_C11_EQUITY_TO_FX_INTRADAY_20261212.md"""
import numpy as np, pandas as pd, os, sys, math
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import c10
from c10 import prep, trade, B
from c9 import load, mct
RISK6=['AUDUSD','NZDUSD','USDJPY','AUDJPY','CADJPY','EURJPY']
def zser(close,W):
    r=np.log(close).diff(W); return r/r.rolling(1920,min_periods=1000).std().shift(1)
def run(P,X,LZ,FZ,lead,W,k,cond,H,stress):
    out=[]
    lz=LZ[(lead,W)]
    ev=lz[(lz.abs()>=k)]
    ev=ev[(ev.index.weekday<5)]
    for p in RISK6:
        df=X[p][0]; ts=df.index.values; busy=-1; fz=FZ[(p,W)]
        wk_gap=np.r_[True,np.diff(ts).astype('timedelta64[h]').astype(int)>24]; lastopen=np.maximum.accumulate(np.where(wk_gap,np.arange(len(ts)),0))
        for t,z in ev.items():
            te=t+pd.Timedelta(minutes=15)   # end of leader bar = follower entry bar open
            m=te.hour*60+te.minute
            if m<7*60+15 or m>19*60: continue
            i=np.searchsorted(ts,np.datetime64(te))
            if i>=len(ts) or ts[i]!=np.datetime64(te) or i<=busy: continue
            if (ts[i]-ts[lastopen[i]])<np.timedelta64(4,'h'): continue
            s=int(np.sign(z))
            if cond=='lag':
                f=fz.iloc[i-1] if i>0 else np.nan
                if not (np.isfinite(f) and s*f<0.5): continue
            nb=4*H; j=min(i+nb,len(ts)-1); cap=pd.Timestamp(te).normalize()+pd.Timedelta(hours=19,minutes=45)
            while j>i+1 and pd.Timestamp(ts[j])>cap: j-=1
            if j<=i or (ts[j]-ts[i])>np.timedelta64(nb*15+60,'m'): continue
            tr=trade(P,p,i,s,j,stress)
            if tr: out.append(tr); busy=j
    return pd.DataFrame(out).sort_values('entry').reset_index(drop=True) if out else pd.DataFrame(columns=['entry','G','R'])
def stats(v,b,s,rng):
    Db=b[b.entry<'2021-01-01']; Vb=b[(b.entry>='2021-01-01')&(b.entry<'2025-01-01')]; Vs=s[(s.entry>='2021-01-01')&(s.entry<'2025-01-01')]
    if len(Vb)<20 or len(Db)<20: return dict(v=v,Dn=len(Db),Vn=len(Vb))
    G=Vb.G.values; cost=(Vb.G-Vb.R).values; act=Vb.R.sum()
    fl=np.array([((np.where(rng.random(len(G))<0.5,1,-1)*G)-cost).sum() for _ in range(1000)])
    yrs=Vb.groupby(Vb.entry.dt.year).R.sum(); cum=(Vb.R*37.5).cumsum()
    r=dict(v=v,Dn=len(Db),DmeanR=round(Db.R.mean(),4),DgrossR=round(Db.G.mean(),4),Dt=round(mct(Db),2),Vn=len(Vb),VmeanR=round(Vb.R.mean(),4),VgrossR=round(Vb.G.mean(),4),
           Vt=round(mct(Vb),2),VsmeanR=round(Vs.R.mean(),4),twin_p=float((fl>=act).mean()),Vyears_pos=int((yrs>0).sum()),tpy=round(len(Vb)/4,1),
           net37=round(float(Vb.R.sum()*37.5),1),maxDD37=round(float((cum.cummax()-cum).max()),1),PF=round(float(Vb.R[Vb.R>0].sum()/max(1e-9,-Vb.R[Vb.R<0].sum())),3))
    r['p_raw']=0.5*math.erfc(r['Vt']/math.sqrt(2)); return r
if __name__=='__main__':
    need=set(RISK6)|{'USDJPY','AUDUSD','NZDUSD','USDCAD','USDCHF'}; X={}; P={}
    for p in need: X[p]=prep(p); P[p]=X[p][:3]
    c10.N={}
    LZ={}
    for L in ('US500','DE40'):
        df,_=load(L); df=df[df.index>='2017-11-01']
        for W in (1,4): LZ[(L,W)]=zser(df.close,W).dropna()
    FZ={(p,W):pd.Series(zser(X[p][0].close,W).values,index=X[p][0].index) for p in RISK6 for W in (1,4)}
    rng=np.random.default_rng(20261212); rows=[]; os.makedirs(f'{B}/results/c11',exist_ok=True)
    for lead in ('US500','DE40'):
        for W in (1,4):
            for k in (2,3):
                for cond in ('all','lag'):
                    for H in (1,4):
                        b=run(P,X,LZ,FZ,lead,W,k,cond,H,False); s=run(P,X,LZ,FZ,lead,W,k,cond,H,True); v=f'{lead}_W{W}_k{k}_{cond}_H{H}'
                        b.to_csv(f'{B}/results/c11/C11_ledger_{v}.csv',index=False); rows.append(stats(v,b,s,rng)); print(rows[-1],flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1); ps=R.p_raw.values; order=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(order): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=3; R['G4']=R.DmeanR>0
    R.to_csv(f'{B}/results/C11_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','DgrossR','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','G1','G2','G3','G4']].to_string())
