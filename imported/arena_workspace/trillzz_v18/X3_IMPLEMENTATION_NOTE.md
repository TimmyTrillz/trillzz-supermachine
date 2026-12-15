# X3 implementation note (written before any 2010–2017 return was computed)

The frozen spec (`X3_FROZEN_SPEC.md`, sha c44cb16e…) is unchanged. These are the registered interface items, established by the parity tests in `x3/X3_parity.json`:

1. **Non-overlap acceptance:** the original S009 pipeline (`run_batch.py`) ran `engine.accept_non_overlapping(data, signals, BASE)` before simulating. X3 does the same, then re-simulates the accepted signals with `engine_v4` under every cost model.
   - Parity: the X3 path reproduces all 1,036 Opus S009 AUD/NZD signals exactly after this step.
   - Without the step there is one extra signal (AUDUSD 2023-12-26).
2. **Evaluation window:** `common.EVAL_START` = 2010-02-01, as stated in the spec.
3. **Data interface:**
   - HistData ticks are converted from New York local time (verified for all 16 pair-years by `outputs/clock_pooled_verdict.json`) to `Europe/Athens` (the EU-DST broker clock), then to M15 bid bars with `spread_points` = 0.
   - Parity against the MT5 development bars on 16 overlapping months: best lag is 0 in every month; the median absolute close difference is 0.2 pips.
4. **Engine:** `engine_v4` reproduces the v1 entries on all 1,036 trades. Only 3 trades differ in P&L, all from v4's documented clock-exit fix.
5. **Year classes for sensitivity:**
   - SYNTHETIC-SPREAD years 2010–2014 (at least one fixed-spread month);
   - FLOATING years 2015–2017.

   HistData spreads are never used as execution cost. Costs always come from the cost models.
6. **Extra sensitivity:** an OBSERVED_SPREAD_C14 cost model for the floating years only. It uses the per-pair median HistData spread at broker hour 09, when the SELL is closed at the ask, with no rollover multiplier. It is labelled third-party, not FundedNext.
