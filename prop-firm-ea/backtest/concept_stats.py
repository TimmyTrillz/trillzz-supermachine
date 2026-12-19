import json, sys, numpy as np, pandas as pd
rng = np.random.default_rng(7)
def stats(r):
    r = np.asarray(r)
    if len(r) < 5: return dict(n=len(r), pf=np.nan, meanR=np.nan, p=np.nan, ddR=np.nan)
    pf = r[r > 0].sum() / max(1e-9, -r[r < 0].sum())
    bs = rng.choice(r, size=(5000, len(r))).mean(1)
    cum = np.cumsum(r); dd = (np.maximum.accumulate(np.r_[0, cum])[1:] - cum).max()
    return dict(n=len(r), pf=round(pf, 2), meanR=round(r.mean(), 3), p=round((bs <= 0).mean(), 3), ddR=round(dd, 1))
d = json.load(open(sys.argv[1]))
rows = []
for x in d:
    t = pd.DataFrame(x['trades'], columns=['t', 'R']); t['t'] = pd.to_datetime(t.t)
    IS = t[t.t < '2022-01-01'].R; OOS = t[t.t >= '2022-01-01'].R
    a = stats(IS); b = stats(OOS)
    rows.append(dict(sym=x['sym'], cfg=x['cfg'], **{f'is_{k}': v for k, v in a.items()}, **{f'oos_{k}': v for k, v in b.items()}))
df = pd.DataFrame(rows)
df.to_csv(sys.argv[2], index=False)
pd.set_option('display.width', 250); pd.set_option('display.max_rows', 200)
print(df.sort_values(['cfg', 'sym']).to_string(index=False))
