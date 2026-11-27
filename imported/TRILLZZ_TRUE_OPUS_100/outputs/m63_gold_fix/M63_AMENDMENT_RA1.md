# M63 amendment RA1: reopen with real FundedNext-level gold costs (the ONLY change)

Date: 2026-11-27. Model: claude-opus-5-5. Amends `M63_GOLD_FIX_PREREGISTRATION.md` (sealed 39422525, 2026-11-27T02:48Z).
Sealed in `M63_AMENDMENT_RA1_SEAL_SHA256.txt` before any number under RA1 is computed.

**Owner, in chat (verbatim):** "Yes, reopen M63 ... Write amendment M63-RA1: the ONLY change is the cost input
($0.35/oz round trip decides; $0.15 and $0.69 shown as sensitivity), justified by the owner's Stellar Lite $5k cost data;
everything else exactly as sealed in 39422525. Seal it, rerun the gate, and if it passes run M63's sealed replay ONCE
on 2015-2024".

## Disclosure
- **History:** M63 FAILED its gate on 2026-11-27 with S_req 0.168 vs 0.150. Of that, cost/RMS made up 0.090, from an
  assumed $0.69/oz round trip.
- **What is already known (gate-level, unconditional only):** the window RMS is $7.66/oz on N = 2,434 days, so at
  $0.35 the gate is expected to pass (S_req about 0.122). No return, no direction-conditioned number and no replay
  result has ever been computed for M63.
- **New input:**
  - two owner-supplied summaries of FundedNext gold costs (Stellar 2-Step and Stellar Lite $5k), not yet confirmed
    from FundedNext's own page;
  - they agree on about **$0.14-0.15/oz** all-in (raw spread + 0.0016-0.0018% commission per side) in liquid hours;
  - recorded in `trillzz-costs` on 2026-11-27.
- **Why $0.35 decides:** it is the cautious figure, above both summaries. It is about $0.15 plus $0.10 slippage per
  side, the same slippage as the original seal.
- Counted as a re-test of M63, not a new test number.

## The change (and nothing else)

| Item | Sealed 39422525 | RA1 |
|---|---|---|
| Round-trip cost per oz used for the **decision** (gate P1, sizing, replay W1-W6) | $0.69 | **$0.35** |
| Sensitivity, reported only | stress $0.94 | **$0.15**, **$0.69**, and stress $0.94 |

**Everything else is unchanged:**
- days, clock, run-up, direction (fade), entry 17:15 and exit 22:45 server;
- stop 3 x RMS(60 previous days), target 4R;
- FN25_RESEARCH sizing ($187.50 per trade, $25k) with its 3% daily and 7% overall stops, and stop-first intrabar;
- K = z(1 - 0.05/36) + 0.8416;
- pass rules P1-P3 and win rules W1-W6, including the random-twin seed 20261127.

**Also reported, not deciding:** S_req with the project-wide K at M = 127 (4.199), the count OPUS 1 uses. If the two
disagree, that is reported as a caveat.

**Owner-requested information, not deciding:** pass odds on a $5k Stellar Lite 2-Step (phase 1 +8%, phase 2 +4%, 4%
daily, 8% max loss static, min 2 trading days) at 1% risk per trade.
- Uses trillzz-challenge-math with the 2015-2024 per-trade annual Sharpe and trade frequency from the $0.35 replay.
- Shown next to the luck baseline at the same settings.

**Decision:**
- If the RA1 gate FAILS, M63 stays closed for good.
- If it PASSES, the sealed replay runs **once**.
- W1-W6 decide the verdict exactly as written in 39422525.
- Thresholds are not changed after any number is seen.
