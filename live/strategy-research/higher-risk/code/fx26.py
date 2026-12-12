import itertools, pickle, sys, numpy as np, pandas as pd
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'
late = tag == 'late'
U = FX + XFX10
P = '/mnt/project-files/strategy-research/data/cb_rates_20261212/'
CUR = dict(ECB='EUR', BoE='GBP', BoJ='JPY', RBA='AUD', SNB='CHF')
md = pd.read_csv(P + 'cb_meeting_dates.csv'); md = md[md.type.isin(['scheduled_or_listed', 'quarterly_assessment'])]
md['d'] = pd.to_datetime(md.date)
rc = pd.read_csv(P + 'cb_rate_changes.csv'); rc['d'] = pd.to_datetime(rc.decision_date)
rc = rc[~((rc.bank == 'ECB') & (rc.instrument == 'main_refinancing_rate'))]; rc['chg'] = rc.new_rate - rc.old_rate
chg = []
for (b, d), g in rc.groupby(['bank', 'd']):
    c = g.chg.dropna().sum()
    if b == 'BoJ' and d == pd.Timestamp('2016-01-29'): c = -0.1
    if b == 'BoJ' and d == pd.Timestamp('2024-03-19'): c = 0.1
    if c: chg.append((b, d, int(np.sign(c))))
chg = pd.DataFrame(chg, columns=['bank', 'd', 's']).sort_values('d')
def cycle(b, t):
    g = chg[(chg.bank == b) & (chg.d < t)]
    return int(g.s.iloc[-1]) if len(g) else 0
ctxs = {}
for s in U:
    families.T0 = pd.Timestamp('2010-01-01' if s in FX else '2015-01-01'); ctxs[s] = Ctx(s, False)
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
rows = []; T = {}
for X, dr, pu in itertools.product((1, 2, 3, 5), ('L', 'S', 'Y'), ('U', 'A')):
    dfs = []
    for s, C in ctxs.items():
        if pu == 'U' and 'USD' not in s: continue
        d = C.d; lab = d.index; t0 = pd.Timestamp('2010-01-01' if s in FX else '2015-01-01'); rr = []; busy = -1
        for b, m in sorted(zip(md.bank, md.d), key=lambda z: z[1]):
            c = CUR[b]
            if c not in (s[:3], s[3:6]) or m not in lab: continue
            j = lab.get_loc(m)
            if j - X - 1 < 0 or lab[j - X] < t0: continue
            et = lab[j - X] + pd.Timedelta(hours=7 if late else 1); xt = m + pd.Timedelta(hours=1)
            sc = 1 if dr == 'L' else (-1 if dr == 'S' else cycle(b, lab[j - X]))
            if sc == 0: continue
            side = sc if s[:3] == c else -sc
            ei = int(C.t.searchsorted(et)); xi = int(C.t.searchsorted(xt))
            if ei <= busy or xi >= len(C.t) or xi <= ei or C.t[ei] - et > pd.Timedelta(hours=2): continue
            a = d.atr.iloc[j - X - 1]
            if not np.isfinite(a): continue
            rr.append((ei, side, 2.0 * a, 0.0, xi, np.nan)); busy = xi
        dfs.append(sim_rows(C, rr, eprice=True))
    vid = f'PC|X{X}|{dr}|{pu}'
    r, keep = evaluate('R', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='PC', sym='FX18' if pu == 'A' else 'USD7', p_X=X, p_dir=dr, p_pairs=pu, **r)); T[vid] = keep
pd.DataFrame(rows).to_csv(f'out/ledger_B26_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B26_{tag}.pkl', 'wb'))
pd.set_option('display.width', 250)
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV']].round(3).to_string())
