"""Challenge simulations: Phase 1 with the EA's default inputs, fresh $10k at each monthly start."""
import json, sys
from multiprocessing import Pool
import pandas as pd
from pfc_backtest import *
SETS = {
  'default': {},
  'best_is_xau_h1': dict(rr=3.0, entry_tf_min=60, trend_tf_min=240, start_hour=10, end_hour=18),
}
def job(a):
    setname, syms, start, days = a
    inp = Inputs(phase=0, **SETS[setname])
    end = (pd.Timestamp(start) + pd.Timedelta(days=days))
    acc, _ = run(list(syms), inp, start, end, pd.Timestamp(start).year - 1, end.year)
    m = metrics(acc, start, end)
    out = 'PASS' if m['target_hit'] else ('FAIL_LOCK' if m['acc_locked'] else 'OPEN')
    return dict(set=setname, syms='+'.join(syms), start=start, days=days, outcome=out,
                **{k: (float(v) if hasattr(v, 'item') else v) for k, v in m.items()})
if __name__ == '__main__':
    starts = [str(d.date()) for d in pd.date_range('2015-01-01', '2024-07-01', freq='MS')]
    jobs = []
    for syms in [('EURUSD',), ('GBPUSD',), ('USDJPY',), ('XAUUSD',), ('EURUSD','GBPUSD','USDJPY','XAUUSD')]:
        for st in starts:
            jobs.append(('default', syms, st, 180))
    for st in starts:
        jobs.append(('best_is_xau_h1', ('XAUUSD',), st, 180))
    with Pool(8) as p:
        res = p.map(job, jobs, chunksize=4)
    json.dump(res, open(sys.argv[1], 'w'), indent=0)
    print('done', len(res))
