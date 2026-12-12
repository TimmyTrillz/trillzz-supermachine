"""Batch 4: walk-forward ML (PREREG_HR_BATCH4_ML_20261212.md)."""
import numpy as np, pandas as pd, pickle, sys, time
import lightgbm as lgb
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from data import *
from families2 import Ctx
from families3 import ICtx
import run_search
from run_search import evaluate

USD7 = ['EURUSD','GBPUSD','AUDUSD','NZDUSD','USDJPY','USDCAD','USDCHF']
UNITS = {'FX8': FX, 'METALS2': METALS, 'IDX3': INDICES}
cal = pd.read_csv('/mnt/project-files/strategy-research/data/US_EVENT_CALENDAR_2010_2024.csv')
EVDAYS = set(pd.to_datetime(cal.date).dt.normalize())

def usd_strength():
    parts = []
    for s in USD7:
        m = load_m15(s); h = m.o[m.index.minute == 0]
        r1 = np.log(h).diff(1); r4 = np.log(h).diff(4)
        sgn = 1 if s.startswith('USD') else -1
        parts.append(pd.DataFrame({'u1': sgn*r1, 'u4': sgn*r4}))
    df = pd.concat(parts, axis=1)
    return pd.DataFrame({'usd1': df['u1'].mean(axis=1), 'usd4': df['u4'].mean(axis=1)})

def asof(series, times):
    idx = series.index.searchsorted(times, side='right') - 1
    v = np.where(idx >= 0, series.values[np.maximum(idx, 0)], np.nan)
    return v

def features(C, usd, start, end):
    t = C.t; o = pd.Series(C.o, index=t)
    hrs = (t.minute == 0) & (t.weekday < 5) & (t.hour >= 2) & (t.hour <= 16) & (t >= start) & (t < end)
    di = np.nonzero(hrs)[0]
    di = di[C.ok_week(di) & np.isfinite(C.atr[di]) & (di + 1 < len(t))]
    di = di[(t[di + 1] - t[di]) == pd.Timedelta(minutes=15)]
    ts = t[di]; atr = C.atr[di]; px = C.o[di]
    X = pd.DataFrame(index=ts)
    for L in (1, 2, 4, 8, 24, 120):
        X[f'mv{L}'] = (px - asof(o, ts - pd.Timedelta(hours=L))) / atr
    lab = (ts + pd.Timedelta(hours=3)).floor('D')
    pr = C.prev.reindex(lab)
    X['vs_ph'] = (px - pr.ph.values)/atr; X['vs_pl'] = (px - pr.pl.values)/atr; X['vs_pc'] = (px - pr.pc.values)/atr
    # range so far today (bars before the decision bar)
    m = C.m; labm = (m.index + pd.Timedelta(hours=3)).floor('D')
    hi = m.h.groupby(labm).cummax().shift(1); lo = m.l.groupby(labm).cummin().shift(1)
    same = pd.Series(labm, index=m.index).shift(1) == pd.Series(labm, index=m.index)
    hi = hi.where(same); lo = lo.where(same)
    rng = (hi - lo).values[di]
    X['rngpos'] = np.where(rng > 0, (px - lo.values[di])/np.where(rng > 0, rng, 1), 0.5)
    ret = np.log(m.c).diff()
    v4 = ret.rolling(16).std().shift(1); v20 = ret.rolling(96*20, min_periods=96*5).std().shift(1)
    X['vol_ratio'] = (v4/v20).values[di]
    X['hour'] = ts.hour; X['dow'] = ts.weekday
    X['event'] = np.array([d in EVDAYS for d in ts.normalize()], float)
    X['usd1'] = asof(usd.usd1.dropna(), ts); X['usd4'] = asof(usd.usd4.dropna(), ts)
    atr_d = C.d.atr; ar = (atr_d/atr_d.rolling(100, min_periods=50).mean())
    X['atr_ratio'] = asof(pd.Series(ar.values, index=C.d.close_t.values).dropna(), ts)
    # label + exit index
    ei = di + 1
    cap = C.at(ts.normalize() + pd.Timedelta(hours=19, minutes=45))
    want = t.searchsorted(t[ei] + pd.Timedelta(hours=4))
    xi = np.where(cap > 0, np.minimum(want, cap), -1)
    y = (C.o[np.maximum(xi, 0)] > C.o[ei]).astype(int)
    ok = (xi > ei)
    X = X[ok]; return X, ei[ok], xi[ok], y[ok]

