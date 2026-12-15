"""v15 execution-cost reconciliation. READ-ONLY on every original ledger / trade file; writes only into this folder.

Official schedule (fundednext.com/general-rules/cfds/symbols-and-conditions, read 2026-11-21):
  Stellar Lite: "$7 on Forex and Oil"; "Commission charged per side, fixed by account model".
  The page does NOT state the lot basis. Primary reading (industry convention): $7 per standard lot per side
  => $0.07 per side and $0.14 per round trip at 0.01 lot.  This is the only account schedule applied here.
Historical assumption (Arena A1/D1/D2 engines and Opus BASE): $0.07 per ROUND TRIP at 0.01 lot.
Correction: commission is subtracted after the price path in every engine (it never moves a stop/target fill), so
the corrected net = original net - $0.07 x (completed 0.01-lot round trips).  The one path effect is the $12.50
nominal-stop-risk admission check, which includes commission in the Arena engine: trades with original nominal risk
in (12.43, 12.50] would be refused under the corrected fee; they are counted and removed.
"""
from pathlib import Path
import sys, json
import numpy as np, pandas as pd

HERE = Path(__file__).resolve().parent; WS = HERE.parent
EXTRA_RT = 0.07           # official $0.14 RT minus historical $0.07 RT, per 0.01 lot
sys.path.insert(0, str(WS / 'trillzz_reconciliation_v14' / 'portfolio'))
import shared_account_sim as SAS

def arena():
    led = pd.read_csv(WS / 'trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv').set_index('id')
    prior = pd.read_csv(WS / 'trillzz_d2/prior_session_ledger.csv')
    rows = []
    for k in SAS.SRC:
        out = dict(id=k)
        for m in ('base', 'stress'):
            d = pd.read_csv(WS / SAS.SRC[k].format(m=m)); c = d[d.status == 'completed']
            per_ticket_extra = EXTRA_RT * (2 if k == 'D2-20' else 1)          # D2-20: .07 charged per LEG (research20.py)
            if k == 'D2-20':
                g = c.groupby('date'); legs = g.size(); full = legs[legs == 2].index; c = c[c.date.isin(full)]
                n_tickets = len(full); orig = float(c.net_usd.sum()); boundary = 0
                corr = orig - per_ticket_extra * n_tickets
            else:
                boundary = int(((c.nominal_stop_risk_usd > 12.5 - EXTRA_RT) & (c.nominal_stop_risk_usd <= 12.5)).sum())
                keep = c[~((c.nominal_stop_risk_usd > 12.5 - EXTRA_RT) & (c.nominal_stop_risk_usd <= 12.5))]
                n_tickets = len(c); orig = float(c.net_usd.sum()); corr = float((keep.net_usd - EXTRA_RT).sum())
            out.update({f'{m}_trades': n_tickets, f'{m}_net_orig': round(orig, 2), f'{m}_net_corrected': round(corr, 2),
                        f'{m}_delta': round(corr - orig, 2), f'{m}_risk_boundary_refused': boundary})
        b, s = out['base_net_corrected'], out['stress_net_corrected']
        orig_dec = led.decision.get(k) if k in led.index else prior[prior.strategy == k].verdict.iloc[0]
        out['decision_orig'] = orig_dec
        out['sign_flip_base'] = (out['base_net_orig'] > 0) != (b > 0)
        out['decision_corrected'] = (orig_dec if str(orig_dec).startswith('INSUFFICIENT') else 'REJECT_DEV' if (b <= 0 or s <= 0) else orig_dec)  # D1 rule: <20 trades = INSUFFICIENT_EVENTS
        out['ci_not_recomputed'] = True
        rows.append(out)
    return pd.DataFrame(rows)

def opus():
    t = pd.read_csv(WS / 'trillzz_reconciliation_v13/snapshots/opus_batch6_20261120T2219Z/outputs/TRIAL_LEDGER.csv')
    x = t[t.config.str.startswith('EXEC_COST_REGRESSION@v11')]
    b = x[x.config == 'EXEC_COST_REGRESSION@v11: BASE (frozen assumption)'].set_index('strategy_id')
    c = x[x.config.str.contains('commission \\$7/lot PER SIDE', regex=True)].set_index('strategy_id')
    r = pd.DataFrame({'trades': b.trades_2023_24, 'base_net_orig_v11_frozen': pd.to_numeric(b.net_usd_total),
                      'base_net_comm014_v11': pd.to_numeric(c.net_usd_total)})
    r['delta'] = (r.base_net_comm014_v11 - r.base_net_orig_v11_frozen).round(2)
    r['delta_per_trade'] = (r.delta / r.trades).round(4)
    r['sign_flip'] = (r.base_net_orig_v11_frozen > 0) != (r.base_net_comm014_v11 > 0)
    r['source'] = 'existing Opus v11 EXEC_COST_REGRESSION rows (snapshot TRIAL_LEDGER sha b677aad0); not recomputed'
    return r.reset_index().rename(columns={'index': 'id'})

