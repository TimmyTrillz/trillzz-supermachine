import pandas as pd,numpy as np
q=pd.read_csv('events.csv')
assert np.allclose(q.score,q.amplitude*np.sqrt(q.post),equal_nan=True)
for s,g in q.groupby('src'):
 t=g.pivot(index='date',columns='offset',values='score')
 print(t.round(1))
 print(t.dropna().idxmax(axis=1).value_counts())
