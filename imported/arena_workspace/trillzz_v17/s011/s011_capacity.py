"""S011 capacity at permitted size (NO validation, NO new data, NO re-tuning). Source: frozen v4 event ledger (dev 2023-24).
Every $ figure is the selection-biased development mean, an UPPER bound on what a fresh sample should be expected to show."""
import json, pandas as pd
from pathlib import Path
O = Path(r'C:/Users/joshp/Downloads/TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100/outputs')
d = pd.read_csv(O / 'S011_COMPLETE_EVENT_LEDGER.csv'); d['net_c14'] = d.net_usd - 0.07
years = 2.0; ev = d.fomc_statement_day.nunique()
risk001 = 0.10 * (d.stop_pips.max() + 1.2 + 0.1 + 0.3) + 0.14
leg = d.groupby('symbol').agg(net_c07=('net_usd', 'sum'), net_c14=('net_c14', 'sum'), mean_notional=('gross_notional_usd_0.01lot', 'mean'))
def scen(name, legs, approved):
    tot = float(leg.loc[legs, 'net_c14'].sum()); notl = float(leg.loc[legs, 'mean_notional'].sum())
    return dict(scenario=name, approved=approved, legs=legs, gross_notional_usd=round(notl, 0), lots_per_leg=0.01,
                dev_net_c14_2y=round(tot, 2), per_year_if_dev_mean_persisted=round(tot / years, 2),
                years_to_400_upper_bound=round(400 / (tot / years), 1) if tot > 0 else None, years_to_200_upper_bound=round(200 / (tot / years), 1) if tot > 0 else None)
out = dict(events=int(ev), events_per_year=ev / years, legs=len(d), max_stop_pips=float(d.stop_pips.max()),
           nominal_risk_per_0p01_leg_usd=round(risk001, 2), max_lots_per_leg_under_12p50=0.01 if 2 * risk001 > 12.5 else 0.02,
           per_symbol=leg.round(2).to_dict(orient='index'),
           scenarios=[scen('P0 best single leg (AUD)', ['AUDUSD'], True), scen('P0 alt single leg (NZD)', ['NZDUSD'], True),
                      scen('N2500 AUD+NZD', ['AUDUSD', 'NZDUSD'], False), scen('N5000 all four legs', ['AUDUSD', 'NZDUSD', 'EURUSD', 'GBPUSD'], False)],
           funded_news_rule_note='Opus audit: if FOMC is on the high-impact list, funded-stage 4-leg net falls from $127.11 to $25.94 (wins x0.4)',
           timing_conflicts=['entry 01:00 broker = inside the 00:00-02:00 settlement window', '4 same-direction USD legs = one-sided exposure rule', 'exit at the statement minute = funded news rule'],
           statistics='t 2.07 on daily P&L; Reality Check p 0.59 and SPA p 0.32 across 33 tried strategies (edge_test/)')
Path('s011/s011_capacity.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
