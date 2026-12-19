"""Challenge pass rates from concept trade streams (R per trade, fixed risk % of initial per trade).
Approximation: P&L booked at entry time order; no intraday floating loss tracking."""
import json, sys, numpy as np, pandas as pd
tr = json.load(open('../reports/concepts_trades.json'))
def stream(cfg, syms):
    rows = [(pd.Timestamp(t), r) for x in tr if x['cfg'] == cfg and x['sym'] in syms for t, r in x['trades']]
    return pd.DataFrame(rows, columns=['t', 'R']).sort_values('t').reset_index(drop=True)
def sim(s, start, risk, horizon_days, target=8.0, floor=6.0):
    end = start + pd.Timedelta(days=horizon_days)
    x = s[(s.t >= start) & (s.t < end)]
    eq = 0.0
    for t, r in zip(x.t, x.R):
        eq += r * risk
        if eq <= -floor: return 'FAIL', (t - start).days, eq
        if eq >= target: return 'PASS', (t - start).days, eq
    return 'OPEN', horizon_days, eq
out = []
for cfg, syms in [('RSI2_D1_10', ['GBPUSD', 'USDJPY', 'US30', 'US500']), ('RSI2_D1_5', ['GBPUSD', 'USDJPY', 'US30', 'US500']),
                  ('DON_H4_20', ['XAUUSD'])]:
    s = stream(cfg, syms)
    for risk in (0.5, 1.0):
        for hz in (180, 365):
            res = [sim(s, st, risk, hz) for st in pd.date_range('2015-01-01', '2024-07-01', freq='MS')]
            o = pd.Series([r[0] for r in res])
            pdays = [r[1] for r in res if r[0] == 'PASS']
            out.append(dict(cfg=cfg, risk=risk, horizon=hz, n=len(o), pass_pct=round((o == 'PASS').mean() * 100, 1),
                            fail_pct=round((o == 'FAIL').mean() * 100, 1), med_days=float(np.median(pdays)) if pdays else None,
                            med_open_pnl=round(float(np.median([r[2] for r in res if r[0] == 'OPEN'])), 2) if (o == 'OPEN').any() else None))
df = pd.DataFrame(out); print(df.to_string(index=False)); df.to_csv('../reports/stream_challenge.csv', index=False)
