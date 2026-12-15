import pandas as pd,numpy as np
p=pd.read_csv('proxy.csv',index_col=0,parse_dates=[0])
l=pd.read_csv('proxy_ledger.csv',index_col=0,parse_dates=[0])
for (rule,c,s),g in l.groupby(['rule','cost','symbol']):
 u=g.units
 change=u.diff().fillna(0)
 fee=change.abs()*p[s]*.0002*c
 swap=(u.abs()*p[s]*p.index.to_series().diff().dt.days.shift(-1)*.04*c/365).sum()
 assert abs((-change*p[s]-fee).sum()-swap-g.net.sum())<.00001
print('36 component totals verified')
g=l[~l.index.year.isin([2006,2019,2020]) & (l.cost==2)]
print(g.groupby('rule')[['net','fees','carry']].sum().round(2))
