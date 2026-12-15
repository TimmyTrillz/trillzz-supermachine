"""N7 reclassification: inference only on the frozen v13 N7 monthly series. No new returns, no re-tuning.
The frozen-rule label NOT_SUPPORTED is preserved as history; this adds what the data can and cannot establish."""
import json, math
from pathlib import Path
import pandas as pd
V13 = Path(__file__).resolve().parents[2] / 'trillzz_reconciliation_v13/research/outputs'
r = json.loads((V13 / 'n7_results.json').read_text()); s = pd.read_csv(V13 / 'n7_monthly_series.csv')
Phi = lambda z: 0.5 * (1 + math.erf(z / math.sqrt(2)))
out = {'frozen_label_preserved': r['decision'], 'source_sha_lock': r['lock']}
for k in ('gross', 'base'):
    m = r[k]['mean_month'] * 1200; se = m / r[k]['nw_t']; n = r[k]['n']
    sd_m = (se / 1200) * math.sqrt(n)            # NW-implied monthly sd
    out[k] = dict(mean_annual_pct=round(m, 2), nw_se_annual_pct=round(se, 3),
                  power_t3_at_true={f'{e}%/yr': round(Phi(e / se - 3.0), 3) for e in (1, 2, 3)},
                  power_t2_at_true={f'{e}%/yr': round(Phi(e / se - 1.96), 3) for e in (1, 2, 3)},
                  months_for_80pct_power_t3={f'{e}%/yr': int(math.ceil(((3.0 + 0.84) * sd_m / (e / 1200)) ** 2)) for e in (1, 2, 3)},
                  upper95_annual_pct=r[k]['ci95_annual_pct'][1], lower95_annual_pct=r[k]['ci95_annual_pct'][0])
out['classification'] = 'UNDERPOWERED_UNRESOLVED (gross); NEGATIVE_POINT_ESTIMATE_CONDITIONAL_ON_ASSUMED_FINANCING (net)'
out['establishes'] = ['gross premium above about +2.9%/yr is disfavoured at 95% (4 USD pairs, nominal 5y signal, 2004-2022)',
    'with the ASSUMED 0.5 pip/night financing markup, a net premium above about +1.0%/yr is disfavoured; the markup is unverified',
    'the point estimate is negative in both halves; no evidence FOR a value premium in this design']
out['does_not_establish'] = ['absence of a 1-3%/yr gross premium (power to detect it at t>=3 is at most a few percent)',
    'anything about real-exchange-rate (CPI-based) value or broad cross-sections', 'anything about net returns under real broker swaps']
Path(__file__).with_name('n7_reclassification.json').write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1))