def shared_account():
    res = []
    for name, ids in SAS.SETS.items():
        for m in ('base', 'stress'):
            ev = pd.concat([SAS.load(k, m) for k in ids], ignore_index=True)
            ev['entry'] = pd.to_datetime(ev.entry); ev['exit'] = pd.to_datetime(ev.exit)
            extra = np.where(ev.id == 'D2-20', 2 * EXTRA_RT, EXTRA_RT)
            ref_o = SAS.simulate(ev, {k: i for i, k in enumerate(sorted(ids))})
            evc = ev.assign(pnl=ev.pnl - extra, risk=ev.risk + np.where(ev.id == 'D2-20', 0, EXTRA_RT))
            ref_c = SAS.simulate(evc, {k: i for i, k in enumerate(sorted(ids))})
            res.append(dict(set=name, costs=m, one_account_net_orig=ref_o['net'], one_account_net_corrected=ref_c['net'],
                            admitted_orig=sum(ref_o['admitted'].values()), admitted_corrected=sum(ref_c['admitted'].values()),
                            shutdown_orig=ref_o['shutdown'], shutdown_corrected=ref_c['shutdown']))
    return pd.DataFrame(res)

def n7():
    p = pd.read_csv(WS / 'trillzz_reconciliation_v13/research/outputs/n7_positions.csv', header=[0, 1], index_col=0)
    pos = p['position']; v13 = json.loads((WS / 'trillzz_reconciliation_v13/research/outputs/n7_results.json').read_text())
    S = pd.DataFrame({c: np.nan for c in pos.columns}, index=pos.index)      # price needed only for pip->return; use H.10 spot
    RAW = Path(r'C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/external_data/raw')
    for s in pos.columns:
        d = pd.read_csv(RAW / f'fred_{s}' / f'{s}.csv', parse_dates=['observation_date']); d[s] = pd.to_numeric(d[s], errors='coerce')
        d = d.dropna().set_index('observation_date')[s]; m = d.groupby(d.index.to_period('M')).last()
        S[s] = m.reindex(pd.PeriodIndex(pos.index, freq='M')).values
    dpos = pos.fillna(0).diff().abs().fillna(pos.fillna(0).abs())
    extra = (dpos * 0.7e-4 / S).mean(axis=1)               # +0.7 pip per unit position change (= +$0.07 per 0.01 RT)
    return dict(base_annual_pct_orig=v13['base']['annual_pct'], extra_cost_annual_pct=round(float(extra.mean()) * 1200, 4),
                base_annual_pct_corrected=round(v13['base']['annual_pct'] - float(extra.mean()) * 1200, 3),
                note='turnover only ~4 position changes/yr; financing markup dominates; classification unchanged (UNDERPOWERED_UNRESOLVED)')

def x1():
    r = json.loads((WS / 'trillzz_x1_stage0/outputs/stage0_results.json').read_text())['cost_by_era']['2016']
    mid = r['median_mid']; pv = 10.0 / mid; s50 = r['median_spread_5m_before']; s55 = r['median_spread_at_fix_pips']
    q = pd.read_csv(WS / 'trillzz_x1_stage0/outputs/stage0_fixing_day_quality.csv'); s60 = float(q[(q.month // 100 == 2016) & q.complete].s60.median())
    fills = [('09:50 JST', 'BUY 0.01 at ask', 0.01, 0.5 * s50), ('09:55 JST (fix)', 'SELL 0.02 at bid (close long + open short)', 0.02, 2 * 0.5 * s55),
             ('10:00 JST', 'BUY 0.01 at ask (close short)', 0.01, 0.5 * s60)]
    rows = []
    for t, act, lots, half in fills:
        sides = round(lots / 0.01); comm_usd = 0.07 * sides
        rows.append(dict(time=t, action=act, lots=lots, lot_sides_0p01=sides, half_spread_cost_pips=round(half, 3), slippage_pips=round(0.1 * sides, 2),
                         commission_usd=round(comm_usd, 2), commission_pips=round(comm_usd / pv, 3),
                         total_pips=round(half + 0.1 * sides + comm_usd / pv, 3)))
    f = pd.DataFrame(rows)
    tot = f[['half_spread_cost_pips', 'slippage_pips', 'commission_usd', 'commission_pips', 'total_pips']].sum().round(3).to_dict()
    gross = 1.8 * mid / 100
    summ = dict(mid=mid, pip_definition='1 pip = 0.01 JPY', notional_0p01='1,000 USD', usd_per_pip_0p01=round(pv, 4),
                round_trips=2, totals=tot, paper_gross_pips=round(gross, 3), ratio_official_per_side=round(tot['total_pips'] / gross, 2),
                ratio_if_old_arena_0p07_per_RT=round((tot['total_pips'] - tot['commission_pips'] / 2) / gross, 2),
                gate='cost <= 0.5 x gross', verdict_unchanged='FAIL under either commission reading')
    return f, summ

def main():
    a = arena(); o = opus(); s = shared_account(); n = n7(); xf, xs = x1()
    a.to_csv(HERE / 'corrected_arena_results.csv', index=False); o.to_csv(HERE / 'corrected_opus_results_from_v11.csv', index=False)
    s.to_csv(HERE / 'corrected_shared_account.csv', index=False); xf.to_csv(HERE / 'x1_fill_audit.csv', index=False)
    (HERE / 'corrected_summary.json').write_text(json.dumps(dict(extra_per_round_trip_usd=EXTRA_RT, n7=n, x1=xs), indent=1))
    pd.set_option('display.width', 250)
    print(a[['id', 'base_trades', 'base_net_orig', 'base_net_corrected', 'stress_net_orig', 'stress_net_corrected', 'base_risk_boundary_refused', 'decision_orig', 'decision_corrected', 'sign_flip_base']].to_string(index=False))
    print(o.to_string(index=False)); print(s.to_string(index=False)); print(json.dumps(n)); print(xf.to_string(index=False)); print(json.dumps(xs, indent=1))

if __name__ == '__main__':
    main()
