import numpy as np, pandas as pd, json, itertools
from multiprocessing import Pool
import search_b11 as S
from families import atr
from search_pooled import portfolio
CLS=S.CLS; ALL=[s for v in CLS.values() for s in v]
VS=pd.Timestamp('2022-01-01'); VE=pd.Timestamp('2025-01-01')
def load_all():
    G={}
    for s in ALL: d,pk=S.get(s); G[s]=(d,pk,atr(d))
    return G
def gen_sym(d):
    c=d.c; out=[]; r=lambda n: c.pct_change(n,fill_method=None)
    r20,r60,r250=r(20),r(60),r(250)
    for N,side,k,T in itertools.product((50,100,200),(1,-1),(3,5),(20,60,120)):
        hi=c.rolling(N).max().shift(1); lo=c.rolling(N).min().shift(1)
        agree=(np.sign(r20)==side)&(np.sign(r60)==side)&(np.sign(r250)==side)
        s=(((c>hi) if side>0 else (c<lo))&agree).astype(int)*side
        out.append(('X2',dict(N=N,side=side,k=k,T=T),s,k,T))
    sd=c.pct_change(fill_method=None).rolling(20).std()
    for N,z,side,k,T in itertools.product((120,250),(1.0,1.5),('long','short','both'),(3,5),(20,60)):
        tr=np.sign(r(N)); r5=r(5); pb=(r5*tr< -z*sd*np.sqrt(5))
        s=(tr*pb).fillna(0)
        if side=='long': s=s.clip(lower=0)
        if side=='short': s=s.clip(upper=0)
        out.append(('X3',dict(N=N,z=z,side=side,k=k,T=T),s,k,T))
    return out
def work(s):
    d,pk,A=G[s]; return s,{f+'|'+json.dumps(p,sort_keys=True):S.runsig(d,pk,A,sig,k,T) for f,p,sig,k,T in gen_sym(d)}
def summ(r,tt):
    for st,x in tt.items():
        tag='s' if st else 'b'; et=pd.to_datetime(x[:,0]) if len(x) else pd.DatetimeIndex([]); R=x[:,2] if len(x) else np.zeros(0)
        for p,m in (('D',et<VS),('V',(et>=VS)&(et<VE))):
            n,mu,t=S.stats(R[m]); r[f'{p}_{tag}_n']=n; r[f'{p}_{tag}_mR']=mu; r[f'{p}_{tag}_t']=t
            if p=='V' and not st and n: r['V_pos_years']=int((pd.Series(R[m]).groupby(et[m].year).sum()>0).sum())
def pool(per,mem,key):
    return {st:(lambda acc: np.array([[e,0,R] for e,_,R in acc]) if acc else np.zeros((0,3)))(portfolio({s:per[s][key][st] for s in mem if key in per[s]})) for st in (False,True)}
G=load_all()
if __name__=='__main__':
    with Pool(4) as p: per=dict(p.map(work,ALL))
    rows=[]
    for key in per[ALL[0]]:
        f,pp=key.split('|',1)
        for s in ALL:
            if s in CLS['CRYPTO4']: continue
            r=dict(sym=s,basket='single',fam=f,params=pp); summ(r,per[s][key]); rows.append(r)
        for cl,mem in list(CLS.items())+[('ALL44',ALL)]:
            r=dict(sym=cl,basket='pooled',fam=f,params=pp); summ(r,pool(per,mem,key)); rows.append(r)
    # X1 cross-asset ranking
    mondays=sorted(set().union(*[set(G[s][0].index[G[s][0].index.weekday==0]) for s in ALL]))
    sc={}
    for N in (60,120,250):
        tab={}
        for s in ALL:
            c=G[s][0].c; sd=c.pct_change(fill_method=None).rolling(20).std()
            tab[s]=(c.pct_change(N,fill_method=None)/(sd*np.sqrt(N))).reindex(mondays)
        sc[N]=pd.DataFrame(tab)
    for N,mode,T,k in itertools.product((60,120,250),('long','ls'),(20,60),(3,5)):
        S_=sc[N]; pick={}
        for dt,row in S_.iterrows():
            row=row.dropna()
            if len(row)<10: continue
            top=(row.sort_values(ascending=False) if mode=='long' else row.abs().sort_values(ascending=False)).index[:2]
            for s in top:
                sgn=1 if row[s]>0 else -1
                if mode=='long' and sgn<0: continue
                pick.setdefault(s,{})[dt]=sgn
        trs={}
        for s in ALL:
            d,pk,A=G[s]; sig=pd.Series(pick.get(s,{})).reindex(d.index).fillna(0)
            trs[s]=S.runsig(d,pk,A,sig,k,T)
        r=dict(sym='ALL44',basket='pooled',fam='X1',params=json.dumps(dict(N=N,mode=mode,T=T,k=k)))
        summ(r,{st:(lambda acc: np.array([[e,0,R] for e,_,R in acc]) if acc else np.zeros((0,3)))(portfolio({s:trs[s][st] for s in ALL})) for st in (False,True)})
        rows.append(r)
    L=pd.DataFrame(rows); L.to_csv('ledger_b12.csv',index=False); print(len(L))
    from scipy import stats as ss
    Dmin=np.where(L.basket=='pooled',100,60); d1=L[(L.D_b_n>=Dmin)&(L.D_b_mR>0)&(L.D_b_t>=2)].copy(); print('D-pass',len(d1))
    print(d1.groupby(['fam','basket']).size())
    d1['p']=1-ss.norm.cdf(d1.V_b_t.fillna(-9)); m=len(d1); d1=d1.sort_values('p'); d1['rank']=np.arange(1,m+1)
    kk=d1.loc[d1.p<=0.10*d1['rank']/m,'rank'].max() if m else 0; kk=0 if pd.isna(kk) else kk
    ok=d1[(d1['rank']<=kk)&(d1.V_b_mR>0)&(d1.V_s_mR>0)&(d1.V_b_n>=50)&(d1.V_pos_years>=2)]
    print('BH k',kk,'survivors',len(ok)); pd.set_option('display.width',250); pd.set_option('display.max_colwidth',80)
    print(d1.head(12)[['sym','basket','fam','params','D_b_n','D_b_mR','D_b_t','V_b_n','V_b_mR','V_b_t','V_s_mR','V_pos_years']].round(3).to_string())
    print(L[L.fam=='X1'][['params','D_b_n','D_b_mR','D_b_t','V_b_n','V_b_mR','V_b_t']].round(3).to_string())
    d1.to_csv('ledger_b12_stage1.csv',index=False); ok.to_csv('ledger_b12_survivors.csv',index=False)
