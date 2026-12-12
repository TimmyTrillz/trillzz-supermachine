"""FundedNext Stellar Lite $5K challenge simulation (PREREG_HIGHER_RISK_20261212.md, 'Challenge simulation')."""
import numpy as np, pandas as pd, pickle
VS, VE = pd.Timestamp('2018-01-01'), pd.Timestamp('2025-01-01')
BUDGETS = [25.0, 37.5, 50.0, 75.0, 100.0]

def prep_trades(df):
    df = df.copy()
    df['entry_t'] = pd.to_datetime(df.entry_t); df['exit_t'] = pd.to_datetime(df.exit_t)
    df = df[(df.entry_t >= VS) & (df.entry_t < VE)].sort_values('entry_t').reset_index(drop=True)
    df['sday'] = (df.exit_t + pd.Timedelta(hours=2)).dt.normalize()     # server day of exit (approx. UTC+2)
    return df

def run_path(tr, B, horizon_days=365):
    """tr: DataFrame of trades (chronological) from a start point. Returns (outcome, days, max_dd)."""
    if len(tr) == 0: return 'neither', np.nan, 0.0
    t_start = tr.entry_t.iloc[0]; t_end = t_start + pd.Timedelta(days=horizon_days)
    units = np.floor(B/tr.risk_u.values + 1e-9)
    pnl = units*tr.pnl_u.values; mae = units*tr.mae_u.values; risk = units*tr.risk_u.values
    phase, target = 1, 5400.0
    bal = 5000.0; days = set(); day = None; day_net = 0.0; worst = 0.0; peak = 5000.0
    for k in range(len(tr)):
        if tr.entry_t.iloc[k] >= t_end: break
        if units[k] == 0: continue
        d = tr.sday.iloc[k]
        if d != day: day, day_net = d, 0.0
        day_loss = max(0.0, -day_net)
        # internal guard: day's net realized loss + this trade's risk must stay <= $180
        if day_loss + risk[k] > 180.0: continue
        # floating loss checks (static floor and daily limit) at the trade's worst point
        if bal - mae[k] <= 4600.0 or day_loss + mae[k] >= 200.0:
            return 'breach', (tr.exit_t.iloc[k]-t_start).days, max(worst, peak-(bal-mae[k]))
        bal += pnl[k]; day_net += pnl[k]
        worst = max(worst, peak - bal); peak = max(peak, bal)
        if pnl[k] != 0: days.add(d)
        if bal <= 4600.0 or -day_net >= 200.0:
            return 'breach', (tr.exit_t.iloc[k]-t_start).days, worst
        if bal >= target and len(days) >= 2:
            if phase == 1:
                phase, target, bal, peak, days, day_net, day = 2, 5200.0, 5000.0, 5000.0, set(), 0.0, None
            else:
                return 'pass', (tr.exit_t.iloc[k]-t_start).days, worst
    return 'neither', np.nan, worst

def rolling_starts(tr, B, step_days=5):
    starts = pd.date_range(VS, VE - pd.Timedelta(days=365), freq=f'{step_days}D')
    res = []
    for s in starts:
        sub = tr[tr.entry_t >= s]
        res.append(run_path(sub, B))
    return summarize(res)

def bootstrap(tr, B, n=2000, block=20, seed=7):
    rng = np.random.default_rng(seed)
    days = sorted(tr.sday.unique()); groups = {d: g for d, g in tr.groupby('sday')}
    alldays = pd.bdate_range(VS, VE - pd.Timedelta(days=1))
    res = []
    nb = int(np.ceil(252/block))
    for _ in range(n):
        parts = []; t0 = pd.Timestamp('2030-01-01'); off = 0
        for b in range(nb):
            i = rng.integers(0, len(alldays)-block)
            for j in range(block):
                g = groups.get(alldays[i+j])
                if g is not None:
                    g = g.copy(); shift = t0 + pd.Timedelta(days=off) - alldays[i+j]
                    g['entry_t'] = g.entry_t + shift; g['exit_t'] = g.exit_t + shift; g['sday'] = t0 + pd.Timedelta(days=off)
                    parts.append(g)
                off += 1
        p = pd.concat(parts).sort_values('entry_t') if parts else tr.iloc[:0]
        res.append(run_path(p, B, horizon_days=10**5))
    return summarize(res)

def summarize(res):
    o = np.array([r[0] for r in res]); dd = np.array([r[2] for r in res]); dys = np.array([r[1] for r in res], float)
    return dict(p_pass=(o == 'pass').mean(), p_breach=(o == 'breach').mean(), p_neither=(o == 'neither').mean(),
                med_days=np.nanmedian(dys[o == 'pass']) if (o == 'pass').any() else np.nan, worst_dd=np.max(dd), n=len(o))
