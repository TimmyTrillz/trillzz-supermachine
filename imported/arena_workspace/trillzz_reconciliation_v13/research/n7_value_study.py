"""N7 currency-value bounding diagnostic. RESEARCH ONLY. Follows N7_VALUE_FROZEN.md exactly.
Refuses to run if the frozen spec hash differs from N7_lock.json.  Reads on-disk data only.
"""
from pathlib import Path
import hashlib, json, math
import pandas as pd, numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
RAW = Path(r"C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/external_data/raw")
CCY = {'DEXUSAL': 'AU', 'DEXUSEU': 'XM', 'DEXUSNZ': 'NZ', 'DEXUSUK': 'GB'}
RT = {'base': 2.4, 'stress': 4.1}; FIN = {'base': 0.5, 'stress': 1.0}; NIGHTS = 30.4

def check_lock():
    lock = json.loads((HERE / 'N7_lock.json').read_text())
    h = hashlib.sha256((ROOT / lock['spec']).read_bytes()).hexdigest()
    if h != lock['spec_sha256']: raise SystemExit('FROZEN SPEC HASH MISMATCH - refusing to run')
    return lock

def month_end_fx():
    out = {}
    for s in CCY:
        d = pd.read_csv(RAW / f'fred_{s}' / f'{s}.csv', parse_dates=['observation_date'])
        d[s] = pd.to_numeric(d[s], errors='coerce'); d = d.dropna().set_index('observation_date')[s]
        if d.index.max() > pd.Timestamp('2024-12-31'): raise SystemExit('protected data')
        out[s] = d.groupby(d.index.to_period('M')).last()
    return pd.DataFrame(out)

def month_end_rates():
    out = {}
    for a in ['AU', 'XM', 'NZ', 'GB', 'US']:
        d = pd.read_csv(RAW / f'bis_CBPOL_{a}' / f'CBPOL_{a}.csv', usecols=['TIME_PERIOD', 'OBS_VALUE'])
        d['TIME_PERIOD'] = pd.to_datetime(d.TIME_PERIOD); d['OBS_VALUE'] = pd.to_numeric(d.OBS_VALUE, errors='coerce')
        d = d.dropna().set_index('TIME_PERIOD').OBS_VALUE
        out[a] = d.groupby(d.index.to_period('M')).last()
    return pd.DataFrame(out)

def nw(x, lag=3):
    x = np.asarray(x, float); x = x[~np.isnan(x)]; n = len(x); e = x - x.mean()
    g = e @ e / n
    for L in range(1, lag + 1): g += 2 * (1 - L / (lag + 1)) * (e[L:] @ e[:-L]) / n
    se = math.sqrt(g / n); return float(x.mean()), se, float(x.mean() / se), n

def ols_nw(y, X, lag=3):
    m = ~(np.isnan(y) | np.isnan(X).any(axis=1)); y = y[m]; X = X[m]; n = len(y)
    b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; XtXi = np.linalg.inv(X.T @ X)
    S = (X * e[:, None]).T @ (X * e[:, None]) / n
    for L in range(1, lag + 1):
        G = (X[L:] * e[L:, None]).T @ (X[:-L] * e[:-L, None]) / n; S += (1 - L / (lag + 1)) * (G + G.T)
    V = n * XtXi @ S @ XtXi; return b, np.sqrt(np.diag(V)), n

def main():
    lock = check_lock(); S = month_end_fx(); R = month_end_rates().reindex(S.index).ffill()
    anchor = pd.concat([S.shift(k) for k in range(54, 67)]).groupby(level=0).mean()
    v = -np.log(S / anchor); p = np.sign(v)
    ret = np.log(S.shift(-1) / S)                                   # t -> t+1
    carry = pd.DataFrame({s: (R[a] - R['US']) / 1200 for s, a in CCY.items()})
    x = ret + carry
    start = pd.Period('2004-07', 'M'); end = pd.Period('2022-08', 'M')   # last signal whose t+1 return exists
    idx = [t for t in S.index if start <= t <= end]
    p, x, S_, ret_ = p.loc[idx], x.loc[idx], S.loc[idx], ret.loc[idx]
    valid = p.notna() & x.notna()
    gross = (p * x).where(valid)
    dpos = p.fillna(0).diff().abs().fillna(p.fillna(0).abs())       # entry = 1, flip = 2 (spec: each unit costs one round trip)
    series = {'gross': gross.mean(axis=1)}
    for c in ('base', 'stress'):
        turn = dpos * RT[c] * 1e-4 / S_; fin = p.abs() * FIN[c] * NIGHTS * 1e-4 / S_
        series[c] = (gross - turn.where(valid) - fin.where(valid)).mean(axis=1)
    basket = x.where(valid).mean(axis=1)
    res = {'lock': lock, 'months': int(series['base'].notna().sum()), 'first_signal': str(idx[0]), 'last_signal': str(idx[-1])}
    for k, s in series.items():
        m, se, t, n = nw(s.to_numpy())
        res[k] = dict(mean_month=round(m, 6), annual_pct=round(m * 1200, 3), nw_t=round(t, 3),
                      ci95_annual_pct=[round((m - 1.96 * se) * 1200, 2), round((m + 1.96 * se) * 1200, 2)], n=n)
    b = series['base']
    h1 = b.loc[[t for t in b.index if t <= pd.Period('2013-06', 'M')]]; h2 = b.loc[[t for t in b.index if t >= pd.Period('2013-07', 'M')]]
    res['halves_base_annual_pct'] = [round(float(h1.mean()) * 1200, 3), round(float(h2.mean()) * 1200, 3)]
    beta, se, n = ols_nw(b.to_numpy(), np.column_stack([np.ones(len(b)), basket.to_numpy()]))
    res['alpha_vs_long_foreign_basket'] = dict(alpha_annual_pct=round(beta[0] * 1200, 3), alpha_t=round(beta[0] / se[0], 3), beta=round(beta[1], 3), n=n)
    res['per_currency_gross_annual_pct_descriptive'] = {s: round(float(gross[s].mean()) * 1200, 3) for s in CCY}
    res['position_changes_per_year'] = round(float(dpos.sum().sum()) / (len(idx) / 12), 2)
    res['share_months_long_foreign'] = {s: round(float((p[s] > 0).mean()), 3) for s in CCY}
    t = res['base']['nw_t']; ci = res['base']['ci95_annual_pct']
    if t >= 3.0 and min(res['halves_base_annual_pct']) > 0 and res['alpha_vs_long_foreign_basket']['alpha_t'] >= 2.0 and res['stress']['mean_month'] > 0:
        dec = 'PREDICTIVE_SIGNAL_RESEARCH_ONLY'
    elif t >= 2.0: dec = 'NOMINAL_ONLY'
    else: dec = 'NOT_SUPPORTED' + ('_UNDERPOWERED' if ci[1] >= 1.0 else '')
    res['decision'] = dec; res['account'] = 'NOT EXECUTABLE UNDER P0 (unstopped monthly hold); research only; not a validated candidate'
    out = HERE / 'outputs'; out.mkdir(exist_ok=True)
    pd.DataFrame({'gross': series['gross'], 'base': series['base'], 'stress': series['stress'], 'basket_long_foreign': basket}).to_csv(out / 'n7_monthly_series.csv')
    pd.concat({'signal_v': v.loc[idx], 'position': p, 'excess_return': x}, axis=1).to_csv(out / 'n7_positions.csv')
    (out / 'n7_results.json').write_text(json.dumps(res, indent=1)); print(json.dumps(res, indent=1))

if __name__ == '__main__':
    main()
