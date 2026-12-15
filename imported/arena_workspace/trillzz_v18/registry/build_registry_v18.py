"""Consolidated registry v18 = v14 registry (unchanged rows) + V18-era rows (X1 gate, X3 replication, N7 reclass already in v14).
X3 is a REPLICATION of S009 (M10), not a new mechanism; it adds an execution, not a mechanism."""
import json
from pathlib import Path
import pandas as pd
R = Path(__file__).resolve().parent; WS = R.parents[1]
v14 = pd.read_csv(WS / 'trillzz_reconciliation_v14/registry/mechanism_registry.csv')
x3 = json.loads((R.parent / 'x3/X3_results.json').read_text())['results']
new = pd.DataFrame([
 dict(id='X1', lineage='V15-V18', name='Tokyo 9:55 JST fixing / gotobi USD demand (USDJPY), Stage 0 preflight', mechanism_id='M41', mechanism='Gotobi / Tokyo-fix importer USD demand',
      family_id='F24', family='Japanese settlement-day USD demand', executed='N', status='CLOSED_GATE_FAILED_COST', related_ids='', relation='',
      independently_validated='NO', note='Cost 2.29x the paper gross move at C14 (1.51x at C07); MDE passed; no returns computed', source='trillzz_x1_stage0/00_STAGE0_VERDICT.md'),
 dict(id='X3', lineage='V18', name='S009 Asia-Pacific leg, exact frozen spec, AUDUSD/NZDUSD 2010-2017 (HistData)', mechanism_id='M10', mechanism='Home currency weak in home hours',
      family_id='F06', family='Time-of-day market segmentation', executed='Y', status='REJECTED_NO_GROSS_PREDICTABILITY', related_ids='S009', relation='REPLICATION_OF',
      independently_validated='NO', trades=x3['ZERO']['trades'], base_net_usd=x3['BASE_C14']['total_usd'], stress_net_usd=x3['STRESS_C14']['total_usd'],
      note=f"gross {x3['ZERO']['total_usd']} ({x3['ZERO']['expectancy_pips']} pips/trade, t {x3['ZERO']['daily_nw_t']}); C07 {x3['BASE_C07']['total_usd']}; C14 {x3['BASE_C14']['total_usd']}; STRESS_C14 {x3['STRESS_C14']['total_usd']}; 0/8 years positive (C14); replication adds an execution, not a mechanism",
      source='trillzz_v18/x3/X3_results.json'),
])
reg = pd.concat([v14, new], ignore_index=True); reg.to_csv(R / 'mechanism_registry_v18.csv', index=False)
ex = reg[reg.executed.isin(['Y', 'DIAG'])]
counts = dict(executed_implementations=int(len(ex)), economically_distinct_narrow_mechanisms_executed=int(ex.mechanism_id.nunique()),
              economically_distinct_broad_families_executed=int(ex.family_id.nunique()), replications=['X3 (of S009)'],
              gate_closed_not_executed=['X1'], independently_validated_candidates=0,
              note='X3 raises executions by 1 but not mechanisms (M10 already counted via S009). Coverage still incomplete (S041, X01, 200-strategy catalogue missing).')
(R / 'discovery_counts_v18.json').write_text(json.dumps(counts, indent=1)); print(json.dumps(counts, indent=1))
