# D2 continuation — execution report and restart state

**Status: partial batch, not a trading system.** Three new, pre-registered, mechanically distinct screens were run in this continuation. All three are rejected at development. No strategy has reached robust validation or account qualification. The objective of 25 D2 experiments has **not** been reached; no background work is running. D2 has eight implemented screens in total; the 17 remaining places in the 25-screen target are unassigned, not hidden successes or failed implementations. The 200-screen programme is a target, not a total achieved; prior trials have an incomplete historical universe and must not be added to these eight as if reconciled.

## Results in one view

0.01 lot AUDUSD; 2023–24 previously exposed development data. Costs and clocks are assumptions; all amounts in USD. DD is closed-equity peak-to-trough only. Distinct macro dates are clusters, not statistically independent proof; D2-06 has 503 separate trading days, not necessarily independent days.

| D2 | Mechanism | Trades / distinct macro dates | Base / stress net | Base PF | Base mean R | Closed DD | Decision |
|---|---|---:|---:|---:|---:|---:|---|
| 02 | Curve steepening | 57 / 33 | +33.67 / +20.14 | 1.94 | +0.164 | 11.32 | Inconclusive; one censored and two selected signals absent from prior-day vintage; original P&L is not causal evidence |
| 03 | Equity selloff | 42 / 22 | +15.62 / +11.18 | 1.43 | +0.094 | 9.76 | Inconclusive; selected-event vintage unavailable |
| 04 | Volatility term structure | 1 / 1 | +2.83 / +2.83 | N/A | +0.950 | 0.00 | Inconclusive, far too few observations |
| 05 | Breakeven inflation | 9 / 9 | +0.70 / −0.90 | 1.07 | −0.088 | 8.23 | Reject |
| 01 | Two-year Treasury change | 199 / 111 | −118.83 / −146.29 | 0.55 | −0.171 | 122.00 | Reject |
| **06** | Daily post-London-fix dealer inventory | **503 days** | **−82.66 / −162.59** | **0.75** | **−0.056** | **100.53** | **Reject**; three missing entry bars |
| **07** | Copper/commodity terms of trade | **100 / 5** | **−58.52 / −72.75** | **0.56** | **−0.188** | **67.00** | **Reject**; one censored trade |
| **08** | US unemployment claims | **10 / 2** | **−10.44 / −11.66** | **0.20** | **−0.352** | **11.63** | **Reject**; few events |

The ordering puts inconclusive leads before rejected screens for triage, not investment ranking. Full machine-readable scorecards with frequency, annual breakdown, win/loss payoff, stress PF and confidence intervals are `cumulative_d2_scorecards.csv`; monthly detail is `prior_d2/monthly_returns.csv` and `new_monthly.csv`. Every new screen has base/stress event-level files. For all D2 screens combined: **5 development rejects, 3 inconclusive, 0 preliminary passes, 0 robust passes, 0 account-qualified**. Eight implemented screens are counted, even though D2-02 and D2-07 each have a censored path and D2-06 has missing entries. That is not eight fully observed trade paths. Old proposal/blocked slots and the two diagnostics below are not experiments.

## What the new results mean

- D2-06 used 506 signals, 503 completed and three no-entry cases. Separate trading days aren't necessarily independent. The net loss was −$42.33 in 2023 and −$40.33 in 2024. A five-day-block descriptive 95% interval for **daily** net expectancy was −$0.285 to −$0.030. This does not refute published average fixing patterns generally: this particular execution window, stops, pair, sample and cost model differ.
- D2-07 had 101 signals: 100 completed, one censored; only five distinct monthly source observations drove those completed trades. Losses were −$35.07 and −$23.46 in 2023 and 2024. The positive-looking daily frequency is not 100 independent commodity shocks. The censored event is July 2, 2024, the same missing price interval as D2-02, but in the opposite direction.
- D2-08 had 10 completed trades on two source observations, all in 2024; 2023 had no triggers. Results are unpersuasive and the pre-specified negative-return rejection is applied without tuning.

