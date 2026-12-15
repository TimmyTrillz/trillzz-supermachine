import pandas as pd,numpy as np,hashlib
from pathlib import Path
old=pd.read_csv('../Tradez-EuroOpen/sources.csv').set_index('1')['2']
for name,h in old.items():
 if name.endswith('.zip'):
    assert hashlib.sha256((Path.home()/'OneDrive/Documents/ChatGPT/bot/multiasset400/opening-range/histdata'/name).read_bytes()).hexdigest()==h
q=pd.read_csv('clockmarks.csv',parse_dates=['date'])
assert len(q)==760
o=pd.read_csv('../Tradez-EuroOpen/marks.csv',parse_dates=['date']).query('src=="HD"').reset_index(drop=True)
mask=~q.date.map(lambda d:bool(d.tz_localize('Europe/London').dst()))
pd.testing.assert_frame_equal(q[mask],o[mask])
x=pd.read_csv('../Tradez-EuroOpen/clockmarks.csv',parse_dates=['date'])
pd.testing.assert_frame_equal(q[(~mask)&(q.later==0)].reset_index(drop=True),x[x.date.isin(q[~mask].date)].reset_index(drop=True))
q['ok']=(q.entry<60000)&(q.exit<60000)&(q.gap<=120000)
q['gross']=(q.B+q.A-q.bid-q.ask)*.5
q['spread']=(q.ask-q.bid+q.A-q.B)*.5
for c in [1,2]:
 q[str(c)]=(.4*(q.gross-c*(q.spread+.3))).where(q.ok)
 assert np.allclose(q[str(c)].dropna(),(.4*(q.B-q.ask-.3*c-(c-1)*q.spread))[q.ok])
q.to_csv('corrected_ledger.csv',index=False)
for y,g in q.groupby(q.date.dt.year):
 x=g[g.ok&(g.later==0)]
 j=g.pivot(index='date',columns='later',values='2').dropna()
 print(y,len(x),x['1'].sum(),x['2'].sum(),len(j),j.sum().tolist(),x.spread.mean(),x.gross.mean())
x=q[q.ok&(q.later==0)]
print(len(x),x['1'].sum(),x['2'].sum(),x.spread.mean(),x.gross.mean(),x.spread.quantile(.95))
