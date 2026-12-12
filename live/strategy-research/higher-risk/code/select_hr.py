import numpy as np, pandas as pd, pickle, sys
from scipy import stats
OUT = '/home/claude/hr/out/'
FAMS = ['F7','F8','F10','F10i','G']
DIMS = {'F7': {'p_h': list(range(24)), 'p_H': [1,2,4]},
        'F8': {'p_N': [1,2], 'p_M': [3,6], 'p_stop': ['far','mid'], 'p_tgt': [1.0,2.0,0.0]},
        'F10': {'p_g': [0.1,0.25,0.5], 'p_exit': ['4h','24h','fill']},
        'F10i': {'p_g': [0.25,0.5,1.0], 'p_exit': ['close','fill']},
        'G1': {'p_N': [10,20,55], 'p_M': [5,10,20], 'p_k': [1.5,2,3]},
        'G2': {'p_f': [10,20,50], 'p_k': [2,3]},
        'G3': {'p_t': [5,10,20], 'p_exit': ['r50','r70','d5','d10'], 'p_k': [2,3]},
        'G4': {'p_L': [10,20], 'p_z': [1.5,2,2.5], 'p_H': [3,5,10], 'p_k': [2,3]}}
CIRC = {('F7','p_h')}

def load(tag):
    L = pd.concat([pd.read_csv(OUT+f'ledger_{f}_{tag}.csv') for f in FAMS], ignore_index=True)
    T = {}
    for f in FAMS:
        with open(OUT+f'trades_{f}_{tag}.pkl','rb') as fh: T.update(pickle.load(fh))
    return L, T

def neighbours(L):
    """fraction of one-step grid neighbours with mean V R > 0 (base)."""
    frac = {}
    for fam, dims in DIMS.items():
        sub = L[L.fam == fam]
        allp = [c for c in sub.columns if c.startswith('p_') and sub[c].notna().any()]
        key = lambda r, skip: tuple((c, str(r[c])) for c in allp if c != skip)
        idx = {}
        for _, r in sub.iterrows(): idx[tuple((c, str(r[c])) for c in allp)] = r.mRV
        for _, r in sub.iterrows():
            vals = []
            for d, order in dims.items():
                try: pos = [str(x) for x in order].index(str(r[d]))
                except ValueError: continue
                for step in (-1, 1):
                    q = pos + step
                    if (fam, d) in CIRC: q %= len(order)
                    if 0 <= q < len(order):
                        k = tuple((c, str(order[q]) if c == d else str(r[c])) for c in allp)
                        if k in idx: vals.append(idx[k])
            vals = np.array(vals, float)
            frac[r.vid] = np.mean(np.nan_to_num(vals, nan=-1) > 0) if len(vals) else np.nan
    return pd.Series(frac)

if __name__ == '__main__':
    L, T = load('base')
    L['dpass'] = (L.nD >= 40) & (L.mRD > 0) & (L.tD >= 2.0)
    print('variants', len(L), 'D-passers', int(L.dpass.sum()))
    print(L.groupby('fam').agg(n=('vid','size'), dpass=('dpass','sum')))
    L.to_csv(OUT+'ledger_all_base.csv', index=False)
    L[L.dpass].vid.to_csv(OUT+'dpassers.txt', index=False, header=False)
