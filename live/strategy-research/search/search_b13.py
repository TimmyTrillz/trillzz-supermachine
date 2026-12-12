import numpy as np, pandas as pd, json, itertools, numba as nb
from multiprocessing import Pool
import search_b11 as S
from search_b12 import G, CLS, ALL, summ, VS, VE
from search_pooled import portfolio
@nb.njit(cache=True)
def simtrail(o,h,l,c,sig,stopd,trd,maxhold,cost,sx,swl,sws,nights,feas):
    n=len(o); out=np.zeros((n,4)); k=0; i=0
    while i<n-1:
        s=sig[i]
        if s==0 or not feas[i] or stopd[i]<=0 or o[i+1]!=o[i+1]:
            i+=1; continue
        e=o[i+1]; sd=stopd[i]; stop=e-s*sd; best=e; j=i+1; swp=0.0; last=min(i+maxhold,n-1)
        while True:
            if s>0:
                if o[j]<=stop and j>i+1: ex=o[j]-sx; break
                if l[j]<=stop: ex=stop-sx; break
            else:
                if o[j]>=stop and j>i+1: ex=o[j]+sx; break
                if h[j]>=stop: ex=stop+sx; break
            if j>=last: ex=c[j]; break
            swp+=nights[j]*(swl[j] if s>0 else sws[j])
            if s>0:
                if c[j]>best: best=c[j]
                ts=best-trd[i]
                if ts>stop: stop=ts
            else:
                if c[j]<best: best=c[j]
                ts=best+trd[i]
                if ts<stop: stop=ts
            j+=1
        out[k,0]=i+1; out[k,1]=j; out[k,2]=s; out[k,3]=(s*(ex-e)-cost[i]+swp)/sd; k+=1
        i=j
    return out[:k]
def runsig(d,pk,A,sig,k,m):
    o,h,l,c=[d[x].values.astype(float) for x in 'ohlc']; stopd=np.nan_to_num((k*A).values); trd=np.nan_to_num((m*A).values)
    sg=np.nan_to_num(np.asarray(sig,dtype=float)).astype(np.int64); di=d.index.values.astype('datetime64[ns]').astype('int64'); out={}
    for st in (False,True):
        cost,sx,swl,sws,nt,u,extra=pk[st]; feas=((stopd+cost+sx)*u<=S.BUD)&(stopd>0)
        if extra=='stk': feas&=(S.BUD/np.maximum(stopd,1e-9))*c<=2500
        elif isinstance(extra,float): feas&=c*0.01<=extra
        tr=simtrail(o,h,l,c,sg,stopd,trd,250,cost,sx,swl,sws,nt,feas)
        out[st]=np.column_stack([di[tr[:,0].astype(int)],di[tr[:,1].astype(int)],tr[:,3]]) if len(tr) else np.zeros((0,3))
    return out
def work(s):
    d,pk,A=G[s]; c=d.c; res={}
    for N,side,k,m in itertools.product((50,100,200),(1,-1),(3,5),(3,5,8)):
        hi=c.rolling(N).max().shift(1); lo=c.rolling(N).min().shift(1)
        sig=((c>hi).astype(int) if side>0 else -(c<lo).astype(int))
        res['E1|'+json.dumps(dict(N=N,side=side,k=k,m=m),sort_keys=True)]=runsig(d,pk,A,sig,k,m)
    return s,res
P=lambda per,mem,key:{st:(lambda acc: np.array([[e,0,R] for e,_,R in acc]) if acc else np.zeros((0,3)))(portfolio({s:per[s][key][st] for s in mem if key in per[s]})) for st in (False,True)}
if __name__=='__main__':
    with Pool(4) as p: per=dict(p.map(work,ALL))
    rows=[]
    for key in per[ALL[0]]:
        f,pp=key.split('|',1)
        for s in ALL:
            if s in CLS['CRYPTO4']: continue
            r=dict(sym=s,basket='single',fam=f,params=pp); summ(r,per[s][key]); rows.append(r)
        for cl,mem in list(CLS.items())+[('ALL44',ALL)]:
            r=dict(sym=cl,basket='pooled',fam=f,params=pp); summ(r,P(per,mem,key)); rows.append(r)
    mondays=sorted(set().union(*[set(G[s][0].index[G[s][0].index.weekday==0]) for s in ALL]))
    for N,mode,k,m in itertools.product((120,250),('long','ls'),(3,5),(3,5,8)):
        tab={}
        for s in ALL:
            c=G[s][0].c; sd=c.pct_change(fill_method=None).rolling(20).std(); tab[s]=(c.pct_change(N,fill_method=None)/(sd*np.sqrt(N))).reindex(mondays)
        Sc=pd.DataFrame(tab); pick={}
        for dt,row in Sc.iterrows():
            row=row.dropna()
            if len(row)<10: continue
            top=(row.sort_values(ascending=False) if mode=='long' else row.abs().sort_values(ascending=False)).index[:2]
            for s in top:
                sg=1 if row[s]>0 else -1
                if mode=='long' and sg<0: continue
                pick.setdefault(s,{})[dt]=sg
        trs={s:runsig(G[s][0],G[s][1],G[s][2],pd.Series(pick.get(s,{})).reindex(G[s][0].index).fillna(0),k,m) for s in ALL}
        r=dict(sym='ALL44',basket='pooled',fam='E2',params=json.dumps(dict(N=N,mode=mode,k=k,m=m)))
        summ(r,{st:(lambda acc: np.array([[e,0,R] for e,_,R in acc]) if acc else np.zeros((0,3)))(portfolio({s:trs[s][st] for s in ALL})) for st in (False,True)}); rows.append(r)
    L=pd.DataFrame(rows); L.to_csv('ledger_b13.csv',index=False); print(len(L))
    from scipy import stats as ss
    Dmin=np.where(L.basket=='pooled',100,60); d1=L[(L.D_b_n>=Dmin)&(L.D_b_mR>0)&(L.D_b_t>=2)].copy(); print('D-pass',len(d1)); print(d1.groupby(['fam','sym']).size())
    d1['p']=1-ss.norm.cdf(d1.V_b_t.fillna(-9)); mm=len(d1); d1=d1.sort_values('p'); d1['rank']=np.arange(1,mm+1)
    kk=d1.loc[d1.p<=0.10*d1['rank']/mm,'rank'].max() if mm else 0; kk=0 if pd.isna(kk) else kk
    ok=d1[(d1['rank']<=kk)&(d1.V_b_mR>0)&(d1.V_s_mR>0)&(d1.V_b_n>=50)&(d1.V_pos_years>=2)]
    print('BH k',kk,'survivors',len(ok)); pd.set_option('display.width',250); pd.set_option('display.max_colwidth',80)
    print(d1.head(12)[['sym','basket','fam','params','D_b_n','D_b_mR','D_b_t','V_b_n','V_b_mR','V_b_t','V_s_mR','V_pos_years']].round(3).to_string())
    print(L[L.basket=='pooled'].groupby(['fam','sym'])[['D_b_n','D_b_mR','V_b_n','V_b_mR']].median().round(3))
    d1.to_csv('ledger_b13_stage1.csv',index=False); ok.to_csv('ledger_b13_survivors.csv',index=False)
