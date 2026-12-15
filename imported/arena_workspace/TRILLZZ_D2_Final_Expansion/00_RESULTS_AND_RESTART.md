# TRILLZZ D2 — strategy factory batch

## Outcome and exact counts

**Eight new, frozen, genuinely differentiated provisional screens executed:** D2-09 through D2-16. Seven were rejected and one was inconclusive; **zero advance to intensive qualification**. The cumulative D2 ledger now contains **16 screens: 12 rejects, 4 inconclusive, 0 preliminary passes, 0 robust passes, 0 account-qualified**. These are development screens, not full account-grade tests. Nine of the 25 D2 places remain unfilled: one frozen, implemented candidate is blocked on data, and eight remain unassigned. The 200-experiment ambition remains incomplete; earlier unreconciled project trials are not counted as these D2 screens.

## Complete new-candidate table

USD amounts at 0.01 AUDUSD lot. Source/event dates are **distinct clusters, not guaranteed independent observations**. Base/stress include modeled costs; DD is closed-equity drawdown only. `outputs/cumulative_d2_ledger.csv` contains all sixteen screens, including prior D2-02/03 caveats; each new candidate's event-level outcomes, monthly/annual, additional metrics and missingness appear in its `outputs/batch_0*/` directory.

| ID | Mechanism | Completed trades | Distinct source / event dates | Base net | Stress net | Base expectancy / trade | Base nominal R | Base closed DD | Decision |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 09 | US real-yield change | 175 | 96 | −72.15 | −100.04 | −0.412 | −0.130 | 83.03 | Reject; 1 censored, 1 missing entry |
| 10 | Corporate high-yield credit stress | 13 | 7 | +6.25 | +5.04 | +0.481 | +0.145 | 3.62 | **Inconclusive**, no advancement; incomplete history |
| 11 | Information diffusion after CPI/employment | 36 | 36 announcement days | −12.59 | −17.97 | −0.350 | −0.124 | 18.21 | Reject |
| 12 | Dealer futures inventory shock | 145 | 49 weekly source dates | −65.52 | −86.32 | −0.452 | −0.142 | 76.51 | Reject; 1 missing entry |
| 13 | Equity implied-minus-realized variance | 198 | 123 source dates | −126.34 | −153.48 | −0.638 | −0.195 | 131.28 | Reject; 1 censored, 1 missing entry |
| 14 | Treasury auction before macro announcement | 18 | 18 announcement days | −2.78 | −5.84 | −0.154 | −0.062 | 4.65 | Reject |
| 15 | Treasury auction demand shock proxy | 10 | 10 auction days | +0.09 | −1.61 | +0.009 | −0.030 | 2.84 | Reject under stress |
| 16 | Crude-import cost shock | 46 | 31 source dates | +2.71 | −17.67 | +0.059 | +0.013 | 10.06 | Reject under stress |

**D2-10 is not a winner.** Only seven source dates produced 13 trades, and 229 weekday feature lookups lacked coverage; all 13 trades occurred in 2024. The three strongest source dates contributed $8.18 versus the $6.25 total. Its daily block-bootstrap interval crosses zero. This screening observation falls well short of showing predictive edge, portfolio diversification or commercial value. Estimated $6.25 over the two-year display window is about **$0.26 per calendar month**, but most of 2023 lacks source coverage, so it is not a meaningful income estimate.

At the fixed 0.01-lot size, no screen establishes a practical path to the $400 Phase 1 and $200 Phase 2 targets. Increasing leverage or assuming the observed sample continues would not solve the evidence problem. No target-passing probability is reported.

## Batch testing and evidence boundaries

`factory.py` loads each necessary development input once per batch, catalogs dates, fields and missingness, checks the known mechanism/ID register and pretest-economic fields, verifies frozen specification/config hashes, runs the approved bid-OHLC engine, and writes base/stress trades and scorecards. Duplicate family/name checking and an allowed-handler list are mechanical aids; economic novelty was **manually assessed**, and complete earlier strategy history is unavailable. New hypotheses are not proven globally novel. Batch 01 ran five different mechanisms in a single execution; later auction and oil mechanisms were frozen and run as the additional sources became available. No observed loser was tuned or retested as a new variant.

Cost assumptions: base 1.5-pip synthetic spread, 0.1-pip adverse slippage per market fill, $0.07 commission; stress 3-pip spread, 0.2-pip adverse slippage, same commission. Base/stress each rerun the path. A simple fixed $0.24/$0.41 two-market-fill cost proxy is **not** actual observed spread or exact break-even: target fills and trigger paths change with spread. Gross-edge add-backs in the machine results are fixed-cost proxies, not verified gross trade returns. Actual spread, execution delay, news impact, margin, floating equity, provider rules and costs are unknown. Risk caps of $1,000 gross notional and $12.50 nominal stop risk are internal project limits, not FundedNext terms; stop gaps can exceed nominal risk.

Clusters are not independent just because their dates differ. The 22-day variance windows overlap; D2-11 has 36 announcement days across only 22 calendar months; D2-14 and D2-11 share 14 completed-trade dates. D2-09 and D2-13 share 62 completed-trade dates with potentially overlapping M15 intervals. Full new-candidate date/interval cross-table is `outputs/new_pair_overlap.csv`. All exposures use AUDUSD; combining them could violate the internal notional cap, and there has been no portfolio simulation. The event-cluster and five-business-day block-bootstrap intervals in results are descriptive, unadjusted for candidate selection; the total prior testing universe is unknown. They do not establish significance.

