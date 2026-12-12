"""Export the exact V-window (2022-24) trade ledgers fed to the V4 rescore, with timed observations as JSON."""
import pickle, json, pandas as pd
cand=pickle.load(open('/tmp/nearmiss_cand_v4.pkl','rb')); rows=[]
for name,(t,vs) in cand.items():
    tt=t[(t.entry>=vs)&(t.entry<'2025-01-01')].copy()
    tt['obs']=[json.dumps([(str(a),round(float(b),4)) for a,b in o]) for o in tt.obs]; tt.insert(0,'cand',name); rows.append(tt)
pd.concat(rows).to_csv('/mnt/project-files/strategy-research/shared/NEARMISS_V4_TRADE_LEDGERS.csv.gz',index=False)
