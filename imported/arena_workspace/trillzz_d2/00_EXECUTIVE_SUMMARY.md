# TRILLZZ D2 — partial batch, actual development screens

**Date:** 20 November 2026  
**Status:** D2 is **not complete**. No deployable trading strategy and no account-level profitability claim.

## Programme accounting

- **200 planned slots:** 8 batches × 25; see `programme_200_slots.csv`. A slot is not itself a hypothesis or an executed test.
- **D2:** 5 frozen strategies run on genuine 2023–24 historical observations. Four screens produced complete paths; one had a censored position. Five further research directions are marked blocked, and the remaining 15 D2 slots are unassigned. No results are invented for these slots.
- **Completed tests that satisfy the requested full standard:** 0. In particular, macro data are current-vintage rather than verified point-in-time, actual broker bid/ask and commissions are unknown, and floating-equity drawdown and provider compliance are not reliably established. The five are **provisional discovery screens**, not completed account-grade backtests.
- **Candidates qualified for final holdout or full funded-account Monte Carlo:** 0. Those simulations would give false precision without a defensible edge and path data.
- The earlier A1/D1 experiments are retained in `prior_session_ledger.csv`; they are not silently counted as the D2 programme's 25. The historical 108-row ledger is not available as a standalone file here. The prior transfer described 108 rows versus a status report that said 99; the total universe of earlier variants is unknown.

## Actual results, fixed 0.01 lot

| ID | Mechanism | Base trades | Base net | Stress net | Average trades/month | Frozen verdict |
|---|---|---:|---:|---:|---:|---|
| D2-01 | US two-year yield change | 199 | −$118.83 | −$146.29 | 8.29 | Reject development |
| D2-02 | US yield-curve steepening | 57 | +$33.67 | +$20.14 | 2.38 | Inconclusive; **one censored trade** |
| D2-03 | US equity selloff / AUDUSD | 42 | +$15.62 | +$11.18 | 1.75 | Inconclusive |
| D2-04 | Implied-volatility term structure | 1 | +$2.83 | +$2.83 | 0.04 | Inconclusive |
| D2-05 | US inflation-breakeven increase | 9 | +$0.70 | −$0.90 | 0.38 | Reject under stress gate |

Profit and loss are simulated, not realized. Base assumptions: 1.5-pip static spread, 0.1-pip adverse slippage per market fill and $0.07 commission per round trip; stress: 3-pip spread, 0.2-pip slippage and same commission. Data are bid-only candles, with ask synthetically reconstructed. The single D2-04 target trade has the same reported result in both scenarios because the target is set relative to each scenario's entry; this is not evidence costs don't matter.

### Economic relevance and serious-candidate diagnostics

- D2-02's reported base gain averages about **$1.40 per calendar month** across 24 months, before considering the censored outcome. 2023 and 2024 reported +$18.39 and +$15.28 respectively. Its descriptive five-day-block-bootstrap confidence interval for daily P&L crosses zero: **−$0.0032 to +$0.1425**. Fifty-seven trades reuse only **33 macro-observation dates**, so they are not 57 independent macro shocks. The top three observation dates contributed **$22.50** of its reported $33.67. An open 2 July 2024 trade was censored when an M15 bar was missing; its outcome is unknown and omitted. Do not interpret the positive P&L as full-period profitability or select larger lot sizes to rescue it.
- D2-03 averages about **$0.65 per calendar month**. Forty-two trades reuse only **22 macro-observation dates**. Its three largest macro dates produced +$16.90 against total net of +$15.62; that is a concentration warning, not a justified exclusion of those days. Its five-day-block-bootstrap daily interval **−$0.0284 to +$0.0940** also crosses zero. Two of its three largest observation dates coincide with D2-02's; no portfolio diversification has been shown.
- Positive numbers are not statistically adjusted for selecting among D2 and prior projects, and there is no genuine independent 2024 validation: the wider team already examined that year. D2-02 and D2-03 remain **INCONCLUSIVE**, not candidates for EA deployment or final holdout.
- Monthly and yearly results, expectancy, average gains/losses, losing streaks, nominal risk and closed-equity drawdown are in `candidate_scorecards.csv`, `monthly_returns.csv` and `results.json`. Open/floating drawdown is **unknown**, not zero. The fixed-path additional-cost headroom is only a rough proxy: changing costs can change stop/target execution, so it is not a reliable breakeven-spread calculation.

