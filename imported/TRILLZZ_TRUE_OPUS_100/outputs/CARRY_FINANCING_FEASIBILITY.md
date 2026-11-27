# Carry financing feasibility gate: FAILED

> **SUPERSEDED-v12:** SUPERSEDED (account-dollar figures only). This page's dollar figures (+$119/yr textbook carry, -$414 worst month, and other amounts scaled from equal-dollar % returns) applied equal-dollar returns to a fixed-lot book and are WRONG for a 0.01-lot account. Corrected fixed-lot figures (2000-2022, unstopped, NOT risk-compliant): theoretical +$75.04/yr; S1 +$24.58/yr; S3 -$66.09/yr; worst position -$511.79 (opened 30 Sep 2008, closed 31 Oct 2008). See CARRY_FINANCING_ERRATA_v2.md. The equal-dollar research % results, the gates and the classification S019 = RESEARCH ONLY are unchanged. Actual broker swaps remain UNKNOWN. Original bytes: outputs/archive_superseded_v12/.

Date: 2026-11-20. Model: claude-opus-5-5.

**Source:** official FundedNext pages only (fundednext.com, help.fundednext.com), read by a web-fetch helper on
2026-11-20. No login, account or download.

## 1. Do historical broker swap rates exist for EURUSD, GBPUSD, AUDUSD and NZDUSD?
**No.**
- No readable FundedNext page publishes a swap table, a swap calculation method, or any history of swap long/short
  values.
- No symbol or contract-specification page with swaps was found.
- The help centre says only that swaps are charged, count toward daily loss, and can be removed with a paid Swap-Free
  add-on.

Without historical swaps, **D (actual broker swap credits and charges) cannot be reconstructed for any research
period**. By the frozen rule, the financing gate F fails. Executable carry returns are therefore reported only under
labelled swap **scenarios**, never as fact.

## 2. Published specifications the owner asked us to verify
| Item | Owner's understanding | What readable official text says | Status |
|---|---|---|---|
| Stellar Lite forex leverage | 1:100 | "1:100" appears only for a generic "FundedNext Stellar Account" and the "6K Stellar 2-Step" (article 10804932, 11 May 2026). The leverage tables (article 8019669, 8 Sep 2026) are **images**. No readable sentence ties any leverage to Stellar Lite. The product page fundednext.com/stellar-lite returned 404 | **Not confirmed in readable text**; possibly in the image. Use 1:100 as provisional, with **1:30 as the conservative stress case** |
| $7 forex commission, per lot, per side? | $7 | "$7 per lot for forex" appears **only for Stellar Instant** (article 11641300): "Commissions are charged only at trade opening", "No commission is applied at trade closing". The Stellar challenge commission table (article 10701368) is an image; a new structure is "effective from 12/01/2026" (ambiguous date) | **Not confirmed for Lite.** If $7 per lot on open only applies, a 0.01 lot costs $0.07 per round trip, which equals our BASE assumption |
| Minimum lot, volume step | 0.01 / 0.01 | Not stated in readable text | Provisional assumption |
| Maximum lot | - | "There is no fixed maximum lot size" (article 11982225, names Stellar Lite) | Confirmed |
| Contract size | 100,000 | Forex contract size 100,000 (article 8020350, read 2026-11-20 in the v8 round) | Confirmed |
| Spread calculation | - | Not stated | Unknown; BASE/STRESS models remain assumptions |
| Swap calculation and triple swap | - | Forex triple swap on **Wednesday** (article 11982358, read 2026-11-20 in the v8 round). No method or rates | Triple-Wednesday convention confirmed; rates unknown |

## 3. What the diagnostic does instead (marked as proxies)
- **B / C proxy:** the gross policy-rate differential. It is not the forward discount and not the broker's swap.
- **Swap scenarios:**

  | Scenario | Definition |
  |---|---|
  | S0 | Broker pays exactly the differential (optimistic proxy) |
  | S1 | Differential minus a 1%/yr markup |
  | S2 | No positive credit, 0.5%/yr charge |
  | S3 | 0.5 pip per calendar night charge, the project's conservative model; triple Wednesday means 7 charges a week |

- **A positive policy-rate gap does not imply a positive broker swap.** In 2023-24 the theoretical financing of the
  carry side averaged only about 0.78%/yr per position (dev sample). That is smaller than plausible broker markups.

## 4. Margin (stress at 1:30)
The 4-leg carry basket at 0.01 lot per leg has about $3,463 notional (Dec 2024 prices).
- At 1:100, margin is $35 (0.7% of equity); at 1:30, $115 (2.3%).
- Margin is never the binding constraint. The notional ceiling and the stop-risk limits are.
