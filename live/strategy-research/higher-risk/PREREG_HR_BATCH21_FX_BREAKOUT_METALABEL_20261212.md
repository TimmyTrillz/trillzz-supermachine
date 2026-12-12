# Search B batch 21: walk-forward ML meta-labelling of FX session breakouts (pre-registered 2026-12-12, before training)
Base events: batch-19 trades S1 (Asia range -> London) and S2 (London morning -> NY), w 1.0 (no width filter), stop "max",
time exit; FX8. Both lose about -0.07 R raw. Batch 4 predicted raw 4-h direction (accuracy ~51%); this batch predicts
instead WHICH breakouts pay, a different target (meta-labelling).
Features at entry: range/ATR, minutes from window start to break, ATR14/ATR100 (vol regime), side x prior-day return,
side x 5-day return (ATR units), distance from break level to prior-day high (long) / low (short) in ATR, weekday,
US event day (NFP/CPI/FOMC), pair id (one-hot), side.
Label: trade R > 0. Models: logistic (standardised, C 1) and LightGBM (200 trees, depth 3, lr 0.05, min_child 100).
Walk-forward: for each year Y in 2013-2024, train on all events before Y and predict Y. D = 2013-2017, V = 2018-2024.
Trade when p > 0.55, or when p is in the top 20% of predictions over the training years (threshold fixed per fold).
2 bases x 2 models x 2 thresholds = 8 variants. Selection as batch 8 (BH over D-passers, stress > 0, >= 4/7 V years).
