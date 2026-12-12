# Stock gap continuation: closed, not validated (Search B, 2026-12-12 13:45 UTC)
Status: CLOSED / UNFINISHED under the owner's forex-only rule (13:41 UTC). The frozen unseen-stock (V1) test was not run.
The V1 export was stopped. No V1 price was loaded into the cloud. The 2025-26 holdout stays sealed.

Evidence at closure (US13, 2015-2024: the selection set, which can't qualify a rule):
- The batch-8 "near-miss" (+0.08..+0.20 R) was inflated by a bug that skipped every Monday and post-holiday open
  (B9_MONDAY_ROOT_CAUSE_20261212.md).
- After the fix, the best variant (g1.0 R30, same-day close) gives:
  - base costs: +0.078 R, n 435, t 2.2
  - stress costs: +0.02 R
  - realistic open costs: +0.006 R
  - one bar late: +0.054 R
  - without the top 5% of trades: negative
  - 2-day-hold variants: about 0 or negative
- Thread C reproduced it independently from the prereg text (common trades R correlation 0.92) and found nothing that
  validates.
- Batch 14's ML filter was trained on US13 and frozen (refit after the bug fix). It was never applied to unseen data.

Verdict: no evidence of a tradable edge after realistic costs. Not a deployment candidate.
Every variant tested (16 GC plus 8 ML, untested) is logged in higher-risk/results/ and higher-risk/out ledgers.
Reopening needs owner approval for stocks plus the V1 test exactly as pre-registered (prereg 9 + amendments 1-3).