For all three, the frozen base model assumes 1.5-pip synthetic spread, 0.1-pip market-fill slippage each side and $0.07 round-trip fee; stress uses 3 pips and 0.2 pips. A simple fixed two-market-fill cost proxy is $0.24 / $0.41 per trade; it is **not** an exact observed break-even threshold because target orders, price-dependent triggering, execution paths and spreads change outcomes. Net expectancy, average win/loss and R are in the scorecards; the `new_results.json` gross-edge add-back is only a fixed-cost proxy, not a verified gross executable signal. Fixed-cost zero-net gross edge is $0.24 under that simplified proxy, not a live breakeven estimate. Base/stress test paths are actually rerun. Real costs, gaps, server clock, intrabar ordering, interest/swaps where applicable and floating drawdown require independent verification.

## D2-02 causal audit: important correction

The original D2 lag rule chose observations at least four calendar days old, but that **did not ensure publication**. The bounded audit saved 116 ALFRED snapshots, DGS2 and DGS10 for each of the 58 original selected D2-02 entries, including its censored event. Previous-day archive vintage headers and saved hashes are checked.

- For **56/58** selected entries the two chosen dates and values were present in both series' prior-day snapshots; the reconstructed slope change matched the recorded feature and retained its original threshold.
- For **two entries**, 5 September 2023 and 16 January 2024, the latest observation used by the original signal was missing from both previous-day snapshots. Their completed base net was +$0.44 and +$1.29. The prior-day vintage only establishes what that archived dataset contained; it does not determine whether the upstream Treasury had released values before the actual morning decision. These signals **cannot be justified by the archived source used** and need independent timestamp evidence or exclusion.
- Do not simply subtract $1.73 and call the result validated: the entire all-day signal stream has not been rebuilt from point-in-time snapshots; revisions could also create signals absent from the original selection. Previous-day snapshots have day resolution, not a verified exact upstream release time. The original scorecard remains unchanged and explicitly provisional.
- For D2-03, two representative public ALFRED SP500 requests returned HTTP 404. That is a limited probe, not proof no source or vintage exists and not a full event audit. D2-03's release/revision timing remains unverified.

The 2 July 2024 D2-02 short has no 12:15 bar and the supplied series resumes on 3 July at 00:00, after its 18:00 planned exit. Correct Dukascopy M1/tick endpoint attempts returned 403 or timed out; no substitute path was obtained. No retry or access-control bypass was used. The trade remains **censored**. If the idealized target filled normally, hypothetical net would be approximately **+$2.403**; if the stop filled normally with assumed slippage, approximately **−$2.553**. These are conditional illustrations, **not bounds**: gapping and absent liquidity can cause other outcomes, and no outcome is known.

## Older data: a diagnostic, not another strategy test

FRED public historical CSVs for daily DEXUSAL, DGS2, DGS10 and SP500 were retrieved for 2017-12 through 2022-12; SP500 coverage was actually present in the bounded request (1,279 nonmissing dates), despite concern about rolling availability. All are latest-vintage historical snapshots; provenance and hashes are in `older_data/manifest.json`. The fixed noon-to-next-noon 2018–22 association diagnostic uses a different holding period, no original stops/targets, indicative fixing rather than bid/ask, no overnight financing and no live execution. It is post-selection retrospective evidence, **not** chronological forward validation or a completed D2 experiment.

| Previously selected mechanism | Indicative events / distinct macro dates | Gross association | After $0.24 proxy | Five-day-block 95% mean proxy per event |
|---|---:|---:|---:|---:|
| D2-02 | 72 / 33 | +$47.00 | +$29.72 | −$0.908 to +$1.814 |
| D2-03 | 145 / 67 | +$50.50 | +$15.70 | −$0.947 to +$1.181 |

Both intervals include zero and are descriptive, not adjusted for the many ideas examined or post-selection. D2-03's 2021 proxy net was −$23.10 versus +$28.40 in 2020, indicating regime fragility in this surrogate. Full event rows, annual breakdown, separate macro-date-cluster bootstrap and exclusion counts are available in `older_signal_associations.csv` and `older_results.json`.

