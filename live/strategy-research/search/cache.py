import pandas as pd, pickle
from core import hourly, daily
SYMS=['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF','EURGBP','XAUUSD','XAGUSD','US500','US30','DE40']
H={};Dd={}
for s in SYMS:
    h=hourly(s)
    if s in ('US500','US30','DE40'): h=h[h.index>='2017-01-01']
    H[s]=h; Dd[s]=daily(h); print(s,len(h),len(Dd[s]),Dd[s].index[0].date(),Dd[s].index[-1].date())
pickle.dump((H,Dd),open('/home/claude/research/s2/bars.pkl','wb'))
