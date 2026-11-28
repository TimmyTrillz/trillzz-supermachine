# Reviewer binding ruling #7: runner alignment (applies to ALL EMOM implementations), 2026-11-28

Made before any real-data run, after reviewing Chat 4's `emom_blind/run.py` (27/27 synthetic tests, hash checks, a `--real-run-authorised` gate, primary and diagnostic windows kept separate). This ruling makes both implementations compute the same thing.

1. **Inverse-vol burn-in happens BEFORE the evaluation window.**
   - Sub-strategy daily returns start from the first month each sub-strategy has a valid signal, using macro data from the 2005 warm-up (the sealed "warm-up begins in 2005").
   - The 3-year equal-weight burn-in is counted from the first available sub-strategy return, so inverse-EWMA-vol weights (λ 0.94) are active from the first evaluation rebalance. That rebalance is at the end of December 2009, for January 2010 holdings.
   - A sub-strategy with no valid signal at t gets weight 0 at t. A sub-strategy that becomes active after the burn-in has its EWMA seeded from its own first squared daily return.
   - Positions are opened only at rebalances from end-December 2009 onward. Sub-strategy returns before that are used ONLY for the vol weights, never for P&L.
2. **"Five largest positive contributions"** = the five largest positive stressed net P&Ls of individual closed positions (one position = one currency for one monthly holding, including its costs and swaps), primary window only.
3. **Inputs for the counted run:**
   - FX leverage = 100 (FundedNext's published FX leverage, as in `VERIFIED_VS_ASSUMED_COSTS.csv`; margin cap $2,500);
   - swap export = `C:\Users\joshp\Downloads\TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119\TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119\OPUS_100\DATA_EXT\mt5_spec_20261126\TRILLZZ_OPUS100_spec_all_1795722238.csv`, expected SHA-256 `3ec94c194e31b4e32424928890670e03189527dc33a0bad126735a5137b8c453` (from that folder's SHA256.txt). The runner must abort if it differs.
4. **Harvey–Liu haircut Sharpe:** informational only. If not implemented, report the annualised Sharpe and the number of monthly observations, and the reviewer computes the haircut from the attempt register's trial count.
5. **Twins** stay as ruling #6, built from primary-window positions only.
