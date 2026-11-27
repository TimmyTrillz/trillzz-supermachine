# Independent reviewer protocol

The reviewer (see `org/ROLES.md`) gives every candidate a written verdict: **PASS / FAIL / NOT-YET**, plus the evidence for it. The reviewer does not design strategies and has no stake in any of them. Agreement between chats is not evidence; only reproducible files are.

## A. Before a test runs (preregistration review)
Answer each line YES / NO with the file and line that shows it. Any NO means `CHANGES NEEDED`.

1. **New mechanism:** the idea is not on `DO_NOT_RETEST.csv`, and is not a closed mechanism with new settings (check `research/combined_attempt_register.csv`).
2. **Screen passed first:** trades per month, cost relative to the typical move, and minimum detectable edge, computed with `trillzz-idea-screen` / `trillzz-gate` before any returns are seen.
3. **Data never seen:** list every period and instrument the test uses. None may have been used for this mechanism or its parent idea in any workstream. 2025+ needs the owner's explicit yes, and the reviewer records which other tests have already touched it.
4. **Costs:** the numbers in `.claude/skills/trillzz-costs/SKILL.md`; stressed view included; no zero-spread bars.
5. **Risk:** `risk/RISK_POLICY.md` limits and sizing; `size_infeasible` trades are skipped, not forced.
6. **Kill line written in advance:** exact pass and fail numbers, including a random-direction (twin) test and a "still positive without the five biggest winners" check.
7. **Target link:** expected trades per month and the net $/trade needed for `TARGET.md`, so a pass also says whether it matters.
8. **Seal:** SHA-256 of the preregistration committed to Git **before** the run, so the commit time proves when it was sealed.

## B. After a test runs (result review)
1. The seal hash matches, and the run's commit comes after the seal commit.
2. **Reproduce the headline from the ledger:** trade count, net, per-year and per-instrument totals. Any mismatch is reported as a mismatch.
3. **Code check:** no lookahead (signals use completed bars only); fills on the correct bid/ask side at the next bar; costs applied to every fill; stops checked against the correct side; no dropped trades.
4. **Robustness:** t-stat of per-trade net, result without the top five winners, years positive, worst drawdown against the $300 limit, concentration in one instrument or period.
5. **Multiple testing:** how many attempts the register holds for this family, and whether the result survives that count.
6. **Verdict:**
   - `PASS`: every kill-line condition met and reproduced;
   - `FAIL`: any condition missed;
   - `NOT-YET`: evidence incomplete, with the exact missing file named.
   - Then append it to the audit report and the register.

## C. Standing rules
- Never upgrade a verdict because a result "looks close".
- Report every failed or negative result as prominently as a pass.
- Never approve trading, account purchases, spending or opening sealed data. Those are the owner's calls.
- If a role asks the reviewer to skip a step, refuse and tell the owner.
