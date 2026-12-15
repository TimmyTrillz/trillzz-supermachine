import pandas as pd,numpy as np
b=pd.read_csv('ledger.csv')
q=pd.read_csv('quotes.csv')
g=b.query('cost==1').merge(q,on=['date','rule'],validate='one_to_one')
print(g[g.net.isna()][['date','rule','gap','delay']])
g=g.dropna()
g['mid']=.2*g.side*(g.B+g.A-g.bid-g.ask)
g['spread']=.2*(g.ask-g.bid+g.A-g.B)
assert np.allclose(g.mid-g.spread-.12,g.net)
print(g.groupby('rule')[['mid','spread','net']].sum())
r=pd.read_csv('results.csv')
for (y,c),a in r.groupby(['year','cost']):
 assert abs(a.net.sum()-2*a[a.rule=='joint'].net.iloc[0])<1e-6
print('reconciled')
