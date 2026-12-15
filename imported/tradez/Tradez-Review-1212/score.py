import pandas as pd,numpy as np
q=pd.read_csv('quotes.csv',parse_dates=['date'])
v=pd.read_csv('../Tradez-Audit-1226/VIX.csv',parse_dates=['DATE'])
assert len(pd.read_csv('source.csv'))==48 and not q.duplicated(['date','rule']).any()
a=q.groupby([q.date.dt.year,'rule']).agg(count=('date','size'),before=('before','median'),after=('after','median'))
a['coverage']=[row['count']/sum(v.DATE.dt.year==yr) for (yr,_),row in a.iterrows()]
print(a);a.to_csv('audit.csv')
assert (a.coverage>=.90).all() and (a.after>a.before).all()
rows=[]
for z in q.itertuples():
 if z.rule=='auction':
    if abs(z.move)<=.003:continue
    side=-np.sign(z.move)
 else:
    if abs(z.move)<=.005 or (z.date+pd.offsets.BDay(3)).month==z.date.month:continue
    side=np.sign(z.move)
 for c in [1,2]:
    fee=.30*c+(c-1)*(z.ask-z.bid+z.A-z.B)/2
    net=.4*((z.B-z.ask if side>0 else z.bid-z.A)-fee)
    low=.4*((z.low-z.ask if side>0 else z.bid-z.high)-fee)
    ok=z.gap<=120000 and z.delay<60000
    rows.append([z.date,z.rule,c,side,net if ok else np.nan,low if ok else np.nan])
b=pd.DataFrame(rows,columns='date rule cost side net low'.split())
assert (b.low.dropna()<=b.net.dropna()+1e-8).all()
b.to_csv('ledger.csv',index=False)
res=[]
for rule in ['auction','drift','joint']:
 for c in [1,2]:
    frame=b[(b.cost==c)&((rule=='joint')|(b.rule==rule))]
    for year,g in frame.groupby(frame.date.dt.year):
        balance=phase=days=0;last=None;status='unfinished'
        for date,u in g.groupby('date'):
            if last is not None and (date-last).days>30:status='gap';break
            daily=0
            for z in u.itertuples():
                if pd.isna(z.net):status='unknown';break
                if daily+z.low<=-200 or balance+daily+z.low<=-400:status='loss';break
                daily+=z.net
            if status!='unfinished':break
            days+=1;balance+=daily;last=date
            if days>=2 and balance>=[400,200][phase]:
                phase+=1;balance=days=0
                if phase==2:status='pass';break
        res.append([rule,c,year,len(g),g.net.isna().sum(),g.net.sum(min_count=1),g.net.sum()-g.net.max(),phase,status])
r=pd.DataFrame(res,columns='rule cost year trades unknown net exbest phase status'.split())
r.to_csv('results.csv',index=False)
print(r[r.cost==2].round(2).to_string(index=False))
print(r.groupby(['rule','cost']).net.sum().round(2))
