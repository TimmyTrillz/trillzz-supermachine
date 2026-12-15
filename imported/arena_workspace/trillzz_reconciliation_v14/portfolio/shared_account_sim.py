"""ONE chronological $5,000 account under the APPROVED P0 policy, shared by many strategies.

Replaces the v13 '-$511' figure, which was a SUM OF 23 SEPARATE per-strategy simulations (each on its own
account with its own guards) and is NOT a tradable account result.

Rules (all APPROVED P0, unchanged):
 * entries processed in time order; positions whose exit <= the new entry time are closed first, P&L realised;
 * admit only if: account not shut down; realised P&L of the entry's broker day > -$50 (daily pause);
   open gross notional + new notional <= $1,000; trade's own nominal stop risk <= $12.50;
 * shutdown when realised equity change <= -$150: no further entries (open positions run to their recorded exit,
   because no floating marks exist -> this UNDERSTATES losses after the trigger).
Limits of the input: only closed P&L exists (no floating equity), A1 has no timestamps (entry 10:00, exit assumed
14:00 = latest possible, which overstates occupancy). Same-timestamp ties are resolved by a random strategy order;
500 seeded permutations are reported because the allocation is order-dependent.
"""
from pathlib import Path
import json
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent
WS = HERE.parents[1]
CAP_N, CAP_R, PAUSE, STOP = 1000.0, 12.50, 50.0, 150.0
SRC = {
 'A1': 'trillzz_lab/a1_{m}_events.csv',
 'D1-B': 'trillzz_discovery/D1-B_{m}_events.csv', 'D1-C': 'trillzz_discovery/D1-C_{m}_events.csv', 'D1-F': 'trillzz_discovery/D1-F_{m}_events.csv',
 **{f'D2-0{i}': f'trillzz_d2/D2-0{i}_{{m}}_trades.csv' for i in range(1, 6)},
 **{f'D2-0{i}': f'trillzz_d2_continuation/D2-0{i}_{{m}}_trades.csv' for i in range(6, 9)},
 'D2-09': 'trillzz_factory/outputs/batch_01/D2-09_{m}_trades.csv',
 **{f'D2-{i}': f'trillzz_factory/outputs/batch_01/D2-{i}_{{m}}_trades.csv' for i in range(10, 14)},
 'D2-14': 'trillzz_factory/outputs/batch_02/D2-14_{m}_trades.csv', 'D2-15': 'trillzz_factory/outputs/batch_03/D2-15_{m}_trades.csv',
 'D2-16': 'trillzz_factory/outputs/batch_04/D2-16_{m}_trades.csv',
 'D2-18': 'trillzz_factory/outputs/batch_06/D2-18_{m}_trades.csv', 'D2-19': 'trillzz_factory/outputs/batch_06/D2-19_{m}_trades.csv',
 'D2-20': 'trillzz_economic_audit/outputs/D2-20_{m}_legs.csv',
}
SETS = {
 'ALL_23_DIAGNOSTIC': list(SRC),
 'NON_REJECTED_6_SELECTION_BIASED': ['D1-B', 'D1-C', 'D2-03', 'D2-04', 'D2-10', 'D2-19'],   # D2-02 excluded: PIT defect
}

def load(k, m):
    d = pd.read_csv(WS / SRC[k].format(m=m)); d = d[d.status == 'completed'].copy()
    if k == 'D2-20':     # one portfolio ticket per week: both legs, gross notional summed
        d['entry_time'] = pd.to_datetime(d.entry_time); d['exit_bar_time'] = pd.to_datetime(d.exit_bar_time)
        g = d.groupby('date').agg(entry=('entry_time', 'min'), exit=('exit_bar_time', 'max'), notional=('notional_usd', 'sum'),
                                  risk=('nominal_stop_risk_usd', 'max'), pnl=('net_usd', 'sum'), legs=('symbol', 'count'))
        g = g[g.legs == 2]
        return pd.DataFrame(dict(id=k, entry=g.entry, exit=g.exit, notional=g.notional, risk=g.risk, pnl=g.pnl)).reset_index(drop=True)
    if 'entry_time' in d:
        entry = pd.to_datetime(d.entry_time); exit_ = pd.to_datetime(d.exit_bar_time)
    else:                # A1: no timestamps in the file
        entry = pd.to_datetime(d.date) + pd.Timedelta(hours=10); exit_ = pd.to_datetime(d.date) + pd.Timedelta(hours=14)
    return pd.DataFrame(dict(id=k, entry=entry.values, exit=exit_.values, notional=d.notional_usd.values,
                             risk=d.nominal_stop_risk_usd.values, pnl=d.net_usd.values))