def make_model(kind):
    if kind == 'lgb':
        return lgb.LGBMClassifier(n_estimators=200, num_leaves=15, learning_rate=0.03, min_child_samples=200,
                                  subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=1, verbose=-1)
    return make_pipeline(StandardScaler(), LogisticRegression(C=0.1, max_iter=2000))

def walk_forward(unit, stress=False):
    syms = UNITS[unit]
    if unit == 'IDX3':
        ctxs = {s: ICtx(s, stress) for s in syms}; start, end, first_test = pd.Timestamp('2018-01-01'), pd.Timestamp('2025-01-01'), 2019
    else:
        ctxs = {s: Ctx(s, stress) for s in syms}; start, end, first_test = pd.Timestamp('2015-01-01'), pd.Timestamp('2025-01-01'), 2016
    usd = usd_strength()
    data = []
    for s in syms:
        X, ei, xi, y = features(ctxs[s], usd, start, end)
        X = X.copy(); X['sym'] = s; X['ei'] = ei; X['xi'] = xi; X['y'] = y
        data.append(X)
    D = pd.concat(data).sort_index()
    feats = [c for c in D.columns if c not in ('sym', 'ei', 'xi', 'y')]
    D[feats] = D[feats].replace([np.inf, -np.inf], np.nan)
    preds = {}
    for kind in ('lgb', 'logit'):
        P = pd.Series(np.nan, index=range(len(D)))
        yrs = D.index.year
        for Y in range(first_test, 2025):
            tr = (yrs < Y); te = (yrs == Y)
            Xtr = D.loc[tr, feats]; ytr = D.y[tr]
            if kind == 'logit':
                med = Xtr.median(); Xtr = Xtr.fillna(med); Xte = D.loc[te, feats].fillna(med)
            else:
                Xte = D.loc[te, feats]
            mdl = make_model(kind).fit(Xtr, ytr)
            P[np.nonzero(te)[0]] = mdl.predict_proba(Xte)[:, 1]
        preds[kind] = P.values
    return ctxs, D, preds

def trades_for(ctxs, D, p, th):
    dfs = []
    for s, g in D.assign(p=p).groupby('sym'):
        g = g[np.isfinite(g.p)]
        sig = np.where(g.p >= th, 1, np.where(g.p <= 1 - th, -1, 0))
        g = g[sig != 0]; sig = sig[sig != 0]
        C = ctxs[s]; busy = -1; rows = []
        for (ei, xi), sd in zip(g[['ei', 'xi']].values, sig):
            if ei <= busy: continue
            rows.append((ei, sd, xi)); busy = xi
        if rows:
            a = np.array(rows)
            dfs.append(C.sim(a[:, 0], a[:, 1], 0.5*C.atr[a[:, 0]], np.zeros(len(a)), a[:, 2]))
    return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

if __name__ == '__main__':
    unit = sys.argv[1]; stress = len(sys.argv) > 2 and sys.argv[2] == 'stress'
    t0 = time.time()
    ctxs, D, preds = walk_forward(unit, stress)
    print(unit, 'samples', len(D), 'built', round(time.time()-t0), flush=True)
    run_search.DSTART['ML'] = '2019-01-01' if unit == 'IDX3' else '2016-01-01'
    run_search.VS = pd.Timestamp('2021-01-01') if unit == 'IDX3' else pd.Timestamp('2018-01-01')
    rows, trades = [], {}
    for kind in ('lgb', 'logit'):
        # out-of-sample accuracy for the record
        ok = np.isfinite(preds[kind]); acc = ((preds[kind][ok] >= 0.5) == D.y.values[ok]).mean()
        for th in (0.55, 0.60):
            vid = f'ML|{unit}|{kind}|th{th}'
            df = trades_for(ctxs, D, preds[kind], th)
            r, keep = evaluate('ML', df)
            rows.append(dict(vid=vid, fam='ML', sym=unit, p_model=kind, p_th=th, oos_acc=acc, **r)); trades[vid] = keep
            print(rows[-1], flush=True)
    tag = 'stress' if stress else 'base'
    pd.DataFrame(rows).to_csv(f'out/ledger_ML_{unit}_{tag}.csv', index=False)
    pickle.dump(trades, open(f'out/trades_ML_{unit}_{tag}.pkl', 'wb'))
