"""Exact SHA-256 of every input the v14 results depend on (read-only)."""
import hashlib, csv, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; WS = HERE.parent
sys.path.insert(0, str(HERE / 'portfolio')); from shared_account_sim import SRC
inputs = ['trillzz_reconciliation_v13/snapshots/opus_batch6_20261120T2219Z/SNAPSHOT_MANIFEST.json',
          'trillzz_reconciliation_v13/snapshots/opus_batch6_20261120T2219Z/HANDOFF_TRILLZZ_TRUE_OPUS_BATCH6_S004_20261120.zip',
          'trillzz_reconciliation_v13/snapshots/opus_batch6_20261120T2219Z/outputs/STRATEGY_CATALOG.csv',
          'trillzz_reconciliation_v13/snapshots/opus_batch6_20261120T2219Z/outputs/TRIAL_LEDGER.csv',
          'trillzz_economic_audit/outputs/cumulative_ledger_with_d20.csv', 'trillzz_d2/prior_session_ledger.csv',
          'trillzz_reconciliation_v13/research/outputs/n7_results.json', 'trillzz_reconciliation_v13/research/outputs/n7_monthly_series.csv',
          'trillzz_reconciliation_v13/research/N7_VALUE_FROZEN.md']
inputs += [SRC[k].format(m=m) for k in SRC for m in ('base', 'stress')]
with open(HERE / 'INPUT_PROVENANCE.csv', 'w', newline='') as f:
    w = csv.writer(f); w.writerow(['path', 'sha256', 'bytes'])
    for p in inputs:
        b = (WS / p).read_bytes(); w.writerow([p, hashlib.sha256(b).hexdigest(), len(b)])
print(len(inputs), 'inputs hashed')
