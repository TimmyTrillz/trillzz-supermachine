"""Is there ANY statistically real after-cost edge among everything already tried?  (read-only on all sources)

Universe: every executed implementation with trade-level files on 2023-2024 development data.
  Opus  S001-S003, S005-S007, S009, S010 (outputs/trades/*_BASE.csv), S011 (v4 clock-corrected event ledger), S012, S013 (v2 trades)
  Arena A1, D1-B/C/F, D2-01..D2-16, D2-18, D2-19, D2-20 (v14 shared_account_sim sources)
  Excluded as candidates (sensitivity run includes them): S008 (INVALID leg-drop), D2-02 (PIT defect).
Costs: C14 = original BASE net - $0.07 per 0.01-lot round trip (v15 correction; D2-20 two legs).  C07 = original.
Each strategy -> daily net P&L on the common calendar of trading days 2023-01-02..2024-12-31 (0 = no trade).
Tests (H0: no strategy has positive expected daily P&L):
  White (2000) Reality Check on sqrt(n)*mean;  Hansen (2005) SPA_c (studentised, consistent recentring).
  Joint stationary bootstrap of days (Politis-Romano), mean block 10 days, B = 10,000, seed fixed.
The tested universe is a LOWER BOUND on what was actually tried (479 Opus config rows, other agents' runs unknown), so the
p-values below are, if anything, too favourable to finding an edge.
"""
from pathlib import Path
import sys, json, math
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent; WS = HERE.parents[1]
O = Path(r'C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/outputs')
sys.path.insert(0, str(WS / 'trillzz_reconciliation_v14' / 'portfolio'))
import shared_account_sim as SAS
EXTRA = 0.07

def opus(sid, path, date_col, pnl_col, fmt):
    d = pd.read_csv(path)
    day = pd.to_datetime(d[date_col], format=fmt).dt.normalize()
    return pd.Series(d[pnl_col].astype(float).values, index=day)

def load_all():
    S = {}
    for s in ['S001', 'S002', 'S003', 'S005', 'S006', 'S007', 'S008', 'S009', 'S010']:
        S[s] = opus(s, O / 'trades' / f'{s}_BASE.csv', 'exit_bar_open', 'pnl_usd_0.01lot', '%Y.%m.%d %H:%M:%S')
    for s in ['S012', 'S013']:
        S[s] = opus(s, O / 'v2' / 'trades' / f'{s}_BASE.csv', 'exit_bar_open', 'pnl_usd_0.01lot', '%Y.%m.%d %H:%M:%S')
    led = pd.read_csv(O / 'S011_COMPLETE_EVENT_LEDGER.csv')                 # v4 clock-corrected frozen primary ($122.60)
    S['S011'] = pd.Series(led.net_usd.astype(float).values, index=pd.to_datetime(led.fomc_statement_day))
    for k in SAS.SRC:
        d = pd.read_csv(WS / SAS.SRC[k].format(m='base')); d = d[d.status == 'completed']
        t = 'exit_bar_time' if 'exit_bar_time' in d else 'date'
        S[k] = pd.Series(d.net_usd.astype(float).values, index=pd.to_datetime(d[t]).dt.normalize())
    return S

def daily_matrix(S, scenario):
    days = pd.bdate_range('2023-01-02', '2024-12-31')
    M = {}
    for k, s in S.items():
        s = s[(s.index >= days[0]) & (s.index <= days[-1])]
        if scenario == 'C14':
            s = s - EXTRA                                                     # every row = one 0.01-lot round trip (D2-20 rows are legs)
        M[k] = s.groupby(level=0).sum().reindex(days, fill_value=0.0)
    return pd.DataFrame(M)

def stationary_idx(n, B, L, rng):
    p = 1.0 / L; idx = np.empty((B, n), dtype=np.int64)
    start = rng.integers(0, n, B); idx[:, 0] = start
    for t in range(1, n):
        new = rng.random(B) < p
        idx[:, t] = np.where(new, rng.integers(0, n, B), (idx[:, t - 1] + 1) % n)
    return idx

def tests(X, B=10000, L=10, seed=20261124):
    n, K = X.shape; xb = X.mean(0); rng = np.random.default_rng(seed)
    idx = stationary_idx(n, B, L, rng)
    boot = np.stack([X[i].mean(0) for i in idx])                              # B x K bootstrap means
    omega = np.sqrt(n) * boot.std(0, ddof=1); omega[omega == 0] = np.inf
    V = np.sqrt(n) * xb.max()
    rc = np.sqrt(n) * (boot - xb).max(1); p_rc = float((rc >= V).mean())
    T = max(0.0, (np.sqrt(n) * xb / omega).max())
    thr = -np.sqrt(2 * np.log(np.log(n)))
    mu_c = np.where(np.sqrt(n) * xb / omega <= thr, xb, 0.0)                    # SPA_c recentring
    Tstar = np.maximum(0.0, (np.sqrt(n) * (boot - xb + mu_c) / omega).max(1)); p_spa = float((Tstar >= T).mean())
    t_ind = np.sqrt(n) * xb / omega
    return dict(n_days=n, n_strategies=K, best_mean_daily_usd=float(xb.max()), best_t=float(t_ind.max()), p_white_rc=p_rc, p_hansen_spa_c=p_spa), t_ind, xb

def main():
    S = load_all(); out = {}; tables = []
    for scen in ('C14', 'C07'):
        M = daily_matrix(S, scen)
        for label, cols in [('main_excl_invalid', [c for c in M if c not in ('S008', 'D2-02')]), ('incl_S008_D2-02', list(M))]:
            X = M[cols].to_numpy(float); r, t, xb = tests(X)
            best = cols[int(np.argmax(t))]
            naive_p = 0.5 * math.erfc(r['best_t'] / math.sqrt(2))
            r.update(best_by_t=best, naive_one_sided_p_of_best=naive_p, bonferroni_p_of_best=min(1.0, naive_p * len(cols)))
            out[f'{scen}|{label}'] = r
            if label == 'main_excl_invalid':
                tables.append(pd.DataFrame({'id': cols, 'scenario': scen, 'total_usd_2y': (M[cols].sum()).round(2).values,
                                            'mean_daily_usd': xb.round(4), 't_stat_block_boot': np.round(t, 3)}).sort_values('t_stat_block_boot', ascending=False))
    pd.concat(tables).to_csv(HERE / 'per_strategy_t.csv', index=False)
    (HERE / 'reality_check_results.json').write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1)); print(tables[0].head(8).to_string(index=False))

if __name__ == '__main__':
    main()
