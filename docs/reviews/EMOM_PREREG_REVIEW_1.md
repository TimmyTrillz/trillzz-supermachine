# Reviewer: EMOM preregistration review #1 (2026-11-27)

Reviewed: the sealed text pasted by Chat 3, file `artifacts/emom-implementable-preregistration.md` (bot workspace), claimed SHA-256 `6D8A83C4321DF5703B12144DDD7540A73FDE7BBEB93C8DCA24441ABFB191C227`. Data pack: `data/emom` @ 8bc6a62, MANIFEST SHA-256 `a207c31c…` (59/59 verified by Chat 3 on the laptop after the line-ending fix 0422cfb).

**Verdict: CHANGES NEEDED (minor).** Re-seal and push to Git before the run.

## Checklist (docs/REVIEWER_PROTOCOL.md §A)
| # | Item | Result |
|---|---|---|
| 1 | New mechanism, not on DO_NOT_RETEST | YES |
| 2 | Screen and power before returns | YES (≈66% at Sharpe 0.57; 29% half-decay disclosed) |
| 3 | Data never seen for this mechanism | YES (overlap with CVM's FX price years disclosed; EMOM signal never run) |
| 4 | Costs from trillzz-costs, stressed | **PARTLY**: the costs skill gives spreads only for EURUSD, AUDUSD, GBPUSD, NZDUSD and USDJPY, and swaps only for 4 pairs. USDCAD and USDCHF spreads, and the swap source for SEK/NOK/CAD/CHF/JPY, are unspecified |
| 5 | Risk policy and size_infeasible | YES. Wording fix: on the $10k basis FundedNext's own limits are $9,200 floor / $400 daily, not $4,600 / $200 |
| 6 | Kill line written in advance | YES (cash benchmark, ≥10,000 twins, p ≤ 0.05, top-5 removal, limits) |
| 7 | Target link | **ADD**: report %/month on the $10k basis |
| 8 | Seal committed to Git before the run | **NO**: the hash is only in the local workspace. Push the sealed file to a supermachine branch so the commit time proves the sealing time |

## Required changes
1. **Ranking score:** define it exactly. Score_c = the aggregated trend-combo portfolio weight of currency c (the inverse-vol-weighted sum of the 120 sub-strategy rank weights, 2 indices × 60 lookbacks). Rank currencies by Score_c.
2. **Spreads:** USDCAD and USDCHF use 1.6 pips (the widest listed G10 value in the costs skill). SEK and NOK use 3× EURUSD as stated.
3. **Swaps:**
   - source = `OPUS_100/DATA_EXT/mt5_spec_20261126` (MetaQuotes-Demo spec export) for every pair, read-only;
   - if a pair is missing there, use −1.0 pip per night per side;
   - both cases at 1× and 2×, Wednesday ×3.
4. **After a stop-out:** no re-entry until the next month-end rebalance.
5. Correct the FundedNext limits on the $10k basis ($9,200 floor, $400 daily); report %/month on the $10k basis; re-seal; push the file to branch `codex/bot3-emom` on the supermachine remote; give the commit hash.
