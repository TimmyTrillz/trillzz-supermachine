# Frozen London fix study — verified research rejection (2026-11-20)

**Pre-registration:** `7fb8bcdb9a21e9e07da7771324402afd6db27997` was pushed and fetched **before** measuring historical FX P/L. Follow-up study uses only the previously inspected 2017–2020 **AUDUSD H1** original source SHA256 `89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e`, not any sealed year. **No live broker or protected account touched.**

## Independent economic hypothesis

Krohn, Mueller and Whelan (Journal of Finance 2024), [Foreign Exchange Fixings and Returns around the Clock](https://onlinelibrary.wiley.com/doi/full/10.1111/jofi.13306), document a structural U.S.-dollar inventory imbalance around three institutional benchmark fixes, including a post-London-fix dollar depreciation, while concluding client liquidity-taking fixing strategies are significantly **negative after costs**. This mechanism differs from the rejected 09:00 local business-hours strategy.

The precommitted implementation: BUY 1,000 AUD at **17:00 Europe/London** (one hour after the London 16:00 fix); exit at **20:00 London** or a 40-pip protective stop. Observed H1 Bid/Ask side, DST, 1pip per-side adverse slippage + $0.10/1000 RT commission ordinary; stressed 2pips + $0.20, threshold and adverse-extreme hourly stops separately; short AUDUSD same-clock negative control. Baseline internal $5000 equity/$5400 target/$4850 floor/$1000 gross max/$12.50 planned max or 0.25% current equity/$50 internal daily limit; 20pip gap reserve. All costs/lot terms **provisional**. Model no rollover financing within frozen 3h window. Missing exposure hour raises unresolved error rather than lookahead exclusion.

## Actually executed in independent Python container

- Parsed & hash-verified original EV H1 archive, validated quote-side OHLC; **1,037 eligible 17 London weekday entry clocks**, 259/259/259/260 across 2017–20.
- **Continuous approved-limit governed replay**, ordinary adverse stop: **188 trades; −$51.31; PF 0.57348; first reserve-overrun halt 20 Sep 2017; 849 later signals blocked.**
- Stress adverse: **188 trades; −$107.71; PF 0.32551; same first halt.**
- Ordinary stop-threshold (more optimistic): **456 trades; −$145.28; PF 0.51593**, then future entries constrained by floor cushion.
- With 2019–20 development-restart equity: ordinary adverse **314 trades, −$124.02, PF 0.35880**, halted 18 Mar 2020; threshold **376 trades, −$145.10, PF 0.39355**.
- No case supported +$400. The next controlled dates belong to the **same inspected data**, not independent OOS.
- **Diagnostic only, ignoring account halts**: all 1,037 predetermined entry windows carried **+$49.07 gross mid-to-mid over four calendar years**, averaging **+$0.04732 per daily signal**, before costs. With observed bid/ask + 1 pip slip each side + $0.10 fee, ordinary no-stop net **−$359.94 (−$0.34710 per signal)**. Adding adverse H1 stop **−$397.26 (−$0.38309 per signal)**. Reverse-direction control adverse **−$491.90**. No-halt numbers must NOT be presented as executable portfolio profits.
- 10,000-resample week-block bootstrap descriptive 95% percentile interval on no-stop after-cost **[−$0.42872, −$0.26689]** per signal. This is same-data, model-dependent, NOT multiple-trials corrected or out-of-sample significance.
- **6/6 standalone deterministic model regression tests executed/pass** (DST, quote-side arithmetic, gap/stop, missing bar, halt and pre-entry sizing).

## Correct conclusion

**REJECT permanently** this exact timed post-London-fix retail-liquidity-taking implementation. The underlying midprice drift is far too small to cover the observed quote-side plus assumed fill friction or approach +$400 under the $1000 gross cap. Further optimization of the same stop/time/direction in already inspected years is forbidden. The 2024 published study's 1999–2019 sample includes 2017–19 and warns about after-cost client losses; this isn't an independent newly discovered effect. Do not extrapolate rejection to all benchmark fixing strategies or dealer liquidity provision.

**Reproducible package prepared for owner:** `TRILLZZ_LONDON_FIX_INDEPENDENT_TEST_20261120.zip`, SHA256 `0aa500b74c4fc9d8a12bddd94cac2f2f09e0a9fe42620ae3982a03dd45a0aa2b`, contains original standalone Python replay, six tests, week bootstrap script, full machine-readable scenario metrics, gzip ledgers, manifest SHA256 and report. **NO private raw H1 bars included**. Owner can attach ZIP to Codex. Private EV archive must remain out of Git.

**Remaining gaps for any funded executable system:** a genuinely validated after-cost edge (none yet); correct broker lot grid/commissions/swaps, venue news restrictions and official reset; complete tick execution fills, reconciliation and explicit human approval. Keep all internal caps unchanged, R21 2014–2016 and 2021+ sealed, no purchases/merges/real trades/deployment.
