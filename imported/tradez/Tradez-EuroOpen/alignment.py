import pandas as pd
q=pd.read_csv('ledger.csv',parse_dates=['date']).query('ok and later==0')
x=q.pivot(index='date',columns='src',values='gross').dropna()
x['summer']=[bool(d.tz_localize('America/New_York').dst()) for d in x.index]
for k,g in x.groupby([x.index.year,'summer']):print(k,len(g),g.HD.corr(g.MQ))
print(q.groupby('src')[['gross','spread','1','2']].sum())
