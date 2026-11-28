# M101 preflight — FX volatility-risk-premium spot strategy

**Date:** 2026-11-28  
**Verdict:** KILLED at preflight; no project directional returns computed.  
**Test status:** none. This file reports literature and unconditional feasibility arithmetic only.

## Exact published strategy rule

Della Corte, Ramadorai & Sarno (2013), “Volatility Risk Premia and Exchange Rate Predictability,” §3.1 / Table 2 and Table 3:

1. At each month’s formation date, calculate each currency’s one-year volatility risk premium: annualized realized volatility from the previous year of daily FX spot returns minus a model-free one-year volatility-swap rate synthesized from currency-option implied volatilities across five deltas.
2. Sort currencies by that VRP using information available at t−1.
3. Buy the highest-VRP 20% (relatively cheap volatility insurance) and short the lowest-VRP 20% (expensive insurance).
4. Hold the long-short spot currency portfolio for the next month and rebalance monthly.

In the paper’s own concise description: “buy currencies in the lowest volatility insurance cost quintile” and “short currencies in the highest volatility insurance cost quintile.” The paper reports developed-market annualized Sharpe 0.48 and developed-plus-emerging Sharpe 0.29. It reports VRP/Carry correlations −0.18 (developed) and −0.21 (full sample), and VRP/Momentum correlations +0.09 and +0.10. [Author working paper, §§3.1–4.2, Tables 2–3](https://www.eief.it/files/2013/06/pasquale-della-corte.pdf). The return sample is Jan 1996–Aug 2011; the authors’ spot data are Datastream and the implied-volatility surface is proprietary J.P. Morgan data.

## Nine-currency mapping and activity

Universe requested: AUDUSD, USDCAD, USDCHF, EURUSD, GBPUSD, USDJPY, USDNOK, NZDUSD and USDSEK (nine currencies vs USD). For nine currencies, 20% per tail rounds to two currencies each side (22.2% per tail): **four new position entries per monthly rebalance**, held one month. Four long/short positions fit the $10k monthly-FX policy’s $50/position limit and the $300 balanced-basket aggregate ceiling if the four stops are equal-risk and kept at two long/two short ($200 total). This rounded 2+2 mapping is an implementation adaptation, not the authors’ exact portfolio universe.

## Costs per one-month hold

The project’s 0.01-lot EURUSD reference is about **$0.31 base / $0.48 stressed round trip** for spread, slippage and C14 commission. The saved demo EURUSD swap snapshot adds about **$0.21 long / $0.30 short** for an illustrative 30-day hold when Wednesday triple swap is included: roughly **$0.52/$0.61 base** and **$0.69/$0.78 stressed** total. These are illustrative per-position amounts, not a nine-pair portfolio average. Local evidence has no FundedNext swap history; funded multiweek financing remains unknown. Authoritative project cost schedule: .claude/skills/trillzz-costs/SKILL.md.

The conservative spread schedule only covers EURUSD, AUDUSD, GBPUSD, NZDUSD and USDJPY. Local swap screenshots cover EURUSD, AUDUSD, GBPUSD and NZDUSD. Costs for USDCHF, USDCAD, USDNOK and USDSEK are unverified. So a complete nine-pair monthly-hold cost cannot be supplied from current free/local evidence.

## Stop fit at 0.01 lot

**Not established.** The paper has no broker stop or loss cap; positions are held for the monthly horizon. At $0.10/pip for a USD-quoted 0.01-lot pair, $50 buys at most 500 gross pips of stop distance before stressed entry/exit costs, swap and gap/slippage allowance. This is only the policy’s rough maximum, not a paper-defined or tested stop. Picking a stop now would add a researcher-designed rule to an otherwise under-specified strategy.

## Power over 2010–2022 at the paper’s Sharpe and half

There are 13 years / 156 monthly portfolio observations. Using an optimistic one-sided 5% normal approximation with independent monthly portfolio returns, power is approximately Φ(S_ann × √13 − 1.645):

| Annualized Sharpe input | Approx. power |
|---:|---:|
| Paper developed sample: 0.48 | 53.4% |
| Half of developed sample: 0.24 | 21.8% |
| Paper developed + emerging: 0.29 | 27.4% |
| Half of full sample: 0.145 | 13.1% |

An 80% power target would need an annualized Sharpe near 0.69 under these optimistic assumptions. The rolling one-year volatility input can create serial dependence, which would reduce effective power further. This calculation uses literature Sharpe assumptions only; it does not inspect or score 2010–2022 strategy returns.

## Exact FRED IDs

Daily spot series available in the shared EMOM pack for calculating the realized-volatility leg:

- AUD: DEXUSAL
- CAD: DEXCAUS
- CHF: DEXSZUS
- EUR: DEXUSEU
- GBP: DEXUSUK
- JPY: DEXJPUS
- NOK: DEXNOUS
- NZD: DEXUSNZ
- SEK: DEXSDUS

These are FRED H.10 noon mid rates, not executable quotes. Some are expressed as USD per foreign currency and others as foreign currency per USD; invert where needed before constructing consistent returns.

**No FRED series IDs provide the required model-free FX-option volatility surface.** The VRP signal requires one-year option-implied volatility quotes across five deltas for each currency. The published study used proprietary J.P. Morgan data. The shared pack has none; no free point-in-time substitute was verified. The project policy is free data only until profitability, so this required input is unavailable.

## Overlap gate (completed before coordination)

The stage-1 estimate was below the 0.30 diversification ceiling for carry and momentum based on the paper’s measured correlations. For EMOM activity/inflation and for the composite CVM sleeve, no direct published pairwise estimate exists; the option-insurance signal is a different input/mechanism and is likely below 0.30, but that remains unverified. The stage-1 screen was therefore provisionally passed and Chat 1 wrote M101 as SCREENING before continuing. This preflight kill is **not** an overlap kill.

## Final decision

**KILLED: cannot implement under the free-data rule and cannot verify $50 stop fit.** The defining VRP signal needs proprietary option-surface data, absent from FRED and the shared pack. The paper defines no stop, and its best developed-market Sharpe gives only about 53% optimistic power over 2010–2022 (22% at half), before serial dependence. No paid data was requested or obtained. No strategy returns, correlations, drawdowns, or EA tests were run.
