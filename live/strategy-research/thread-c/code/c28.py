"""C28 (PREREG 2439f6c4) USD funding stress (DCPF3M - DTB3) -> USD. Usage: python c28.py <data_dir>"""
import sys, os, numpy as np, pandas as pd
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from c10 import prep, B, stats
from c18 import leg
def fred(f):
    d=pd.read_csv(f); d.columns=['date','v']; d['date']=pd.to_datetime(d.date)
    return d.set_index('date').v.pipe(pd.to_numeric,errors='coerce')
D=sys.argv[1]; cp=fred(f'{D}/fred_DCPF3M.csv'); tb=fred(f'{D}/fred_DTB3.csv')
S=(cp-tb).dropna(); S=S[S.index<='2024-12-31']
dS=S-S.shift(5); z=dS/dS.rolling(250,min_periods=120).std().shift(1)
bd=pd.offsets.BDay(2); entry=pd.DatetimeIndex([t+bd for t in z.index])+pd.Timedelta(hours=7)
Z=pd.Series(z.values,index=entry).dropna(); Z=Z[Z.index>='2010-01-01']
print('S obs',len(S),S.index.min(),S.index.max(),'z valid',len(Z),'|z|>=1.5',(Z.abs()>=1.5).sum(),'>=2.5',(Z.abs()>=2.5).sum())
UN={'EURUSD':['EURUSD'],'USD6':['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDCAD','USDCHF']}
pairs=UN['USD6']; X={p:prep(p) for p in pairs}; P={p:X[p][:3] for p in pairs}; I={p:pd.Series(np.arange(len(X[p][0])),index=X[p][0].index) for p in pairs}
rng=np.random.default_rng(20261215); rows=[]; od=f'{B}/results/c28'; os.makedirs(od,exist_ok=True)
for un,pl in UN.items():
    for k in (1.5,2.5):
        for H in (1,3):
            for dirn in ('follow','fade'):
                res={}
                for st in (False,True):
                    out=[]; busy={p:pd.Timestamp('1900') for p in pl}
                    for t0,zz in Z.items():
                        if abs(zz)<k or t0.weekday()>=5: continue
                        usd=int(np.sign(zz))*(1 if dirn=='follow' else -1)   # +1 = long USD
                        tx=(t0.normalize()+pd.offsets.BDay(H-1))+pd.Timedelta(hours=19,minutes=45)
                        for p in pl:
                            if t0<=busy[p]: continue
                            if t0 not in I[p].index or tx not in I[p].index: continue
                            side=usd if p.startswith('USD') else -usd
                            tr=leg(P,X,p,int(I[p][t0]),int(I[p][tx]),side,st)
                            if tr: tr['z']=zz; out.append(tr); busy[p]=tx
                    res[st]=pd.DataFrame(out).sort_values('entry').reset_index(drop=True) if out else pd.DataFrame(columns=['entry','G','R'])
                v=f'{un}_k{k}_H{H}_{dirn}'; res[False].to_csv(f'{od}/C28_ledger_{v}.csv',index=False)
                r=stats(v,res[False],res[True],rng); rows.append(r); print(r,flush=True)
R=pd.DataFrame(rows); R['p_raw']=R.p_raw.fillna(1.0); ps=R.p_raw.values; o=np.argsort(ps); m=len(ps); adj=np.ones(m); run_=0
for rank,i in enumerate(o): run_=max(run_,min(1,(m-rank)*ps[i])); adj[i]=run_
R['p_holm']=adj; R['G1']=(R.VmeanR>0)&(R.VsmeanR>0)&(R.p_holm<=0.05); R['G2']=R.twin_p<=0.05; R['G3']=R.Vyears_pos>=5; R['G4']=R.DmeanR>0
R['PASS']=R.G1&R.G2&R.G3&R.G4; R.to_csv(f'{B}/results/C28_results.csv',index=False); pd.set_option('display.width',250)
print(R[['v','Dn','DmeanR','Dt','Vn','VmeanR','VgrossR','Vt','VsmeanR','twin_p','Vyears_pos','tpy','PF','p_holm','PASS']].to_string())
