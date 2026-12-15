# M59 RESULTS - European fixing-window reversal, 2015-2017 (frozen test, run 2026-11-26)

**Frozen verdict: INCONCLUSIVE (underpowered).** This is not a pass and not a profit claim. 2018-2022 was **not** opened (that needs a PASS), and 2025+ was not touched.

Spec: `M59_FROZEN_SPEC.md`, SHA-256 `d86731f3...`, verified by the code before it ran. Data: 12 MetaQuotes-Demo files, all hashes verified against the spec. Code: `code/m59_lib.py`, `m59_test.py`; unit tests `m59_unit_tests.txt` (34/34 pass); ledger `M59_LEDGER.csv`; numbers `m59_results.json`, `m59_power_stageA.json`, `m59_verify.json`.

## 1. Power, computed first (stage A, before any mean was produced)
- 1,551 pair-days (EURUSD + GBPUSD: 514 / 519 / 518 per year) in 157 weekly clusters.
- Calibrated minimum detectable net effect at 80% power: **6.20 pips per pair-day** (90%: 6.91). The reference (published EUR net) is 1.96.
- **So the sample could not detect the published net edge.** Under the frozen rule, a REJECT was impossible from that point; only PASS or INCONCLUSIVE could result.
- **Correction to my earlier estimate.** I had said about 7 years of data would bring the MDE to about 1.5-2.4 pips. That figure was per leg and assumed 7 years. This test sums two legs (more variance) on 3 development years (2018-2022 is sealed), so its MDE is about 6.2 pips.

## 2. Frozen criteria
| Criterion | Result | Met? |
|---|---|---|
| Pooled net (C14) mean > 0, 99.5% CI lower bound > 0 | **-0.05 pips per pair-day** (99.5% CI -4.69 to +4.75) | No |
| Net > 0 in each year | 2015 **+4.25**, 2016 **-0.38**, 2017 **-4.00** | No |
| Stressed net > 0 | -1.80 | No |
| >= 200 pair-days per year | 514 / 519 / 518 | Yes |

The pass rules failed and the MDE (6.20) exceeds the reference (1.96), so the frozen verdict is **INCONCLUSIVE (underpowered)**. Per the spec there will be no rescue and no parameter changes.

## 3. Descriptive results (not decision-bearing)
| | Mean pips per pair-day | 95% CI | 99.5% CI |
|---|---|---|---|
| **Gross (no cost)** | **+5.05** | +1.82 to +8.35 | **+0.42 to +9.85** |
| Net at C07 ($0.07) | +1.35 | -1.88 to +4.65 | |
| Net at C14 ($0.14, primary) | -0.05 | -3.28 to +3.25 | |
| Net, stress | -1.80 | -5.03 to +1.50 | |

| Leg (gross, pips) | EURUSD | Paper (EUR) | GBPUSD |
|---|---|---|---|
| E: sell 09:00 to 15:15 | **+3.76** (95% CI +1.11 to +6.35) | 3.81 | +2.79 |
| L: buy 18:00 to NY close | +2.13 (95% CI -0.06 to +4.29) | 2.95 | +1.41 |

**Gross by year:** 2015 +9.35, 2016 +4.72, 2017 +1.10 (shrinking).

**Secondary - the only pairs your $1,000 limit allows (leg L only):** AUDUSD gross -0.55, net -3.25; NZDUSD gross -1.18, net -4.38. Both are negative, and net is negative with 99.5% CIs below zero.

## 4. What this means
- **The effect looks real gross.** The EURUSD pre-ECB leg came in at +3.76 pips against the paper's 3.81, and the pooled gross 99.5% interval excludes zero. This is the first sourced mechanism in all three projects whose gross effect showed up at roughly the published size.
- **It does not survive your costs.** At the confirmed Stellar Lite commission ($7 per lot per side), two round trips a day cost about 5 pips, which is about the whole effect (net -0.05). It also faded every year from 2015 to 2017. At C07 or a cheaper account (1-Step/2-Step at $5) the net would be about +1 pip, still not significant and still shrinking.
- **It is not tradable under your P0 limits:** EURUSD and GBPUSD exceed $1,000 notional, and the pairs that fit (AUD/NZD) lose even before costs.
- **Statistical significance is not usefulness.** A gross effect that is real but equal to the cost has no commercial value.

## 5. Verification
- **Independent re-implementation** (`code/m59_verify.py`: own parser, integer price points, hard-coded daylight-saving tables, no shared code) reproduced the pair-day count (1,551) and the gross, C14, stress and per-year means **exactly**.
- **Fail-closed drops:**
  - EURUSD: 2 window gaps, 1 missing entry bar;
  - GBPUSD: 2 window gaps;
  - AUD and NZD leg L: 2 window gaps each.
- No exit fell back to a later bar.

## 6. Status and next step
- **M59 stays OPEN-INCONCLUSIVE** in the shared registry (`SON-M59-SPEC`).
- Opening 2018-2022 is **not** allowed by the spec, because it did not pass.
- **Honest assessment:** even a perfect replication of the paper leaves about 0-2 pips a day before tax and slippage risk, on pairs P0 does not allow, with a fading trend. I would not spend more research on this mechanism unless your cost base or position policy changes.
