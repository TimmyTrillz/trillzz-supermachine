import itertools, pickle, sys, numpy as np, pandas as pd
from data import *
import run_search, families
from run_search import evaluate
from families2 import Ctx, concat
from families3 import sim_rows
tag = sys.argv[1] if len(sys.argv) > 1 else 'base'
stress = tag == 'stress'; delay = tag == 'delay'
U = FX + XFX10
P = '/mnt/project-files/strategy-research/data/cb_rates_20261212/'
CUR = dict(ECB='EUR', BoE='GBP', BoJ='JPY', RBA='AUD', BoC='CAD', SNB='CHF', RBNZ='NZD')
rc = pd.read_csv(P + 'cb_rate_changes.csv'); rc['d'] = pd.to_datetime(rc.decision_date)
rc = rc[~((rc.bank == 'ECB') & (rc.instrument == 'main_refinancing_rate'))]          # deposit rate = stance
rc['chg'] = rc.new_rate - rc.old_rate
dirs = {}
for (b, d), g in rc.groupby(['bank', 'd']):
    c = g.chg.dropna().sum()
    if b == 'BoJ' and d == pd.Timestamp('2016-01-29'): c = -0.1                     # negative rate introduced
    if b == 'BoJ' and d == pd.Timestamp('2024-03-19'): c = +0.1                     # exit from negative rate
    if c != 0 and np.isfinite(c): dirs[(b, d)] = int(np.sign(c))
md = pd.read_csv(P + 'cb_meeting_dates.csv'); md = md[md.type != 'other_release']; md['d'] = pd.to_datetime(md.date)
EVa = {}; EVb = {}
for (b, d), s in dirs.items(): EVa.setdefault(CUR[b], set()).add(d)
for b, d in zip(md.bank, md.d): EVb.setdefault(CUR[b], set()).add(d)
for (b, d), s in dirs.items():
    if b != 'BoC': EVb.setdefault(CUR[b], set()).add(d)                              # unscheduled changes; BoC has no list
print('set a events', {c: len(v) for c, v in EVa.items()}, 'set b', {c: len(v) for c, v in EVb.items()})
CDIR = {}
for (b, d), s in dirs.items(): CDIR[(CUR[b], d)] = s
ctxs = {}
for s in U:
    families.T0 = pd.Timestamp('2010-01-01' if s in FX else '2015-01-01'); ctxs[s] = Ctx(s, stress)
run_search.DSTART['R'] = '2010-01-01'; run_search.VS = pd.Timestamp('2018-01-01')
def trades(C, s, H, sst, sig):           # sig: dict daily-bar index -> side
    d = C.d; lab = d.index; rr = []
    for i, side in sig.items():
        if i + 1 + H >= len(d) or side == 0: continue
        et = lab[i + 1] + pd.Timedelta(hours=1) + (pd.Timedelta(days=1) if delay else pd.Timedelta(0))
        xt = lab[i + 1 + H] + pd.Timedelta(hours=1)
        ei = int(C.t.searchsorted(et)); xi = int(C.t.searchsorted(xt))
        if ei >= len(C.t) or xi >= len(C.t) or xi <= ei or C.t[ei] - et > pd.Timedelta(hours=2): continue
        a = d.atr.iloc[i]
        if not np.isfinite(a): continue
        rr.append((ei, side, sst * a, 0.0, xi, np.nan))
    return sim_rows(C, rr, eprice=True)
rows = []; T = {}
def run(vid, build, H, sst, **p):
    dfs = [trades(C, s, H, sst, build(C, s)) for s, C in ctxs.items()]
    r, keep = evaluate('R', concat(dfs), B=37.5)
    rows.append(dict(vid=vid, fam='CB', sym='FX18', p_H=H, p_s=sst, **p, **r)); T[vid] = keep
def t0(s): return pd.Timestamp('2010-01-01' if s in FX else '2015-01-01')
for k, H, sst, es in itertools.product((0.75, 1.5), (2, 5, 10), (1.5, 2.5), ('a', 'b')):
    EV = EVa if es == 'a' else EVb
    def build(C, s, k=k, EV=EV):
        d = C.d; lab = d.index; mv = d.c.diff().values; atr = d.atr.shift(1).values; sig = {}
        days = set().union(*[EV.get(c, set()) for c in (s[:3], s[3:6])])
        for i in np.nonzero(lab.isin(list(days)) & (lab >= t0(s)))[0]:
            if np.isfinite(atr[i]) and abs(mv[i]) >= k * atr[i]: sig[i] = int(np.sign(mv[i]))
        return sig
    run(f'CB|C1|k{k}|ev{es}|H{H}|s{sst}', build, H, sst, p_k=k, p_ev=es, p_mode='C1')
for H, sst in itertools.product((2, 5, 10), (1.5, 2.5)):
    def build(C, s):
        lab = C.d.index; sig = {}
        for i in np.nonzero(lab >= t0(s))[0]:
            v = CDIR.get((s[:3], lab[i]), 0) - CDIR.get((s[3:6], lab[i]), 0)
            if v: sig[i] = int(np.sign(v))
        return sig
    run(f'CB|C2|H{H}|s{sst}', build, H, sst, p_mode='C2')
pd.DataFrame(rows).to_csv(f'out/ledger_B24_{tag}.csv', index=False); pickle.dump(T, open(f'out/trades_B24_{tag}.pkl', 'wb'))
pd.set_option('display.width', 250)
print(pd.DataFrame(rows)[['vid','nD','mRD','tD','nV','mRV','tV','yrsV','inf50_D']].round(3).to_string())
