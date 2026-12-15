"""C27 (PREREG 365af8cc) Fed vs ECB weekly balance-sheet growth -> EURUSD. Usage: python c27.py <fed_csv> <ecb_csv>"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, B, stats
from c18 import leg
def load_fed(f):
    d=pd.read_csv(f); d.columns=['date','v']; d['date']=pd.to_datetime(d.date); d=d[pd.to_numeric(d.v,errors='coerce').notna()]
    s=d.set_index('date').v.astype(float); s=s[s.index<='2024-12-31']
    rel=s.index+pd.Timedelta(days=1)   # Wednesday level, released Thursday
    return pd.Series(s.values,index=rel)
def load_ecb(f):
    d=pd.read_csv(f); tc=[c for c in d.columns if c.upper() in ('TIME_PERIOD','DATE')][0]; vc=[c for c in d.columns if c.upper() in ('OBS_VALUE','VALUE')][0]
    t=d[tc].astype(str)
    if t.str.contains('-W').any():   # ISO week like 2010-W01 -> Friday of that week (statement date)
        dt=pd.to_datetime(t.str.replace('-W','-')+'-5',format='%G-%V-%u',errors='coerce')
    else: dt=pd.to_datetime(t,errors='coerce')
    s=pd.Series(d[vc].astype(float).values,index=dt).dropna().sort_index(); s=s[s.index<='2024-12-31']
    # observation weekday check: expect Friday; release = following Tuesday
    wd=s.index.weekday.value_counts(); print('ECB obs weekdays',dict(wd))
    rel=s.index+pd.to_timedelta((1-s.index.weekday)%7,unit='D'); rel=rel.where(rel>s.index,rel+pd.Timedelta(days=7))
    return pd.Series(s.values,index=rel)
def signal(F,E,N):
    mons=pd.date_range('2009-01-05','2024-12-30',freq='W-MON'); rows=[]
    for m in mons:
        f=F[F.index<=m-pd.Timedelta(days=4)]; e=E[E.index<=m-pd.Timedelta(days=6)]
        if len(f)<=N or len(e)<=N: rows.append(np.nan); continue
        rows.append(np.log(e.iloc[-1]/e.iloc[-1-N])-np.log(f.iloc[-1]/f.iloc[-1-N]))
    D=pd.Series(rows,index=mons); z=(D-D.rolling(104,min_periods=52).mean().shift(1))/D.rolling(104,min_periods=52).std().shift(1)
    return pd.Series(z.values,index=mons+pd.Timedelta(hours=7))
if __name__=='__main__':
    F=load_fed(sys.argv[1]); E=load_ecb(sys.argv[2]); print('Fed',F.index.min(),F.index.max(),len(F),'ECB',E.index.min(),E.index.max(),len(E))
    p='EURUSD'; X={p:prep(p)}; P={p:X[p][:3]}; I=pd.Series(np.arange(len(X[p][0])),index=X[p][0].index)
    rng=np.random.default_rng(20261215); rows=[]; od=f'{B}/results/c27'; os.makedirs(od,exist_ok=True)
    for N in (4,13):
        z=signal(F,E,N); print('N',N,'valid z',z.notna().sum(),'first',z.dropna().index[0])
        for k in (0,1):
            for H in (1,2):
                for dirn in ('pb','rev'):
                    res={}
                    for st in (False,True):
                        out=[]; busy=pd.Timestamp('1900')
                        for t0,zz in z.items():
                            if not np.isfinite(zz) or zz==0 or (k==1 and abs(zz)<1) or t0<=busy: continue
                            side=-int(np.sign(zz))*(1 if dirn=='pb' else -1)
                            fri=t0.normalize()+pd.Timedelta(days=4+7*(H-1),hours=19,minutes=45)
                            if t0 not in I.index or fri not in I.index: continue
                            tr=leg(P,X,p,int(I[t0]),int(I[fri]),side,st)
                            if tr: tr['z']=zz; out.append(tr); busy=fri
                        res[st]=pd.DataFrame(out).sort_values('entry').reset_index(drop=True) if out else pd.DataFrame(columns=['entry','G','R'])
                    v=f'N{N}_k{k}_H{H}_{dirn}'; res[False].to_csv(f'{od}/C27_ledger_{v}.csv',index=False)
                    r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
    R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1.0); ps=R.p_raw.values; o=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
    for rank,i in enumerate(o): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
    R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
    R['PASS']=R.G1&R.G2&R.G3&R.G4; R.to_csv(f'{B}/results/C27_results.csv',index=False); pd.set_option('display.width',250)
    print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','PF','p_holm','PASS']].to_string())