D2-09/D2-13 each have a censored path and a missing entry; D2-12 has a missing entry. D2-14's announcement dates are retrospective and D2-15's 13:30 ET result publication is an **assumption**, not verified per auction. Daily macro values are latest historical vintages. D2-12's CFTC release delay and D2-16's WTI release timing are unverified. D2-11 used the 08:30–09:00 ET observed reaction, not the actual announcement surprise; BLS dates were transcribed from official retrospective calendars and the broker/London offset is inferred. Candidate mechanisms can overlap economically even when technically distinct.

## Bounded D2-02 / D2-03 work

The D2-02 prior-day ALFRED finding is preserved in `data/alfred_selected_event_audit.csv`. The original selected stream included two entries whose latest chosen Treasury observations were missing from the previous-day archived snapshots. Subtracting those trades would not produce a valid corrected result.

`causal_rebuild.py` reconstructs the **complete** 2023–24 eligible day stream from each day's prior-day DGS2/DGS10 snapshots, using older eligible paired observations when necessary and never substituting absent data for non-signals. With already cached selected-event snapshots, it covers only **58 of 506 eligible days**; the other **448** remain missing. These 58 days were selected from the original strategy and are not a representative sample. A fresh ALFRED request returned HTTP 403; no attempt was made to bypass it. The script is restartable and, only when all 506 days are resolved, writes base and stress trade files from the rebuilt stream. Even then, a prior-day archive is not a verified exact upstream publication timestamp.

For D2-03, FRED identifies SP500 as a **daily close**, normally 4 p.m. Eastern with early holiday closures: https://fred.stlouisfed.org/series/SP500. That documents an observation-time convention, not the historical FRED ingestion time or vintage/revision availability. The original 4-calendar-day lag is a timing assumption, not proof of point-in-time availability. No D2-03 optimization was performed.

## Data-access incident

While checking official series descriptions, web results displayed **current 2026 S&P 500 price/index values** and some current market-rate metadata. Those snippets were incidental and not used in signals, decisions or trade calculations, but their exposure crossed the instruction to preserve post-2024 market data. No 2025–26 FX holdout files were opened or tested. Treat the information boundary as compromised for those displayed series; do not describe all post-2024 market information as unseen. No 2025–26 historical price series was intentionally downloaded for a backtest.

## Provenance, tests and reproducibility

Frozen specifications and their SHA-256 hashes are in `frozen_manifest.json`; trade-level CSVs, results, dataset catalog, pretest cost/opportunity estimates and overlap table are included. Official CFTC annual futures histories and official Treasury auction data were obtained for 2022–24; WTI data came from an EIA-derived public mirror pinned to a **2024-12-28** Git commit, so no later prices were in that download. Exact provenance and boundaries: `data/sources.md`, `data/cot_manifest.json`, `data/auctions_manifest.json`, `data/auction_demand_manifest.json`, `data/wti_manifest.json`, `engine/macro_data/provenance.json` and `SHA256SUMS`.

Ten factory tests and twelve original engine tests pass in the working environment, including causality, auction trailing-history, DST, duplicates and missing-signal checks. Tests do not establish profitability. The original execution engine is byte-identical to the prior D2 version.

**Licensing boundary:** the S&P 500 and ICE BofA OAS source CSVs used in the working environment are excluded from this downloadable ZIP because their FRED notes require prior permission to reproduce. To re-run all of batch 01 and all original engine tests, place lawfully obtained exact pre-2025 `SP500.csv` and `BAMLH0A0HYM2.csv` in `engine/macro_data/`; original hashes appear in the provenance manifest. The other included inputs and trade outputs are present. FRED now restricts ICE history to a rolling window, so obtaining the same 2023 data may require another licensed source. Previous delivered archives may contain these raw series; do not redistribute without permission.

```sh
# With lawfully supplied original two restricted inputs:
bash reproduce_all.sh

# The three independent source batches that do not require SP500 or ICE:
python factory.py --reproduce --batch candidates/batch_02.json --spec 02_FROZEN_AUCTION_BATCH.md --outdir outputs/batch_02
python factory.py --reproduce --batch candidates/batch_03.json --spec 03_FROZEN_AUCTION_DEMAND.md --outdir outputs/batch_03
python factory.py --reproduce --batch candidates/batch_04.json --spec 04_FROZEN_OIL.md --outdir outputs/batch_04
```

## Next executable queue

D2-17, a **separately frozen domestic dollar funding-stress** hypothesis, is implemented in the same factory: `05_FROZEN_NEXT_BATCH.md`, `candidates/batch_05_queued.json`, and `outputs/queue_state.json`. The following command runs preflight and will execute automatically when valid 2022–24 SOFR and DFF files are lawfully provided:

```sh
python factory.py --batch candidates/batch_05_queued.json --spec 05_FROZEN_NEXT_BATCH.md --outdir outputs/batch_05_queued
```

**It currently stops as BLOCKED**, because both FRED and NY Fed direct historical-data requests returned HTTP 403. It is not a completed screen. No alternate access-control bypass is authorized. Eight additional D2 places remain genuinely unassigned. The requested 25-screen batch and a currently executable *new-data-complete* next batch have not been achieved. The reusable queue is ready, but its required inputs are not. `python causal_rebuild.py --fetch` is also ready for a later lawful availability change; it stops on 403/429. No work continues after this report.
