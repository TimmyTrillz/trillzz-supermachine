# Search B batch 14: ML filter for stock gap-day breakouts (pre-registered 2026-12-12, before training)
Event set: batch-9 core trades with g = 0.75, R = 15 (gap >= 0.75 ATR, first break of the 15-min range in the gap
direction), two exits: same-day close and 2-day hold. Features known at entry: |gap|/ATR, range/ATR, first-15-min volume /
20-day median, bars from range end to break, side, 5- and 20-day return in ATR units (signed by side), US500 cash-open
gap in ATR units signed by side (0 if missing), weekday, earnings-season flag (weeks 3-7 of a calendar quarter).
Label: trade R > 0. Models (fixed hyper-parameters): logistic regression (standardised features, C=1) and LightGBM
(200 trees, depth 3, lr 0.05, min_child 40). Training = US13 2015-2024 (seen data). Frozen models are applied once to
the out-of-universe V1 stocks 2015-2024 (batch-9 export). Variants: 2 models x 2 exits x threshold {p > 0.5, top third
of predicted p per year} = 8. Pass on V1: filtered mean R > unfiltered mean R AND filtered mean R > 0 under base and
stress costs, t >= 2 after BH q 0.10 over the 8, >= 6/10 years positive. Same $37.50 basis, $5k cap, costs as batch 9.