## Economic hurdle and real account

Original D2-02's uncensored +$33.67 over 24 months is about **$1.40/month** at the modeled 0.01 lot before fixing its availability/censor issues; D2-03 is about **$0.65/month**. These are historical arithmetic descriptions, not forecasts. Neither demonstrates a practical path to the $400 Phase 1 and $200 Phase 2 fresh-$5,000 targets. Increasing lot size multiplies risk and possible costs and is not assumed permissible or beneficial. No target-time, success-probability, or funded-stage simulation is meaningful for these unqualified results. Standard daily $200 and overall $400 loss figures are subject to actual contract terms and floating equity. Project's $12.50 per-trade stop-risk and $1,000 gross-notional restrictions are internal limits, not asserted broker rules. No EA add-on is active; no EA, trade or spending is recommended here.

## Provenance, testing and safeguards

- `01_FROZEN_FORENSICS.md` SHA-256 `bb3ea44725e16d4b2081f28ab99e532ac90a0c471240a3f5ae11eb7f33b7f3ac`; `02_FROZEN_NEW_SCREENS.md` SHA-256 `950fc9c3514d8a396b70704a5228b09c832983c37f80d9855edf0e347f8382ad`. Both were written before their corresponding outcomes.
- D2-06 overlaps the general fixing family; it is specifically an unconditional daily **post-fix** proposition, unlike the documented prior month-end fixing or conditional Friday strategy. D2-07 uses an industrial-commodity channel; D2-08 uses a lagged labor indicator, not measured employment-release surprises. Historical trial inventory is incomplete, so global novelty is unverified. Tests may share exposures and are not independent.
- The same original D1 execution engine is copied byte-for-byte as `prior_d2/execution_d1.py`. Its original 8 tests plus 4 D2 tests passed (`original_tests.log`); four continuation signal/lag tests passed (`tests.log`). One continuation test initially exposed an incorrect unemployment-claims sign; this was corrected **before running the screen**, with the frozen definition unchanged. Tests do not prove backtest realism.
- Inputs end by 2024, older diagnostic by 2022. No 2025–26 protected prices, MT5 connection, live trading or spending. Preserve original previous package and ledgers. Multiple testing, unseen prior selections, favorable-case dependence and uncertain data authenticity remain material.
- `alfred_snapshots/`, `alfred_manifest.json`, `alfred_selected_event_audit.csv`, `sp500_alfred_probe.json`, `older_data/manifest.json`, `new_macro/manifest.json` contain provenance; SHA256SUMS covers package files. D2 original source descriptions and their full outputs are in the previous delivered D2 archive; relevant prior files are included here.

## Restart instructions and honest queue

Requires Python 3 plus pandas, numpy and requests. This archive includes the three permitted AUDUSD baseline files and relevant macro data; it does not include other currency baselines or holdout data. From the extracted directory:

```sh
python -m unittest -v test_continuation
python run_new.py
python older_diagnostic.py
python alfred_audit.py       # uses cached snapshots, otherwise makes limited public requests
python build_scorecards.py
```

Run the prior engine tests with `cd prior_d2 && python -m unittest -v test_original_d1 test_d2` then return. The separate acquisition scripts make public web requests and reject data beyond their specified date cutoff; these scripts are not needed to reproduce the outputs from the archived snapshots. `BASELINE_DIR` can override the input directory for `run_new.py`; matching permitted three-part AUDUSD data are required. Never copy protected prices into the baseline directory.

**Queue state:** eight D2 screens implemented, 17/25 D2 places unassigned. Next runnable checks are the commands above. Next research work, not yet frozen experiments: source authorized pre-2025 intraday bid/ask across providers without bypassing 403s; find point-in-time series or release calendars for full causal re-screen of D2-02/03; generate genuinely different economic mechanisms with sufficient data, freeze before execution, and maintain counts. D2-02/03 are not cleared for a holdout or account simulation. Do not turn blocked ideas, cost scenarios, audits or parameter variants into completed-screen counts. Stop only at the previously specified authority boundaries; no autonomous continuation is running after this report.
