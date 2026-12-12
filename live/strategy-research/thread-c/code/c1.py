"""Thread C batch C1: equity premium at account-level risk, judged on FundedNext challenge outcomes.
Follows PREREG_C1_EQUITY_PREMIUM_ACCOUNT_RISK_20261212.md. Run: python3 -I c1.py"""
import glob, json, os, sys
import numpy as np, pandas as pd

BASE = '/mnt/project-files/strategy-research/thread-c'
OUT = BASE + '/results'
os.makedirs(OUT, exist_ok=True)
SIZINGS = ['CONST', 'VM']; TARGETS = [0.08, 0.12, 0.16, 0.20]
SPREAD = {'US500': 0.6, 'US30': 2.5, 'DE40': 1.5}

# ---------------- data ----------------
def shiller():
    s = pd.read_csv(BASE + '/data/shiller_sp500_monthly_datasets_github.csv', parse_dates=['Date']).set_index('Date')
    return s

def rates_monthly():
    r = pd.read_csv('/mnt/project-files/strategy-research/data/fred_rates/rates_monthly_2009_2024.csv', parse_dates=['date']).set_index('date')
    return r[['IR3TIB01USM156N', 'IR3TIB01EZM156N']].astype(float).rename(columns={'IR3TIB01USM156N': 'US', 'IR3TIB01EZM156N': 'EZ'}) / 100

def daily_close(sym):
    fs = sorted(glob.glob(f'{BASE}/data/mt5_idx/{sym}_M15_*.csv'))
    d = pd.concat([pd.read_csv(f) for f in fs])
    d['t'] = pd.to_datetime(d['server_time'], format='%Y.%m.%d %H:%M')
    d = d.sort_values('t').drop_duplicates('t')
    d['day'] = d['t'].dt.normalize()
    c = d.groupby('day')['close'].last()
    c = c[c.index.dayofweek < 5]
    return c[(c.index >= '2016-01-01') & (c.index <= '2024-12-31')]

# ---------------- challenge simulator (daily) ----------------
def sim_daily(px, rate, sizing, T, spread, start_idx, cap_days=36 * 21, target=400.0, cushion=1.25, mk=0.025, spread_mult=1.0):
    """px: DataFrame of closes (columns = symbols), equal-vol basket; rate: Series daily annual rate aligned.
    Returns ('pass'|'breach'|'timeout', days)."""
    E = 5000.0; start_E = E
    rets = px.pct_change()
    bret = rets.mean(axis=1)  # equal-weight basket return (for vol estimate)
    n = len(px); units = None; last_month = None; day_start = E
    syms = list(px.columns); k = len(syms)
    for i in range(start_idx, min(n, start_idx + cap_days)):
        p = px.iloc[i].values
        if units is not None:
            pnl = float(np.sum(units * (p - px.iloc[i - 1].values)))
            days = (px.index[i] - px.index[i - 1]).days
            fin = float(np.sum(np.abs(units) * px.iloc[i - 1].values)) * (rate.iloc[i] + mk) / 365 * days
            E += pnl - fin
            loss = day_start - E
            if loss * cushion >= 200 or E <= 4600:
                return 'breach', i - start_idx
            if E >= start_E + target:
                E -= float(np.sum(np.abs(units) * spread)) * 1.25 * spread_mult / 2
                return 'pass', i - start_idx
            if loss >= 150:  # own guard: flatten at close, re-enter next day
                E -= float(np.sum(np.abs(units) * spread)) * 1.25 * spread_mult / 2
                units = None; day_start = E; continue
        m = px.index[i].month
        if units is None or m != last_month:
            # (re)size
            if sizing == 'CONST':
                lev = T / 0.16
            else:
                win = bret.iloc[max(1, i - 21):i + 1] if i >= 22 else bret.iloc[1:i + 1]
                sig = float(win.std() * np.sqrt(252)) if len(win) > 5 else 0.16
                lev = min(T / max(sig, 1e-4), 3 * T / 0.16)
            notional_each = E * lev / k
            new_units = notional_each / p
            old = units if units is not None else np.zeros(k)
            E -= float(np.sum(np.abs(new_units - old) * spread)) * 1.25 * spread_mult / 2
            units = new_units; last_month = m
        day_start = E
    return 'timeout', cap_days