def simulate(ev, order):
    ev = ev.assign(rank=ev.id.map(order)).sort_values(['entry', 'rank']).reset_index(drop=True)
    open_, eq, peak, maxdd, day_pnl, shut = [], 0.0, 0.0, 0.0, {}, None
    adm = {k: 0 for k in ev.id.unique()}; rej = {'notional': 0, 'daily_pause': 0, 'shutdown': 0, 'risk': 0}; pnl_by = {k: 0.0 for k in adm}
    def close_until(t):
        nonlocal eq, peak, maxdd, shut
        for o in sorted([o for o in open_ if o['exit'] <= t], key=lambda o: o['exit']):
            open_.remove(o); eq += o['pnl']; pnl_by[o['id']] += o['pnl']; dk = o['exit'].date(); day_pnl[dk] = day_pnl.get(dk, 0) + o['pnl']
            peak = max(peak, eq); maxdd = max(maxdd, peak - eq)
            if shut is None and eq <= -STOP: shut = o['exit']
    for r in ev.itertuples():
        close_until(r.entry)
        if shut is not None: rej['shutdown'] += 1; continue
        if day_pnl.get(r.entry.date(), 0) <= -PAUSE: rej['daily_pause'] += 1; continue
        if r.risk > CAP_R: rej['risk'] += 1; continue
        if sum(o['notional'] for o in open_) + r.notional > CAP_N: rej['notional'] += 1; continue
        open_.append(dict(id=r.id, exit=r.exit, notional=r.notional, pnl=r.pnl)); adm[r.id] += 1
    close_until(pd.Timestamp.max)
    return dict(net=round(eq, 2), max_closed_dd=round(maxdd, 2), shutdown=str(shut) if shut is not None else '', admitted=adm, rejected=rej, pnl_by=pnl_by)

def main():
    rng = np.random.default_rng(20261120); res = {}; rows = []
    for name, ids in SETS.items():
        for m in ('base', 'stress'):
            ev = pd.concat([load(k, m) for k in ids], ignore_index=True)
            ev['entry'] = pd.to_datetime(ev.entry); ev['exit'] = pd.to_datetime(ev.exit)
            sep = round(float(ev.pnl.sum()), 2)
            ref = simulate(ev, {k: i for i, k in enumerate(sorted(ids))})
            perm = [simulate(ev, {k: i for i, k in enumerate(rng.permutation(ids))})['net'] for _ in range(500)]
            sh = sum(1 for _ in [0])
            res[f'{name}|{m}'] = dict(signals=len(ev), sum_of_separate_unconstrained=sep, one_account_alphabetical=ref,
                                     one_account_500_tie_orders=dict(mean=round(float(np.mean(perm)), 2), p05=round(float(np.percentile(perm, 5)), 2),
                                                                     p95=round(float(np.percentile(perm, 95)), 2), share_net_positive=round(float(np.mean(np.array(perm) > 0)), 3)))
            rows.append(dict(set=name, costs=m, signals=len(ev), sum_of_separate=sep, one_account_net=ref['net'],
                             tie_order_p05=res[f'{name}|{m}']['one_account_500_tie_orders']['p05'], tie_order_p95=res[f'{name}|{m}']['one_account_500_tie_orders']['p95'],
                             admitted=sum(ref['admitted'].values()), rej_notional=ref['rejected']['notional'], rej_pause=ref['rejected']['daily_pause'],
                             rej_shutdown=ref['rejected']['shutdown'], max_closed_dd=ref['max_closed_dd'], shutdown_on=ref['shutdown']))
    pd.DataFrame(rows).to_csv(HERE / 'shared_account_results.csv', index=False)
    (HERE / 'shared_account_detail.json').write_text(json.dumps(res, indent=1, default=str))
    print(pd.DataFrame(rows).to_string(index=False))
    for k, v in res.items(): print(k, 'admitted by id:', {a: b for a, b in v['one_account_alphabetical']['admitted'].items() if b})

if __name__ == '__main__':
    main()
