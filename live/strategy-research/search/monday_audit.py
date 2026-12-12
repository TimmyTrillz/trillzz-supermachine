import pandas as pd, numpy as np, search_b11 as S, search_b9 as B9, search_b8 as B
rows=[]
for s in ['EURUSD','USDJPY','GBPJPY','XAUUSD','US500','DE40','AUS200','AAPL','NVDA','KO']:
    try: d,_=S.get(s)
    except Exception as e: print(s,e); continue
    d=d[(d.index>='2018-01-01')&(d.index<'2025-01-01')]
    wd=d.index.weekday.value_counts().sort_index(); rows.append(dict(sym=s,**{['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][k]:int(v) for k,v in wd.items()}))
for s in ['AAPL','NVDA']:
    d=B9.load(s); d=d[(d.index>='2018-01-01')&(d.index<'2025-01-01')]
    wd=d.index.weekday.value_counts().sort_index(); rows.append(dict(sym=s+'(b9 loader)',**{['Mon','Tue','Wed','Thu','Fri','Sat','Sun'][k]:int(v) for k,v in wd.items()}))
T=pd.DataFrame(rows).fillna(0); print(T.to_string(index=False))
# trades by entry weekday in the near-miss candidate lists used for challenge scoring
import pickle
cand=pickle.load(open('/tmp/nearmiss_cand.pkl','rb'))
for k,(t,vs) in cand.items():
    print(k, t.entry.dt.weekday.value_counts().sort_index().to_dict())
