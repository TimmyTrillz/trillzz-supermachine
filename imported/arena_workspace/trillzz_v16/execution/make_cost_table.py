"""Per-symbol execution-cost and P0 sizing table under both commission scenarios (no market data used)."""
import sys, csv, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import execspec as E

PRICES = {'AUDUSD': 0.66, 'NZDUSD': 0.60, 'EURUSD': 1.08, 'GBPUSD': 1.27, 'USDJPY': 150.0}   # illustrative 2023-24 levels
rows = []
for sym, px in PRICES.items():
    for sess, hr in [('London', 9), ('Asia', 2), ('Rollover', 21)]:
        for sc in ('C07', 'C14'):
            c = E.round_trip_cost(sym, px, 0.01, hr, sc)
            p90 = E.round_trip_cost(sym, px, 0.01, hr, sc, spread_mode='p90')
            rows.append(dict(symbol=sym, illustrative_price=px, session=sess, commission_scenario=sc, lots=0.01,
                             notional_usd=round(E.notional_usd(sym, px, 0.01), 2), usd_per_pip=round(c['usd_per_pip'], 4),
                             spread_median_pips=c['spread_pips'], rt_cost_median_pips=round(c['total_pips'], 2), rt_cost_median_usd=round(c['total_usd'], 4),
                             rt_cost_p90_pips=round(p90['total_pips'], 2),
                             p0_max_lots_stop20=E.max_lots(sym, px, 20, hr, scenario=sc), p0_max_lots_stop60=E.max_lots(sym, px, 60, hr, scenario=sc),
                             p0_max_lots_stop110=E.max_lots(sym, px, 110, hr, scenario=sc),
                             spread_status=E.EVIDENCE['spreads_4pairs' if sym != 'USDJPY' else 'spread_usdjpy'][0]))
out = Path(__file__).resolve().parent / 'cost_table.csv'
with open(out, 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
(out.parent / 'evidence_status.json').write_text(json.dumps(E.EVIDENCE, indent=1))
for r in rows:
    if r['session'] == 'London':
        print(r['symbol'], r['commission_scenario'], 'notional', r['notional_usd'], 'pip$', r['usd_per_pip'], 'RT pips', r['rt_cost_median_pips'], 'p90', r['rt_cost_p90_pips'],
              'P0 lots@20/60/110', r['p0_max_lots_stop20'], r['p0_max_lots_stop60'], r['p0_max_lots_stop110'])
