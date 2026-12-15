# Carry and financing errata, v1 (2026-11-20)

> **SUPERSEDED-v12:** SUPERSEDED (account-dollar figures only). This page's dollar figures (+$119/yr textbook carry, -$414 worst month, and other amounts scaled from equal-dollar % returns) applied equal-dollar returns to a fixed-lot book and are WRONG for a 0.01-lot account. Corrected fixed-lot figures (2000-2022, unstopped, NOT risk-compliant): theoretical +$75.04/yr; S1 +$24.58/yr; S3 -$66.09/yr; worst position -$511.79 (opened 30 Sep 2008, closed 31 Oct 2008). See CARRY_FINANCING_ERRATA_v2.md. The equal-dollar research % results, the gates and the classification S019 = RESEARCH ONLY are unchanged. Actual broker swaps remain UNKNOWN. Original bytes: outputs/archive_superseded_v12/.

This errata corrects statements in the batch-5 files:
- CARRY_FINAL_VERDICT.md
- CARRY_RISK_AND_EXECUTION.md
- CARRY_FINANCING_FEASIBILITY.md
- CARRY_VISUAL_DASHBOARD.html
- UPDATED_FINAL_STATUS.md (batch-5 version, archived in outputs/archive_pre_v11/)

The originals are **preserved unchanged**. The S019 classification (**RESEARCH ONLY**) and every preregistered gate
result are **unchanged**.

| # | Original statement | Problem | Correction |
|---|---|---|---|
| E1 | "Worst month, Sep 2008: −11.9%" | Monthly rows are labelled by the observation (start) date. The row dated 2008-09-30 is the October holding month | Worst month = **October 2008** (30 Sep → 31 Oct 2008), −11.9% |
| E2 | "−$414 on the P1 book", "GFC −$529", "max drawdown −$929" | Percentage returns were scaled by the Dec-2024 notional ($3,463) | For a fixed 0.01 lot per leg at 2008 prices ($4,841 notional): Oct 2008 **−$524**, Aug 2008-Feb 2009 **−$1,003**, max drawdown **$1,029** (daily fixings) |
| E3 | "breaches all three [$50 daily / $150 overall / $400 firm] limits" (from a monthly loss) | A daily-limit breach needs intramonth equity observations | Daily noon fixings: **25 days** < −$50 (internal daily stop breached); **0 days** < −$200 (firm daily limit not shown breached at this resolution; a lower bound); cumulative −$150 reached 5 Sep 2008 and −$400 reached 6 Oct 2008 |
| E4 | "If $7 per lot on open only applies, a 0.01 lot costs $0.07 per round trip, equal to BASE" | FundedNext's official symbols-and-conditions page states commission is **"charged per side"**, $7 for Stellar Lite forex | If $7 is per standard lot per side, a 0.01 lot costs **$0.14 per round trip**: BASE ($0.07) understates by $0.07, about 0.7 pip. S1 proxy +2.20 → **+2.11%/yr**. The lot basis is not stated on the page; this is still to be confirmed (OFFICIAL_BROKER_EVIDENCE.md) |
| E5 | "Stellar Lite leverage NOT CONFIRMED in readable text" | A readable official page exists | The symbols-and-conditions page states **Stellar Lite forex 1:100**, challenge and funded phase. 1:30 is kept as a stress case |
| E6 | "S0→S3 … costs about $10 a month (adverse swap change)" | Wording implied an incremental markup | S3 **replaces** the theoretical credit with a flat charge; the $10/month is the lost credit plus the charge. Numbers unchanged |
| E7 | "Swaps … rates and method are not published" | Partly outdated | The official page states swaps are "calculated on the interest rate difference between the two currencies", triple swap on Wednesday for forex, overnight and weekend holding allowed. **Rates are still not published**, and the page notes triple-swap days "vary by instrument and platform" |

No double counting of interest was found (CARRY_ACCOUNTING_RECONCILIATION.md §3).