## Data source and causal safeguards

AUDUSD M15 bid data were uploaded by the user in three parts. Their reconstructed hash matches the supplied inventory, but original provider, actual broker, timezone and execution characteristics remain unverified. The data span late 2022 through 2024-12-31; 2022 is warm-up. Gaps remain in the series.

New development inputs came from FRED's 2022–24 dated CSV endpoints for DGS2, DGS10, SP500, VIXCLS, VXVCLS and T10YIE. The script also acquired BAMLH0A0HYM2, but that series is **not used in any tested signal**. Each downloaded, reserialized CSV has a source URL, retrieval time and SHA-256 in `macro_data/provenance.json`. Some source distributions have licensing conditions; these files are retained for research, not represented as licensed for unrestricted redistribution.

Only observations dated at least four calendar days before each trading decision are used, with staleness checks. This is a conservative timing **assumption**, not proof that each latest-vintage value was publicly available then or not subsequently revised. Any signal requiring point-in-time macro evidence must be rechecked against historic publication/revision records.

**Holdout integrity incident:** searches for FRED series descriptions displayed incidental 2026 macro values in result snippets. Those values were not used in any signal or calculation. No post-2024 FX history was loaded or tested. Because some 2026 metadata appeared, do not claim all post-2024 information remained unseen; review possible contamination before a future holdout.

## Execution and rules

The code uses the prior independent D1 simulator, copied unchanged. Twelve synthetic unit checks pass, including four D2 checks and eight original execution/signal checks. These do not establish profitability. Entries assume immediate bar-open fills. Static spread, target/stop path approximation and missing bid/ask ticks limit realism. Mid-trade gaps censor rather than fill retrospectively. No actual live equity, margin, news split, order rejection, platform outages or stop guarantees are modelled. A one-currency trade does not establish FundedNext compliance.

Historical internal $1,000 notional and $12.50 risk limits are project choices—not confirmed FundedNext rules. Their application does not establish account safety. Provider EA permission, symbol specifications, actual spread/commission/swap, rules by account purchase date, and news/correlation policy remain to be confirmed.

## Next research decision

Do not run a portfolio or challenge-passing simulation yet. The strongest provisional area worth examining further is **observable macro/risk transmission**, but not by tuning D2-02 or D2-03 on the same prices. Priority is to obtain independently sourced historical bid/ask and **point-in-time** macro release/vintage data, and substantially longer pre-2025 development history. Remaining slots should be filled only with genuinely distinct testable mechanisms. In particular: consensus-versus-release surprises, commodity-specific transmission, options-expiry positioning, signed order flow and verified cross-venue information are blocked until the relevant datasets exist.

## Reproduction and files

- `01_FROZEN_D2_SPEC.md`: all five rules and decision criteria, frozen before tests; SHA-256 in `results.json`.
- `run_d2.py` / `execution_d1.py`: research source; the latter is a byte-identical copy of the prior D1 engine at test time.
- `test_d2.py`, `test_original_d1.py`, `tests.log`: 12 synthetic tests. The latter test file's import was changed solely to reference the copied engine.
- `D2-*_base_trades.csv` / `D2-*_stress_trades.csv`: triggered entries, modeled exits, fees, nominal risk and censored events. No signal is treated as a trade.
- `candidate_scorecards.csv`, `monthly_returns.csv`, `results.json`, `completed_trial_ledger.csv`: metrics, including zero-trade months and failure decisions.
- `programme_200_slots.csv`: statuses of all planned slots, not 200 completed tests.
- `dashboard.html`: offline summary. `macro_data/` contains the development-only FRED CSVs and hashes.

To rerun in this Arena environment: `cd /home/user/trillzz_d2 && python -m unittest -v test_original_d1 test_d2 && python run_d2.py`. Python needs pandas, NumPy and requests; the original uploaded clean-baseline AUDUSD CSV parts must remain under `/home/user/uploads/`. The downloaded ZIP does not bundle the user-uploaded 4.45 MB FX data.
