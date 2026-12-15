import pandas as pd,numpy as np
q=pd.read_csv('marks.csv',parse_dates=['date'])
assert len(pd.read_csv('sources.csv'))==36
q['year']=q.date.dt.year
q['ok']=(q.entry<60000)&(q.exit<60000)&(q.gap<=120000)
a=q.groupby(['src','year','later']).ok.agg(['size','sum','mean'])
a.to_csv('audit.csv');print(a)
q['gross']=.2*(q.B+q.A-q.ask-q.bid)
q['spread']=.2*(q.A-q.B+q.ask-q.bid)
for c in [1,2]:
 q[str(c)]=(q.gross-c*(q.spread+.12)).where(q.ok)
 assert np.allclose(q.loc[q.ok,str(c)],.4*(q.B-q.ask-.3*c)[q.ok]-(c-1)*q.spread[q.ok])
q.to_csv('ledger.csv',index=False)
res=[]
for (s,y),g in q[q.ok].groupby(['src','year']):
 j=g.pivot(index='date',columns='later',values='2').dropna()
 r=g[g.later==0]
 if len(r)==0:continue
 res.append([s,y,len(r),r.gross.sum(),r['1'].sum(),r['2'].sum(),r['2'].sort_values().iloc[:-5].sum(),len(j),j[0].sum(),j[2].sum(),.4*(r.B.iloc[-1]-r.ask.iloc[0]-.3)])
z=pd.DataFrame(res,columns='src year n gross base stress ex5 paired paired_rule control passive_before_carry'.split())
z.to_csv('summary.csv',index=False);print(z.round(2).to_string(index=False))
for y,g in q[q.ok & (q.later==0)].groupby('year'):
 x=g.pivot(index='date',columns='src',values='gross').dropna()
 print(y,len(x),x.corr().iloc[0,1])

