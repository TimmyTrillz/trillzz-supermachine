"""Small in-sample grid (2015-2021). Funded mode, guards relaxed, so PF reflects the raw edge after costs."""
import itertools, json, sys
from multiprocessing import Pool
from pfc_backtest import *
SYMS = ['EURUSD','GBPUSD','USDJPY','XAUUSD']
A, B = sys.argv[1], sys.argv[2]          # e.g. 2015-01-01 2022-01-01
GRID = dict(rr=[1.5,2.0,3.0], tf=[(15,60),(30,60),(60,240)], trail=[0.0,1.5,2.5], sess=[(8,19),(10,18)])
def job(args):
    s, rr, tf, tr, se = args
    inp = Inputs(phase=2, max_stop_pct=100, daily_stop_pct=100, dd_risk_mult=1.0, risk_pct=0.5,
                 rr=rr, entry_tf_min=tf[0], trend_tf_min=tf[1], trail_atr=tr, start_hour=se[0], end_hour=se[1])
    y0 = int(A[:4]) - 1; y1 = int(B[:4]) - 1 if B.endswith('01-01') else int(B[:4])
    acc, _ = run([s], inp, A, B, y0, y1)
    m = metrics(acc, A, B)
    return dict(sym=s, rr=rr, entry_tf=tf[0], trend_tf=tf[1], trail=tr, start=se[0], end=se[1], **{k: (float(v) if hasattr(v,'item') else v) for k,v in m.items()})
if __name__ == '__main__':
    jobs = [(s,rr,tf,tr,se) for s in SYMS for rr in GRID['rr'] for tf in GRID['tf'] for tr in GRID['trail'] for se in GRID['sess']]
    with Pool(8) as p:
        res = p.map(job, jobs, chunksize=2)
    json.dump(res, open(sys.argv[3], 'w'), indent=0)
    print('done', len(res))
