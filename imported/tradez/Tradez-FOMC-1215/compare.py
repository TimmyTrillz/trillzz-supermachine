import pandas as pd
def read(f):
 q=pd.read_csv('../Tradez-EuroOpen/'+f+'.csv',parse_dates=['date'])
 q=q[(q.entry<60000)&(q.exit<60000)&(q.gap<=120000)&(q.later==0)].copy()
 q['delta']=.5*(q.B+q.A-q.ask-q.bid)
 return q.set_index('date')
q=read('marks')
x=q.pivot(columns='src',values='delta')
x['alt']=read('clockmarks').delta
def dst(d,z):return bool(d.tz_localize(z).dst())
x['group']=['summer' if dst(d,'Europe/London') else 'march' if dst(d,'America/New_York') else 'winter' for d in x.index]
x.to_csv('aligned.csv')
for k,g in x.dropna().groupby(['group',x.dropna().index.year]):
 print(k,len(g),g.MQ.corr(g.HD),g.MQ.corr(g.alt))
for k,g in x.dropna().groupby('group'):print(k,len(g),g.MQ.corr(g.HD),g.MQ.corr(g.alt))
