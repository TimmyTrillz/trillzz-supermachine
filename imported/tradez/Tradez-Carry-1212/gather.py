from pathlib import Path
import sys,os,hashlib,numpy as np,pandas as pd
out=Path(__file__).parent
from tkc import tape
root=Path(os.environ['APPDATA'])/'MetaQuotes/Terminal/D0E8209F77C8CF37AD8BF550E51FF075/bases/MetaQuotes-Demo/ticks'


v=pd.read_csv('../Tradez-Audit-1226/VIX.csv',parse_dates=['DATE'])
rows=[];sources=[]
for m in pd.period_range('2019-01','2020-12',freq='M'):
 days=v.DATE[v.DATE.dt.to_period('M')==m]
 for s in ['US500','XAUUSD','EURUSD']:
    p=root/s/(m.strftime('%Y%m')+'.tkc')
    data,meta=tape(p,s,{d:(d.value//1000000+18*3600000,d.value//1000000+18*3600000+60000) for d in days},price_bounds=(.5,2) if s=='EURUSD' else (500,10000))
    sources.append(meta)
    for d,(t,b,a) in data.items():
        rows.append([d,s,b[0],a[0],t[0]%86400000-64800000])
 pd.DataFrame(sources).to_csv('sources.csv',index=False)
 pd.DataFrame(rows,columns='date symbol bid ask lag_ms'.split()).to_csv('marks.csv',index=False)
 print(m,len(rows),flush=True)
