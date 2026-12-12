# TB04 Independent Replay | 12 December 2026
Decision HOLD. Synthetic code audit only. No new historical trials, no sealed samples opened, no demo. All strategy metrics unknown including profit factor, trade count, cash, worst daily and total equity losses, pass, breach, unresolved, time to funding and reward, and receipt within 14 calendar days. Zero historical starts. No odds or confidence intervals inferred.
Pinned https://github.com/TimmyTrillz/trillzz-supermachine/tree/b1ec740113b919eabf49dfcb2840fd303c107040/live
Inspected STATUS.md, memory notes, shared simulator v2, tests, near-miss CSV header and TB01 register. Source copies archived locally with terminal newline normalised. Reproduce from extracted folder with python test_challenge_sim.py then python probes.py. python -m unittest test_challenge_sim discovers zero. Environment in suite.txt. Synthetic January 2024 dates only, current model conventions. Five diagnostic cases, no tuning.
1. First funded entry Jan 11, payout Jan 15 instead of eligibility Jan 25 under simulator ten weekday convention. Anchor to first funded trade.
2. Jan 1 winner and no later events gives no payout by Jan 29. Schedule eligibility independently of trades. Never assume request or receipt.
3. One intraday -9R adverse excursion at $25 with positive close evades MAE check, maxdd zero. Require server equity paths or unknown.
4. Two trades opened same date and closed on two dates pass. Verify minimum-day definition before changing.
5. Later reward stored as amount only. Keep dates for eligibility, request, approval and receipt. Count from challenge start.
Rules checked https://help.fundednext.com/en/articles/10701585 and https://help.fundednext.com/en/articles/8019803 . Actual checkout unconfirmed.
## Dispatch
TB00 Decisions — version register, quarantine old odds. Require hashes and a dated status per lane. No live actions.
TB01 QS10 Recovery — continue existing blocked row. Recover strict evidence ZIP, verify source boundary and both ledgers. Keep reserved dates sealed.
TB02 New Hypotheses — Search B document Monday counts and pre/post ledger diff before locked unseen test. Search C separate new mechanism, check overlap and freeze before testing. M36 and Monday fix reported only. M80 rejection logged.
TB03 Execution and Rules — Search A fix clock and equity, document day rules. Search D owns portfolio only, price any inactivity workaround explicitly and compare with no workaround. No automatic exemption.
TB04 Independent Replay — rerun probes against revised pinned SHA, reconcile raw paths and matched starts under old/new versions before publishing probabilities. Preserve rejected and abandoned rows.
