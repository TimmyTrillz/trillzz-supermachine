import pandas as pd,numpy as np
prev='../Tradez-Carry-1212/'
assert sorted(pd.read_csv(prev+'sources.csv').sha256)==sorted(pd.read_csv('sources.csv').sha256)
q=pd.read_csv('intraday.csv',parse_dates=['date'])
mid=((q.bid+q.ask)/2).groupby([q.date,q.symbol]).first().unstack().dropna()
b=pd.read_csv(prev+'ledger.csv',parse_dates=['date'])
m=pd.read_csv(prev+'marks.csv',parse_dates=['date'])
prices=((m.bid+m.ask)/2).groupby([m.date,m.symbol]).first().unstack().dropna()
out=[]
for (r,c),g in b.groupby(['rule','cost']):
 u=g.pivot(index='date',columns='symbol',values='units')
 eq=g.groupby('date').net.sum().cumsum()
 carry=g.groupby('date').swap.sum()
 cash=eq-(prices*u).sum(axis=1)
 ix=mid.index[mid.index>=prices.index[0]+pd.Timedelta(hours=18,minutes=1)]
 k=prices.index.searchsorted(ix-pd.Timedelta(hours=18,minutes=1),side='right')-1
 x=pd.Series(cash.values[k]+(mid.loc[ix].values*u.values[k]).sum(axis=1),index=ix)
 # previous carry booked at next 18:00 portfolio mark per original ledger
 assert np.allclose(cash+(prices*u).sum(axis=1),eq)
 out.append(pd.DataFrame(dict(rule=r,cost=c,equity=5000+x)))
 print(r,c,len(x),round(x.min(),2),round(x.max(),2),round((x.cummax()-x).max(),2))
pd.concat(out).to_csv('sampled_equity.csv')
l=pd.read_csv('proxy_ledger.csv',parse_dates=['date'])
g=l[~l.date.dt.year.isin([2006,2019,2020]) & (l.cost==2)]
print(g.groupby('rule')[['net','fees','carry']].sum().round(2))
