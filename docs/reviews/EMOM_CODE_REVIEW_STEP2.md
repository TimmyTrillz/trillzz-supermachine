# Reviewer: EMOM code review, step 2 (Chat 3), commit 5865287 on codex/bot3-emom

**Verdict: APPROVED for step 2.** The reviewer ran 7/7 tests (`python -m unittest discover -s emom/tests -t .`).
- Step-1 fixes verified in the code: quarterly available = quarter-start + 6 months − 1 day (Q3 → Dec 31); US/USD excluded from the cross-section (with a test); dead code removed; FRED month-start monthly test added.
- `aggregate_scores`: 756-trading-day equal-weight burn-in, then EWMA variance (λ 0.94) seeded with the burn-in mean square; weight ∝ 1/σ, normalised; Score_c = Σ weight × rank weight. Matches the sealed spec.
- **Carry-forward requirement for step 3:** at each month-end t, pass only sub-strategy daily returns up to t (causal). Add a test proving that weights at t are unchanged when returns after t are altered.

## Branch hygiene issue (not EMOM logic)
- Commit `97fe517` ("Add index preflight research and M01 reconciliation") is **Chat 1's** work, but it sits on `codex/bot3-emom`. Chat 1 and Chat 3 share the workspace `C:\Users\joshp\OneDrive\Documents\ChatGPT\bot`.
- It also commits raw Dukascopy `.bi5` files (`multiasset400/ndx-trend-vol-v1/data/daily_approximation/...`), against the no-raw-data rule.
- **Fix:**
  - Chat 1 works in its own git worktree and branch (`codex/bot1-indices`), as Chat 2 does;
  - a new commit removes the `.bi5` files from `codex/bot3-emom` (no history rewrite);
  - `.gitignore` gets `*.bi5`.
- The EMOM seal (df5ba78) predates 97fe517 and is unaffected.