def challenge_daily(px, rate, sizing, T, spread, starts, **kw):
    res = []
    for s in starts:
        r1, d1 = sim_daily(px, rate, sizing, T, spread, s, **kw)
        if r1 != 'pass':
            res.append((r1, d1, None, None)); continue
        s2 = s + d1 + 1
        if s2 >= len(px) - 1:
            res.append(('p1_only_data_end', d1, None, None)); continue
        r2, d2 = sim_daily(px, rate, sizing, T, spread, s2, target=200.0, **kw)
        res.append(('pass2' if r2 == 'pass' else r2 + '_p2', d1, r2, d2))
    return res

def summarize(res, horizon_days=24 * 21):
    n = len(res)
    both = sum(1 for r in res if r[0] == 'pass2' and r[1] + r[3] <= horizon_days)
    both_any = sum(1 for r in res if r[0] == 'pass2')
    br = sum(1 for r in res if 'breach' in r[0])
    med = float(np.median([r[1] + r[3] for r in res if r[0] == 'pass2'])) if both_any else None
    return dict(n=n, pass_both_24m=both / n, pass_both_any=both_any / n, breach=br / n, median_days_both=med)

# ---------------- D: monthly Shiller ----------------
def sim_monthly(ret, fin, sizing, T, start, cap=36, target=400.0):
    E = 5000.0
    for j in range(start, min(len(ret), start + cap)):
        if sizing == 'CONST':
            lev = T / 0.16
        else:
            w = ret[max(0, j - 6):j]
            sig = float(np.std(w, ddof=1) * np.sqrt(12)) if len(w) >= 3 else 0.16
            lev = min(T / max(sig, 1e-4), 3 * T / 0.16)
        N = E * lev
        E += N * ret[j] - N * fin[j] / 12 - N * 0.0005
        if E <= 4600: return 'breach', j - start + 1
        if E >= 5000 + target: return 'pass', j - start + 1
    return 'timeout', cap

def run_D():
    s = shiller()
    s = s[(s.index >= '1926-06-01') & (s.index <= '2009-12-31')]
    ret = s['SP500'].pct_change().values[1:]; fin = (s['Long Interest Rate'].values[1:] / 100 + 0.025)
    idx = s.index[1:]
    starts = [i for i, t in enumerate(idx) if t >= pd.Timestamp('1927-01-01') and t <= pd.Timestamp('2007-12-31')]
    rows = []
    for S in SIZINGS:
        for T in TARGETS:
            res = []
            for st in starts:
                r1, m1 = sim_monthly(ret, fin, S, T, st)
                if r1 != 'pass': res.append((r1, m1)); continue
                r2, m2 = sim_monthly(ret, fin, S, T, st + m1, target=200.0)
                res.append(('pass2' if r2 == 'pass' else r2 + '_p2', m1 + m2))
            n = len(res)
            rows.append(dict(sizing=S, T=T, n=n,
                             pass_both_24m=sum(1 for r in res if r[0] == 'pass2' and r[1] <= 24) / n,
                             pass_both_any=sum(1 for r in res if r[0] == 'pass2') / n,
                             breach=sum(1 for r in res if 'breach' in r[0]) / n,
                             median_months=float(np.median([r[1] for r in res if r[0] == 'pass2'])) if any(r[0] == 'pass2' for r in res) else None))
    D = pd.DataFrame(rows)
    D.to_csv(OUT + '/C1_D_results.csv', index=False)
    ok = D[D.breach <= 0.20]
    choice = ok.sort_values('pass_both_24m', ascending=False).iloc[0] if len(ok) else None
    d_drift = float(np.mean(ret))  # monthly gross price drift
    return D, choice, d_drift

# ---------------- V ----------------
def stationary_bootstrap_p(x, block=20, B=10000, seed=1):
    rng = np.random.default_rng(seed); n = len(x); x = np.asarray(x); m0 = x.mean(); xc = x - m0
    cnt = 0
    for _ in range(B):
        idx = np.empty(n, dtype=int); i = rng.integers(n)
        for t in range(n):
            if t > 0 and rng.random() < 1 / block: i = rng.integers(n)
            idx[t] = i; i = (i + 1) % n
        if xc[idx].mean() >= m0: cnt += 1
    return cnt / B

def strategy_daily_returns(px, rate, sizing, T, spread, mk=0.025):
    """Continuous (no challenge) daily net returns of the sized position, equity-normalised."""
    rets = px.pct_change(); bret = rets.mean(axis=1)
    out = []; lev = None; last_m = None
    for i in range(1, len(px)):
        m = px.index[i - 1].month
        if lev is None or m != last_m:
            if sizing == 'CONST': lev_new = T / 0.16
            else:
                w = bret.iloc[max(1, i - 22):i]
                sig = float(w.std() * np.sqrt(252)) if len(w) > 5 else 0.16
                lev_new = min(T / max(sig, 1e-4), 3 * T / 0.16)
            tc = abs(lev_new - (lev or 0)) * np.mean(spread / px.iloc[i - 1].values) * 1.25 / 2
            lev = lev_new; last_m = m
        else: tc = 0
        days = (px.index[i] - px.index[i - 1]).days
        out.append(lev * float(bret.iloc[i]) - lev * (rate.iloc[i] + mk) / 365 * days - tc)
    return pd.Series(out, index=px.index[1:])

