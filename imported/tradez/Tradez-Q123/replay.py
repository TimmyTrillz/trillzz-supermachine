import pandas as pd,numpy as np
from pathlib import Path
out=Path(__file__).parent
v=pd.read_csv(out/'VIX.csv',parse_dates=['DATE'],index_col='DATE').CLOSE.sort_index()
r=(v/v.rolling(20).median()).shift()
ledger=[]; audit=[]; sources=[]
import zipfile,hashlib
for m in [1,2,3]:
 data=[]
 for s in ['nsxusd','spxusd','xauusd']:
    path=out/f'{s}-2023{m:02}.zip'
    with zipfile.ZipFile(path) as z:
        with z.open(next(k for k in z.namelist() if k.endswith('.csv'))) as f:
            df=pd.read_csv(f,header=None,usecols=[0,1,2],names=['time','bid','ask'])
    h=df.time.str.slice(9).astype('int64').to_numpy()
    t=pd.Timestamp(2023,m,1).value//1000000+(df.time.str.slice(6,8).astype('int64').to_numpy()-1)*86400000+(h//10000000)*3600000+(h//100000%100)*60000+h%100000
    b,a=df.bid.to_numpy(),df.ask.to_numpy()
    assert np.all(np.diff(t)>=0) and np.all((a>=b)&(b>0)&np.isfinite(a+b))
    data.append((t,b,a))
    print(s,m,len(t),pd.Timestamp(t[0],unit='ms'),pd.Timestamp(t[-1],unit='ms'),flush=True)
    sources.append([s,m,hashlib.sha256(path.read_bytes()).hexdigest(),len(t)])
    del df
 for d in r.index[(r.index.year==2023)&(r.index.month==m)]:
    h=10
    start=d.value//1000000+h*3600000
    marks=start+np.array([0,119,120,300])*60000
    paths=[];legs=[]; valid=True
    for s,(t,b,a) in enumerate(data):
        ii=np.searchsorted(t,marks)
        delay=np.where(ii<len(t),t[ii.clip(max=len(t)-1)]-marks,99999999)
        i,j,k,l=ii
        gap=np.diff(t[k:l+1]).max(initial=0)
        audit.append([d,s,*delay,gap])
        if max(delay[:3])>=60000:
            valid=False;continue
        paths.append((t[k:l+1],b[k:l+1],a[k:l+1]))
        legs.append(((a[j]+b[j])/(a[i]+b[i])-1,b[k],a[k],b[min(l,len(t)-1)],a[min(l,len(t)-1)],b[k:l+1].min(),a[k:l+1].max(),delay[3]<60000 and gap<=120000))
    if not valid:continue
    n,p,x=[z[0] for z in legs]
    mom=np.sign(n) if n*p>0 and abs(n)>.002 and r[d]<1.1 else 0
    fade=-np.sign(n-p) if abs(n-p)>.002 else 0
    gold=np.sign(x) if abs(x)>.003 and x*p<0 else 0
    risk=1 if r[d]<1 and p<-.002 and n<0 else 0
    for rule,w in dict(convergence=[fade,-fade,0],gold_divergence=[0,0,gold],dip=[0,risk,0],pair_gold=[fade,-fade,gold],all_three=[fade,risk-fade,gold]).items():
        if not any(w):continue
        for stress in [1,2]:
            events=[];net=worst=0; ok=True
            for idx,(side,z,u,slip) in enumerate(zip(w,legs,[.2,.4,1],[.5,.15,.1])):
                if not side:continue
                _,b,a,B,A,lo,hi,clean=z
                ok &= clean
                fee=stress*2*slip+(a*.000016 if idx==2 else 0)+(stress-1)*(a-b+A-B)/2
                net+=abs(side)*u*((B-a if side>0 else b-A)-fee)
                worst+=abs(side)*u*((lo-a if side>0 else b-hi)-fee)
                if clean:
                    tt,bb,aa=paths[idx]
                    pnl=abs(side)*u*((bb-a if side>0 else b-aa)-fee)
                    events.append((tt,np.diff(pnl,prepend=0)))
            if ok:
                times,changes=map(np.concatenate,zip(*events))
                curve=changes[np.argsort(times,kind='stable')].cumsum()
                assert abs(curve[-1]-net)<.00001
                worst=curve.min()
            ledger.append([d,rule,stress,*w,net if ok else np.nan,worst if ok else np.nan,1,r[d]])
pd.DataFrame(sources,columns=['symbol','month','sha256','ticks_saved']).to_csv(out/'hist_sources.csv',index=False)
q=pd.DataFrame(audit,columns=['date','leg','first','signal','entry','exit','max_gap_ms'])
q.to_csv(out/'hist_audit.csv',index=False)
print(len(q)//3,(q.groupby('date')[['first','signal','entry']].max().max(axis=1)<60000).sum())
b=pd.DataFrame(ledger,columns=['date','rule','cost','n','s','x','net','worst','window','vixratio'])
b.to_csv(out/'hist_ledger.csv',index=False)
results=[]
for key,g in b.groupby(['rule','cost','window']):
 for phase,target in [(1,400),(2,200)]:
    cash=days=0;status='unfinished';last=None
    for row in g.itertuples():
        if last and (row.date-last).days>30:status='gap';break
        if pd.isna(row.net):status='unresolved';break
        if row.worst<=-200 or cash+row.worst<=-400:status='risk';break
        cash+=row.net;days+=1;last=row.date
        if days>=2 and cash>=target:status='target';break
    results.append([*key,phase,len(g),g.net.isna().sum(),g.net.sum(),g.worst.min(),(g.net.cumsum().shift(fill_value=0).cummax()-g.net.cumsum()).max(),status])
a=pd.DataFrame(results,columns=['rule','cost','window','phase','signals','unknown','resolved_net','worst','close_dd','status'])
a.to_csv(out/'hist_results.csv',index=False)
print(a[a.phase==1].round(2).to_string(index=False));print(a.groupby(['phase','status']).size())
print(b[b.net.isna()].drop_duplicates(['date','rule']).to_string(index=False))
daily=b[b.cost==2].pivot(index='date',columns='rule',values='net').reindex(q.date.unique())
for rule in daily:
    daily.loc[~daily.index.isin(b[b.rule==rule].date),rule]=0
daily.corr().to_csv(out/'corr.csv')
print(daily.corr().round(2))
print(b[b.cost==2].groupby(['rule',b.vixratio>=1.1]).net.agg(['count','sum']).round(2))

