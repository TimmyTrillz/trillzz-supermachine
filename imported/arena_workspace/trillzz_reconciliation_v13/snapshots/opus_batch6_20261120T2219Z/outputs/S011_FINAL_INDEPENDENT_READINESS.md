# S011 final independent readiness

Date: 2026-11-20. Model: claude-opus-5-5 (system-stated; the `/status` row in MODEL_ID.md is still empty).
Scope: the frozen S011 primary only. Batch 3 was not started.

# VERDICT: **RESEARCH ONLY**

S011 is **not rejected**. The hypothesis has real, literature-consistent support in the development data. But it is
**not eligible for independent holdout as a candidate strategy**, for four independent reasons, each sufficient alone:

1. **It breaches the historical internal $1,000 aggregate gross-notional ceiling on all 16 event days at the
   minimum 0.01 lot** ($3,488-$3,722). EURUSD and GBPUSD each exceed it alone. The proposed 0.04-lot sizing also
   breaches the $12.50 per-trade risk budget on 64/64 trades. Neither constraint was relaxed, so the frozen
   specification cannot be deployed under them.
2. **The statistical evidence is insufficient.**
   - Day-level p = 0.043 against a multiple-testing threshold of 0.0014 (36 configurations).
   - The sign test is not significant (p = 0.105), and the study is under-powered (MDE about $10.7 per day vs $7.9
     observed).
3. **The 2024 validation rests on two confounded days.** Without 2024-06-12 (CPI at 08:30 ET in the window; the
   08:30 bar alone moved EURUSD +49 pips) and 2024-11-07 (post-election), 2024 nets $6.11 over 6 days.
4. **It conflicts with FundedNext Stellar Lite in the funded stage.** It enters inside the 00:00-02:00 server
   settlement window, holds four same-direction USD positions (one-sided-betting definition), and exits at the FOMC
   statement minute (40% news-profit rule, if FOMC is listed). Avoiding these needs a different, untested strategy.

"Research only" means: keep the hypothesis, its frozen code and evidence as a documented research result. If anyone
wants to pursue it, register a **new, constraint-compliant specification** (for example a single-pair
notional-compliant version, with entry after 02:00 server time and exit at least 5 minutes before the statement)
**before** looking at any further data. Then test that new specification on the independent holdout, where it would
have no development evidence of its own. S011 itself must not be re-tuned.

## What was actually verified in this audit
| # | Requirement | Verified? | Evidence |
|---|---|---|---|
| 1 | Freeze S011 signal generation, parameters, prior results | **Yes** | `outputs/s011_audit/frozen_inputs/FROZEN_SHA256.txt`. The audit script asserts the signal hash `205fcdf3...` before computing. TOP_FIVE_FROZEN.json, batch-2 results, ledgers and source files are unchanged (checkpoint below) |
| 2 | Event-by-event ledger | **Yes** | S011_COMPLETE_EVENT_LEDGER.csv: 64 rows (16 days x 4 pairs) with broker/UTC/NY entry and exit, gross and net per currency and day, spread, slippage, commission, swap (0; no rollover crossed), gap treatment (none touched a hole), notional, stop risk, combined floating drawdown, simultaneous exposure. Cost bridge: gross $140.76 - spread $8.50 - slippage $0.67 - commission $4.48 = net **$127.11**, the frozen figure to the cent |
| 3 | FOMC dates vs the official Fed calendar; publicly known beforehand | **Yes** | All 16 match the Fed calendar page and the Fed's own schedule press releases: **2023 schedule published 2022-06-24** (monetary20220624a), **2024 schedule published 2023-06-23** (monetary20230623a). Every event was public 7-19 months before the trade. The Fed labels dates "tentative"; none changed |
| 4 | Mueller-Tahbaz-Salehi-Vedolin reconciliation | **Yes (from DP 54 full text)** | S011_STATISTICAL_AUDIT.md section 6: six explicit differences (entry 2h later, spot-only, equal lots, 4 of 9 currencies, retail bid + spread, no post-announcement leg) |
| 5 | Correct outage handling | **Yes** | Engine v3: no pre-gap fills; first-available-price or conservative close; 23/23 tests. The v2 gap exits had flattered other strategies by $59.75 in total. **S011 unaffected** (identical to the cent) |
| 6 | Frozen-parameter sensitivity set | **Yes** | S011_ROBUSTNESS_RESULTS.csv: standard; doubled spreads and slippage; STRESS; conservative gap; 16 leave-one-out; leave-two-out (all 120 pairs positive, worst +$55.61); 06-12 excluded; 11-07 excluded; both; doubled + both (+$47.96); one-account combined. Net stays positive in all; day-t falls to 1.27-1.48 in the stricter rows |
| 7 | Inference on independent event days | **Yes** | t 2.22 (df 15), p 0.043; sign p 0.105; Wilcoxon p 0.037 (one-sided); bootstrap CI [$1.45, $14.99] per day |
| 8 | $1,000 notional ceiling and $12.50 risk budget | **Yes: breached** | See reason 1 |
| 9 | FundedNext Stellar Lite reconciliation | **Partly** | Official help pages read (URLs and modification dates in S011_FUNDED_ACCOUNT_FEASIBILITY.md). **Not verified:** whether FOMC is on FundedNext's high-impact list (it is an image); the exact server DST convention; the risk-limit article 14702245 |
| 10 | 2025-2026 holdout unopened | **Yes** | No 2025+ prices exist in DATA/ (loader raises on them) or were sought. The only 2025-dated item seen was the "January 28-29, 2025" line inside the Fed's June 2023 schedule press release (a calendar date, not price data) |

## Facts that remain unverified
- **Broker timezone** (EU-DST UTC+2/+3): strongly supported by FOMC and payroll timing, but there is no broker document.
- **Costs:** assumed, not a broker schedule. Swap is zero only because no S011 trade crosses rollover.
- **FundedNext's** news list and server DST convention.
- **External context:** the CPI release on 2024-06-12, the election date and the 2024 cut dates are general
  knowledge, not sourced in this session. The price data does show the 08:30 ET CPI-time spike on 2024-06-12.

## Status of earlier documents
TOP_FIVE_FROZEN.json still lists S011 as the batch-2 pre-registered CANDIDATE. That record is deliberately left
unchanged as frozen history. **This readiness verdict supersedes it for eligibility:** S011 should not be submitted
to the referee as a deployable candidate. If the referee runs it, it is as a pure hypothesis test, with the
constraint breaches above disclosed. BATCH2_FINAL_VERDICT.md's 0.04-lot feasibility suggestion is withdrawn (it
ignored the internal constraints).
