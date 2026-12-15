"""Approved-versus-hypothetical feasibility from MEASURED development trades.

Only the P0 scenario is APPROVED. Every other scenario is NOT APPROVED and is here for
offline feasibility analysis only.  Scaling is linear in 0.01-lot multiples: k = the largest
whole multiple allowed by BOTH the per-trade stop-risk cap and the gross-notional cap.  Costs
(spread, slippage, $0.07 commission per 0.01) scale with k.  The $50 daily pause and $150 shutdown
are applied to realised closed P&L in time order only (floating equity is not in these files),
which UNDERSTATES how often the guards would bite.  Nothing here is a pass probability.
"""
from pathlib import Path
import json, math
import pandas as pd, numpy as np

HERE = Path(__file__).resolve().parent
WS = HERE.parents[1]

SCEN = [
 # name, approved, gross notional cap, per-trade nominal stop-risk cap, daily pause, overall shutdown
 ('P0_APPROVED',            True,  1000.0, 12.50,  50.0, 150.0),
 ('H1_NOT_APPROVED_N2500',  False, 2500.0, 12.50,  50.0, 150.0),
 ('H2_NOT_APPROVED_N5000_R25', False, 5000.0, 25.00, 50.0, 150.0),
 ('H3_NOT_APPROVED_FIRM_ONLY_R50', False, math.inf, 50.00, 200.0, 400.0),
]
FILES = {
 'A1': 'trillzz_lab/a1_base_events.csv',
 'D1-B': 'trillzz_discovery/D1-B_base_events.csv', 'D1-C': 'trillzz_discovery/D1-C_base_events.csv',
 'D1-F': 'trillzz_discovery/D1-F_base_events.csv',
 **{f'D2-0{i}': f'trillzz_d2/D2-0{i}_base_trades.csv' for i in range(1, 6)},
 **{f'D2-0{i}': f'trillzz_d2_continuation/D2-0{i}_base_trades.csv' for i in range(6, 9)},
 'D2-09': 'trillzz_factory/outputs/batch_01/D2-09_base_trades.csv',
 **{f'D2-{i}': f'trillzz_factory/outputs/batch_01/D2-{i}_base_trades.csv' for i in range(10, 14)},
 'D2-14': 'trillzz_factory/outputs/batch_02/D2-14_base_trades.csv',
 'D2-15': 'trillzz_factory/outputs/batch_03/D2-15_base_trades.csv',
 'D2-16': 'trillzz_factory/outputs/batch_04/D2-16_base_trades.csv',
 'D2-18': 'trillzz_factory/outputs/batch_06/D2-18_base_trades.csv',
 'D2-19': 'trillzz_factory/outputs/batch_06/D2-19_base_trades.csv',
 'D2-20': 'trillzz_economic_audit/outputs/D2-20_base_portfolio.csv',
}
MC_ASSUMED_R_PER_YEAR = 0.10 * 2 * 250      # the illustrative 82.3% model: +0.10R, 2 trades/day, 250 days
FLAGS = {'D2-02': 'PIT_DEFECT_NOT_EVIDENCE'}

def load(k):
    d = pd.read_csv(WS / FILES[k])
    if k == 'D2-20':
        d = d.rename(columns={'gross_notional_usd': 'notional_usd', 'initial_nominal_stop_risk_usd': 'nominal_stop_risk_usd'})
    d = d[d.status == 'completed'].copy()
    d['day'] = pd.to_datetime(d['date']).dt.date
    return d.sort_values('day')

def run(d, cap_n, cap_r, pause, stop):
    k = np.floor(np.minimum(cap_r / d.nominal_stop_risk_usd, cap_n / d.notional_usd) + 1e-9).astype(int)
    pnl = (k * d.net_usd).to_numpy(); days = d.day.to_numpy()
    eq = 0.0; total = 0.0; shut_on = None; paused_day = None; skipped_guard = 0; daily = {}
    for p, dy, kk in zip(pnl, days, k):
        if kk == 0: continue
        if shut_on is not None or paused_day == dy: skipped_guard += 1; continue
        eq += p; daily[dy] = daily.get(dy, 0) + p
        if daily[dy] <= -pause: paused_day = dy
        if eq <= -stop: shut_on = dy
    executable = int((k > 0).sum())
    return dict(executable_trades=executable, executable_share=round(executable / len(d), 3) if len(d) else None,
                median_lot=round(float(np.median(k[k > 0])) * 0.01, 2) if executable else 0.0,
                net_usd_2y_unguarded=round(float(pnl.sum()), 2), net_usd_2y_with_closed_guards=round(eq, 2),
                shutdown_hit_on=str(shut_on) if shut_on else '', trades_lost_to_guards=skipped_guard)

def main():
    rows = []; mc = []
    for name in FILES:
        d = load(name); n = len(d)
        mean_R = float((d.net_usd / d.nominal_stop_risk_usd).mean()) if n else float('nan')
        R_per_year = mean_R * n / 2
        mc.append(dict(id=name, flag=FLAGS.get(name, ''), trades_2y=n, mean_R_base=round(mean_R, 4),
                       measured_R_per_year=round(R_per_year, 2), mc_assumed_R_per_year=MC_ASSUMED_R_PER_YEAR,
                       ratio_assumed_to_measured=(round(MC_ASSUMED_R_PER_YEAR / R_per_year, 1) if R_per_year > 0 else 'measured<=0')))
        for s, appr, cn, cr, pz, st in SCEN:
            r = run(d, cn, cr, pz, st)
            yrs = round(400 / (r['net_usd_2y_with_closed_guards'] / 2), 1) if r['net_usd_2y_with_closed_guards'] > 0 else None
            rows.append(dict(id=name, flag=FLAGS.get(name, ''), scenario=s, approved='APPROVED' if appr else 'NOT APPROVED',
                             trades_2y=n, mean_R_base=round(mean_R, 4), **r,
                             naive_years_to_400_if_sample_repeated=yrs))
    f = pd.DataFrame(rows); f.to_csv(HERE / 'feasibility_by_scenario.csv', index=False)
    m = pd.DataFrame(mc); m.to_csv(HERE / 'mc_assumption_vs_measured.csv', index=False)
    summ = f.groupby(['scenario', 'approved']).agg(
        implementations=('id', 'count'),
        with_positive_guarded_net=('net_usd_2y_with_closed_guards', lambda x: int((x > 0).sum())),
        sum_guarded_net_usd=('net_usd_2y_with_closed_guards', 'sum'),
        shutdowns=('shutdown_hit_on', lambda x: int((x != '').sum())),
        zero_executable=('executable_trades', lambda x: int((x == 0).sum()))).reset_index()
    summ.to_csv(HERE / 'scenario_summary.csv', index=False)
    print(summ.to_string(index=False)); print(); print(m.to_string(index=False))
    print(); print(f[f.net_usd_2y_with_closed_guards > 0][['id', 'flag', 'scenario', 'executable_trades', 'net_usd_2y_with_closed_guards', 'naive_years_to_400_if_sample_repeated']].to_string(index=False))

if __name__ == '__main__':
    main()
