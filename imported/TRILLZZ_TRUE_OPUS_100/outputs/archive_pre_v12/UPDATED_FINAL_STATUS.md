# Updated final status (after the carry accounting audit, referee correction and bid/ask data upgrade)

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; the user's `/status` row in MODEL_ID.md is still blank).

The previous version is in `outputs/archive_pre_v11/UPDATED_FINAL_STATUS_after_v10.md`.

## Decisions (unchanged classifications)
| Status | IDs |
|---|---|
| Eligible for funded execution or the final holdout | **none** |
| RESEARCH ONLY | S011, S019 |
| REJECTED | S001-S003, S005-S010, S012, S013, S017, S018. S008's original results are INVALID |
| BLOCKED_DATA | S004, S014, S015, S016 |

## This round
1. **Carry accounting:**
   - An independent re-implementation reproduces the S019 equal-dollar research decomposition (≤ 5 × 10⁻⁷ per month).
     No double counting was found.
   - The S3 scenario is correctly a full replacement of financing, not a markup.
   - Actual broker swaps remain **UNKNOWN**.
2. **Referee correction (confirmed exactly):** the batch-5 account dollars wrongly scaled equal-dollar % returns.
   Fixed 0.01-lot positions (2000-2022, unstopped, **not risk-compliant**):

   | Measure | Corrected value |
   |---|---|
   | Theoretical | **+$75.04/yr** |
   | S1 (1% markup + costs) | **+$24.58/yr** (+$21.32 with the official $7/side commission) |
   | S3 (0.5 pip/night swap) | **−$66.09/yr** |
   | Worst position | **−$511.79**, opened 30 Sep 2008, closed 31 Oct 2008 |
   | Notional above $5,000 | 13 months; maximum $5,282.50 |

   See CARRY_FINANCING_ERRATA_v2.md. A test now blocks equal-weight → fixed-lot scaling.
3. **Broker evidence:** the official FundedNext Symbols & Conditions page confirms:
   - Stellar Lite forex leverage **1:100** (challenge and funded);
   - commission **$7, charged per side** (lot basis unstated: about $0.14 per 0.01-lot round trip if per standard lot);
   - swaps based on the rate difference, triple on Wednesday;
   - overnight and weekend holding allowed.

   Still unconfirmed: swap rates, minimum lot and step, live spreads, and the owner's region and programme (US clients
   can use only Match-Trader). 1:30 is kept as a stress case.
4. **Bid/ask data:**
   - **Dukascopy:** not downloaded (its terms prohibit automated access).
   - **HistData:** a fixed sample of 52 monthly tick files (2018-2024; nothing after Nov 2024; 100.9 million ticks).
     Raw files are kept locally, unredistributed, with hashes.
   - **Time stamps:** HistData's stated "EST without DST" convention is empirically wrong; the stamps are New York local
     time. With that correction, all 32 overlapping pair-months reconcile with the project's candles at 0.1-0.5 pips,
     independently confirming the broker clock.
   - **Spreads:** observed spreads are at or below the BASE assumptions except in the rollover hour.
5. **Engine cost regression (frozen strategies, diagnostic):**
   - Gross total is +$9.66: essentially no edge before costs.
   - The commission basis ($0.07 vs $0.14) is the largest single cost uncertainty (−$660).
   - No classification changes.
6. **Next hypotheses:** three proposals (weekend-reopen liquidity reversal, intraday central-bank reactions, volatility
   management). None is registered. H1 is the most testable after fuller weekend data and a literature check.

## Standing constraints (unchanged)
- **Risk limits:** P0 ($1,000) is the baseline; P1 is research only. $12.50 / $25 / $50 / $150.
- **Data and trading:** 2025-26 untouched; no live trading, accounts, payments, credentials or risk-limit changes.
