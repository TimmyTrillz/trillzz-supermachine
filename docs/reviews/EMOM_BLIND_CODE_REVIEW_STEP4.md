# Reviewer: blind EMOM (Chat 4), code review step 4 (twins), 2026-11-28

Source: the code pasted by Chat 4 (`emom_blind/twins.py`, `test_twins.py`); 24/24 synthetic tests reported passing.

**Verdict: STEP 4 APPROVED. Ruling #6 implemented correctly.**
- Twins are built only from the actual opened slots: same entry date, instrument, 0.01 lot, entry mid and stop distance.
- Direction is randomised per slot (`Random(20261127)`). The stop is re-placed on the twin's own side (`mid − side × distance`) and checked on daily closes, with stop slippage charged once.
- Survivors exit at the scheduled `next_rebalance`. Stress costs (2× swaps, ruling #5 via EURUSD marks) apply.
- Over-$50 risk positions are kept and flagged. p = (1 + #{twin ≥ actual})/(N + 1). Reported: mean, sd, 5/25/50/75/95 percentiles, flagged share.
- Path consistency is proven by `test_flipped_twin_stops_on_its_own_side_on_a_different_day`.
- No defects found.

Next: step 5, a single runner with hash checks and a `--real-run-authorised` refusal gate; synthetic end-to-end test only.
