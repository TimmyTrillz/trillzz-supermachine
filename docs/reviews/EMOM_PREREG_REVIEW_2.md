# Reviewer: EMOM preregistration review #2 (final), 2026-11-27

**Verdict: APPROVED** (docs/REVIEWER_PROTOCOL.md §A, all items YES).

- Sealed file: `artifacts/emom-implementable-preregistration.md` on branch `codex/bot3-emom`, commit `df5ba78e67f39a1bd7b341d602977e57a018d800` (2026-11-27T22:58:26Z).
- Reviewer re-hash of the stored bytes: SHA-256 `ABE369B3B77988528385F89C0BC05C99BF118258A920E3BD3E6FDA41036D8747`, which matches Chat 3's reported seal (LF line endings).
- Data pack: `data/emom` @ 8bc6a62, MANIFEST SHA-256 `a207c31c…8b56a6`; 59/59 series verified by Chat 3 on the laptop.
- All five review #1 changes are present: Score_c definition, USDCAD/USDCHF 1.6-pip spreads, swap source and fallback, no re-entry after a stop, FundedNext $10k limits, and %/month reporting.

## Binding reviewer rulings (made before any returns; they clarify, not change, the sealed text)
1. **"Stressed net return"** (§9) means the stress cost case: 2× swaps (Wednesday ×3), 1.0-pip stop slippage, SEK/NOK spreads at 3× EURUSD, C14 commission. The 1× swap case is reported for information only.
2. **The random-direction twins** use the same stress cost case as the decision.
3. **Run once.** The builder pushes code, the full trade ledger, the twin distribution and the results to `codex/bot3-emom` in a commit AFTER df5ba78. The reviewer then reproduces the headline from the ledger (§B) before any verdict counts.
4. **The 2023–2024 diagnostic** is computed in the same run, reported separately, and cannot change the verdict.

## Still required before the run
- **The owner's explicit yes** to run this single test (OWNER-YES in org/QUEUE.md).
