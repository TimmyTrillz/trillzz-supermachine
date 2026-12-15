import pandas as pd,numpy as np
q=pd.read_csv('marks.csv',parse_dates=['date'])
b=pd.read_csv('ledger.csv',parse_dates=['date']).merge(q,on=['date','symbol'],validate='many_to_one')
summ=pd.read_csv('results.csv').set_index(['rule','cost'])
v=[]
for (rule,c),g in b.groupby(['rule','cost']):
 flow=0
 for s,h in g.groupby('symbol'):
    h=h.sort_values('date')
    u=h.units.diff().fillna(0)
    assert np.allclose(u,h.change) and h.units.iloc[-1]==0
    px=(h.ask+h.bid)/2
    fill=px+np.sign(u)*c*((h.ask-h.bid)/2+dict(US500=.15,XAUUSD=.10,EURUSD=.00002)[s])
    fee={'US500':0,'EURUSD':.00003,'XAUUSD':px*.000016}[s]
    idx=pd.date_range(h.date.min(),h.date.max(),inclusive='left')
    n=pd.Series((h.units*px).abs().values,index=h.date).reindex(idx,method='ffill')
    swap=(n*(idx.weekday<5)*(1+2*(idx.weekday==(4 if s=='US500' else 2)))).sum()*.04*c/365
    flow+=(-u*fill-u.abs()*fee).sum()-swap
 assert abs(flow-summ.loc[(rule,c),'total'])<.00001
 x=g.groupby('date').net.sum().cumsum()
 v.append([rule,c,flow,x.min(),x.max(),str(x[x>=400].index.min())])
r=pd.DataFrame(v,columns='rule cost cash min max first400'.split())
print(r.round(2));r.to_csv('reconciliation.csv',index=False)
