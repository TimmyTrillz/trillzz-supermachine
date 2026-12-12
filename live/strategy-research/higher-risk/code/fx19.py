import itertools, pickle, sys, numpy as np, pandas as pd
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
stress = len(sys.argv) > 1 and sys.argv[1] == 'stress'; delay = len(sys.argv) > 1 and sys.argv[1] == 'delay'
days = pd.bdate_range('2010-01-01', '2024-12-31')
ctxs = {s: Ctx(s, stress) for s in FX}
run_search.DSTART['S'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
SP = {'S1': ((1, 7), (7, 11), (16, 0)), 'S2': ((7, 12), (12, 15), (19, 45))}
pre = {}
for s, C in ctxs.items():
    for fam, ((a, b), (c, d_), (xh, xm)) in SP.items():
        ia = C.at(days + pd.Timedelta(hours=a)); ib = C.at(days + pd.Timedelta(hours=b)); ic = C.at(days + pd.Timedelta(hours=d_))
        ix = C.at(days + pd.Timedelta(hours=xh, minutes=xm))
        pre[(s, fam)] = (ia, ib, ic, ix)
rows = []; T = {}
for fam, w, stp, ex in itertools.product(('S1', 'S2'), (0.25, 0.40, 1.0), ('max', 'atr'), ('time', '1.5R')):
    dfs = []
    for s, C in ctxs.items():
        ia, ib, ic, ix = pre[(s, fam)]; slip = C.cm.slip(False); rr = []
        for a, b, c, x in zip(ia, ib, ic, ix):
            if a < 0 or b <= a or c <= b or x <= c: continue
            if (C.t[b-1] - C.t[a]) > pd.Timedelta(hours=7): continue
            atr = C.atr[b]
            if not np.isfinite(atr) or not C.ok_week(np.array([b]))[0]: continue
            hi = C.h[a:b].max(); lo = C.l[a:b].min()
            if (hi - lo) > w*atr or hi <= lo: continue
            ju = np.nonzero(C.h[b:c] >= hi)[0]; jd = np.nonzero(C.l[b:c] <= lo)[0]
            u = ju[0] if len(ju) else 10**9; dn = jd[0] if len(jd) else 10**9
            if u == dn: continue
            side = 1 if u < dn else -1; j = b + min(u, dn)
            ep = (max(hi, C.o[j]) + C.sp[j]) if side > 0 else min(lo, C.o[j])
            e = ep + side*slip
            rng_stop = (e - lo) if side > 0 else (hi + C.sp[j] - e)
            sd = max(0.5*atr, rng_stop) if stp == 'max' else 0.5*atr
            if sd <= 0: continue
            if delay:
                if j + 1 >= x: continue
                rr.append((j + 1, side, sd, 1.5*sd if ex == '1.5R' else 0.0, x, np.nan))
            else:
                rr.append((j, side, sd, 1.5*sd if ex == '1.5R' else 0.0, x, ep))
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'{fam}|FX8|w{w}|{stp}|{ex}'
    r, keep = evaluate('S', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam=fam, sym='FX8', p_w=w, p_stop=stp, p_exit=ex, **r)); T[vid] = keep
tag = 'stress' if stress else ('delay' if delay else 'base')
pd.DataFrame(rows).to_csv(f'out/ledger_B19_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B19_{tag}.pkl', 'wb'))
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
