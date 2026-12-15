from pathlib import Path
import sys,os,hashlib,numpy as np,pandas as pd
out=Path(__file__).parent
from tkc import tape
root=Path(os.environ['APPDATA'])/'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks'

prev=out.parent/'Tradez-Audit-1226'
for z in pd.read_csv(prev/'manifest.csv').itertuples():
 assert hashlib.sha256(Path(z.Path).read_bytes()).hexdigest()==z.Hash.lower()
print('manifest ok',flush=True)
b=pd.read_csv(prev/'v2_ledger.csv').query('rule=="dip" and cost==2')
q=pd.read_csv(prev/'v2_corrected.csv').query('symbol=="US500"')
g=b.merge(q,on='date')
assert len(g)==40 and (g.net.isna()==((g.exit>=60000)|(g.gap>120000))).all()
assert np.allclose(g.net.dropna(),(.4*(g.B-g.ask-.6-(g.ask-g.bid+g.A-g.B)/2))[g.net.notna()])
print(g.net.sum(),g.net.std(),flush=True)
dates=pd.to_datetime(g[g.net.isna()].date)
source=pd.read_csv(prev/'sources.csv').query('symbol=="US500"').set_index('file')
rows=[]
for m in dates.dt.strftime('%Y%m').unique():
 p=root/'US500'/(m+'.tkc')
 data,meta=tape(p,'US500',{d:(d.value//1000000+21*3600000,d.value//1000000+86400000) for d in dates})
 assert meta['sha256']==source.loc[p.name,'sha256']
 for d,(t,b,a) in data.items():
    target=d.value//1000000+23*3600000
    rows.append([d,pd.Timestamp(t[-1],unit='ms'),b[-1],a[-1],sum((t>=target)&(t<target+60000)),sum(t>=target)])
pd.DataFrame(rows,columns='date last bid ask within_minute after'.split()).to_csv('fridays.csv',index=False)
print(rows)