def run_V(choice, d_drift):
    S, T = choice['sizing'], float(choice['T'])
    R = rates_monthly()
    closes = {s: daily_close(s) for s in ['US500', 'US30', 'DE40']}
    us = closes['US500'].to_frame('US500')
    def rate_for(index, col):
        r = R[col].reindex(pd.date_range('2009-01-01', '2025-01-31', freq='D')).ffill()
        return r.reindex(index).ffill().bfill()
    rate_us = rate_for(us.index, 'US')
    starts = [i for i in range(22, len(us)) if us.index[i].month != us.index[i - 1].month and us.index[i] <= pd.Timestamp('2022-12-31')]
    out = {'choice': dict(sizing=S, T=T)}
    res = challenge_daily(us, rate_us, S, T, np.array([SPREAD['US500']]), starts)
    out['c1_c2_US500'] = summarize(res)
    res_s = challenge_daily(us, rate_us, S, T, np.array([SPREAD['US500']]), starts, mk=0.035, spread_mult=2.0)
    out['US500_stress'] = summarize(res_s)
    sr = strategy_daily_returns(us, rate_us, S, T, np.array([SPREAD['US500']]))
    out['c3_daily'] = dict(mean_ann=float(sr.mean() * 252), vol_ann=float(sr.std() * np.sqrt(252)),
                           sharpe=float(sr.mean() / sr.std() * np.sqrt(252)), p_boot=stationary_bootstrap_p(sr.values))
    idx3 = pd.concat([closes[s] for s in ['US500', 'US30', 'DE40']], axis=1, keys=['US500', 'US30', 'DE40']).dropna()
    rate3 = rate_for(idx3.index, 'US')  # DE40 financed at US rate here: EZ rates lower -> conservative
    st3 = [i for i in range(22, len(idx3)) if idx3.index[i].month != idx3.index[i - 1].month and idx3.index[i] <= pd.Timestamp('2022-12-31')]
    # basket vol-scaled to T: simulator sizes equal notional per leg with total lev from basket vol
    res3 = challenge_daily(idx3, rate3, S, T, np.array([SPREAD[s] for s in idx3.columns]), st3)
    out['c4_IDX3'] = summarize(res3)
    # c5 bull-market guard: shift US500 daily returns to D drift
    r = us['US500'].pct_change().fillna(0)
    shift = d_drift / 21 - r.mean()
    adj = (1 + r + shift).cumprod() * us['US500'].iloc[0]
    res5 = challenge_daily(adj.to_frame('US500'), rate_us, S, T, np.array([SPREAD['US500']]), starts)
    out['c5_bull_guard'] = summarize(res5); out['c5_shift_daily'] = float(shift)
    c = out
    crit = [c['c1_c2_US500']['pass_both_24m'] >= 0.5, c['c1_c2_US500']['breach'] <= 0.2, c['c3_daily']['mean_ann'] > 0 and c['c3_daily']['p_boot'] < 0.05,
            c['c4_IDX3']['pass_both_24m'] >= 0.4, c['c5_bull_guard']['pass_both_24m'] >= 0.4]
    out['criteria'] = crit; out['verdict'] = 'VALIDATED-PENDING-OWNER' if all(crit) else 'NO-GO'
    # descriptive: all 8 variants on US500 (not used for selection)
    allv = []
    for S2 in SIZINGS:
        for T2 in TARGETS:
            allv.append(dict(sizing=S2, T=T2, **summarize(challenge_daily(us, rate_us, S2, T2, np.array([SPREAD['US500']]), starts))))
    pd.DataFrame(allv).to_csv(OUT + '/C1_V_all_variants_DESCRIPTIVE.csv', index=False)
    return out

if __name__ == '__main__':
    D, choice, d_drift = run_D()
    print(D.to_string())
    if choice is None:
        print('No D variant meets breach <= 20%'); sys.exit()
    print('CHOICE', dict(choice), 'D monthly drift', d_drift)
    V = run_V(choice, d_drift)
    print(json.dumps(V, indent=1, default=float))
    json.dump(V, open(OUT + '/C1_V_result.json', 'w'), indent=1, default=float)
