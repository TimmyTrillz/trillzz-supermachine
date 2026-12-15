import pandas as pd,numpy as np,json
p={}
for s in ['SPY','GLD','FXE']:
 j=json.load(open(s+'.json'))['chart']['result'][0]
 assert j['meta']['symbol']==s
 p[s]=pd.Series(j['indicators']['adjclose'][0]['adjclose'],index=pd.to_datetime(j['timestamp'],unit='s').normalize())
p=pd.DataFrame(p).dropna().loc['2006':'2024']
assert p.index.is_unique and p.index.is_monotonic_increasing and p.groupby(p.index.year).size().min()>=240 and (p>0).all().all()
p.to_csv('proxy.csv')
v=p.pct_change().rolling(20).std().shift()
m=p.pct_change(63).shift()
ranks=(m/v).rank(axis=1)
lead=(ranks==3).astype(float)-(ranks==1).astype(float)
q=(10/v).clip(upper=2000)/p.shift()
rules={'scaled':q,'trend':q*np.sign(m),'leaders':q*lead,'mix':q*(lead+np.sign(m))/2,'passive':(5000/3)/p.shift(),'cash':q*0}
out=[];legs=[]
for name,t in rules.items():
 t=t.loc[t.index.dayofweek==0].reindex(p.index).ffill().fillna(0)
 t.iloc[:64]=0
 t.iloc[-1]=0
 for c in [1,2]:
    prev=t.shift().fillna(0)
    change=t-prev
    carry=prev.abs()*p.shift().fillna(0)*p.index.to_series().diff().dt.days.fillna(0).to_numpy()[:,None]*.04*c/365
    fees=change.abs()*p*.0002*c
    net=p.diff().fillna(0)*prev-carry-fees
    eq=net.sum(axis=1).cumsum()
    assert np.allclose(eq,(-change*p-fees-carry).sum(axis=1).cumsum()+(t*p).sum(axis=1))
    for s in p:
        legs.append(pd.DataFrame(dict(rule=name,cost=c,symbol=s,units=t[s],net=net[s],carry=carry[s],fees=fees[s])))
    for y,g in net.groupby(net.index.year):
        x=g.sum(axis=1).cumsum()
        out.append([name,c,y,*g.sum(),x.iloc[-1],(x.cummax().clip(lower=0)-x).max(),p.SPY.pct_change().loc[g.index].add(1).prod()-1])
pd.concat(legs).to_csv('proxy_ledger.csv')
a=pd.DataFrame(out,columns='rule cost year SPY GLD FXE net dd market'.split())
a.to_csv('annual.csv',index=False)
a=a[~a.year.isin([2006,2019,2020])]
print(a.groupby(['rule','cost']).net.sum().round(2))
b=a[a.cost==2]
print(b.groupby('rule')[['SPY','GLD','FXE']].sum().round(2))
for k,g in dict(down=b[b.market<-.05],flat=b[b.market.abs()<=.05],inflation=b[b.year.isin([2021,2022])]).items():
 print(k,g.year.unique(),g.groupby('rule').net.sum().round(2).to_dict())
print(b.groupby('rule').dd.max().round(2))
