# C10-C22 repriced with Search A's shared FX cost model (shared/costs/fx_costs.py, source = fallback table)
Code: code/reprice_shared.py. Table: C10_C22_SHARED_COST_REPRICE.csv. Best-net V variant of each batch (C15 skipped:
limit-order fills are not representable in the shared model).
- Shared costs are 0.2-0.8 pip lower for intraday batches (C10-C17): best V mean R moves by +0.01..+0.02; all still negative.
- Multi-day batches (C18-C22) gain +0.02..+0.03 R mainly because the shared model charges NO overnight swap (lane
  engine charged 0.5 pip/night, 1.5 on Wednesday). No verdict changes: every batch failed on Holm-corrected V
  significance and/or a negative discovery period, not on a cost margin.
