import itertools, pickle, sys, numpy as np, pandas as pd
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'
MAJ = ['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']
CC = ['EUR','GBP','AUD','NZD','JPY','CAD','CHF','USD']
PAIR = {'EUR':'EURUSD','GBP':'GBPUSD','AUD':'AUDUSD','NZD':'NZDUSD','JPY':'USDJPY','CAD':'USDCAD','CHF':'USDCHF'}
families.T0 = pd.Timestamp('2010-01-01'); ctxs = {s: Ctx(s, False) for s in MAJ}
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
r = pd.DataFrame({c: (np.log(ctxs[p].d.c).diff() * (1 if p.startswith(c) else -1)) for c, p in PAIR.items()}); r['USD'] = 0.0
r = r.dropna(); S = r[CC].sub(r[CC].mean(axis=1), axis=0)
Z = S / S.rolling(250).std().shift(1)
P = '/mnt/project-files/strategy-research/data/cb_rates_20261212/'
BK = dict(ECB='EUR', BoE='GBP', BoJ='JPY', RBA='AUD', BoC='CAD', SNB='CHF')
md = pd.read_csv(P + 'cb_meeting_dates.csv'); md = md[md.type != 'other_release']
rc = pd.read_csv(P + 'cb_rate_changes.csv')
cal = pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv')
CBD = set((BK[b], pd.Timestamp(d)) for b, d in zip(md.bank, md.date)) | set((BK[b], pd.Timestamp(d)) for b, d in zip(rc.bank, rc.decision_date))
CBD |= set(('USD', pd.Timestamp(d)) for d in cal[cal.event == 'FOMC'].date)
# point-in-time sibling and beta (window ends yesterday)
idx = S.index; sib = {}; beta = {}
for j in range(251, len(idx)):
    W = S.iloc[j - 250:j]; C = W.corr().values
    for a, c in enumerate(CC):
        cc = C[a].copy(); cc[a] = -9; b = int(np.argmax(cc)); sn = CC[b]
        sib[(idx[j], c)] = sn; beta[(idx[j], c)] = np.cov(W[sn], W[c])[0, 1] / W[c].var()
rows = []; T = {}
for ev, k, cond, H in itertools.product(('E1', 'E2'), (2.0, 3.0), ('all', 'lag'), (3, 10)):
    sig = {p: {} for p in MAJ}
    for t in idx[251:]:
        for c in CC:
            z = Z.at[t, c]
            if not np.isfinite(z) or abs(z) < k: continue
            if ev == 'E2' and (c, t) not in CBD: continue
            sn = sib[(t, c)]; bt = beta[(t, c)]
            if sn == 'USD': continue
            imp = bt * S.at[t, c]; ss = S.at[t, sn]
            if cond == 'lag' and not (np.sign(ss) != np.sign(imp) or abs(ss) < 0.5 * abs(imp)): continue
            p = PAIR[sn]; side = int(np.sign(imp)) * (1 if p.startswith(sn) else -1)
            sig[p][t] = side      # if two shocks hit the same sibling the same day, the last wins (rare)
    dfs = []
    for p, C in ctxs.items():
        d = C.d; lab = d.index; rr = []; busy = -1
        for t, side in sorted(sig[p].items()):
            if t not in lab: continue
            i = lab.get_loc(t)
            if i + 1 + H >= len(d) or side == 0: continue
            et = lab[i + 1] + pd.Timedelta(hours=1); xt = lab[i + 1 + H] + pd.Timedelta(hours=1)
            ei = int(C.t.searchsorted(et)); xi = int(C.t.searchsorted(xt))
            if ei <= busy or xi >= len(C.t) or xi <= ei or C.t[ei] - et > pd.Timedelta(hours=2): continue
            a = d.atr.iloc[i]
            if not np.isfinite(a): continue
            rr.append((ei, side, 2.0 * a, 0.0, xi, np.nan)); busy = xi
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'SB|{ev}|k{k}|{cond}|H{H}'
    res, keep = evaluate('R', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='SB', sym='USD7', p_ev=ev, p_k=k, p_cond=cond, p_H=H, **res)); T[vid] = keep
pd.DataFrame(rows).to_csv(f'out/ledger_B27_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B27_{tag}.pkl', 'wb'))
from collections import Counter
print('sibling map sample (2018-01-02):', {c: sib.get((pd.Timestamp('2018-01-02'), c)) for c in CC})
pd.set_option('display.width', 250)
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
