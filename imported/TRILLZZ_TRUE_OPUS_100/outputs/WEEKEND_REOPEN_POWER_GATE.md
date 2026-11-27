# Weekend-reopen power gate: result = FAIL (no strategy implemented, no data extension)

Date: 2026-11-20. Model: claude-opus-5-5.

**Preregistration:** `outputs/v12/WEEKEND_POWER_GATE_PREREGISTRATION.md`
- sha256 `b48980254b95511a…`, sealed 21:23:59Z, before any gate statistic was computed;
- the script refuses to run if the hash differs (tested).

**Run:** `python -I src/weekend_power_gate_v12.py` → `outputs/v12/weekend_power_gate.json`, `REOPEN_SPREAD_PROFILE.csv`,
`WEEKEND_EVENTS_UNSIGNED.csv`.

**Only unconditional and second-moment quantities were computed:**
- counts, absolute gaps and spreads;
- root-mean-square returns;
- uncentred cross-pair products.

**No mean signed reversal return, hit rate or P&L was computed.** A test scans the outputs for such fields. The
hypothesis has not been peeked at, so it stays available for a future, better-powered test.

## 1. Gate outcome
| Condition | Result | Value |
|---|---|---|
| G1 sample: N_eff ≥ 60 | pass | 112 large-gap pair-weekends in 60 independent weekends. Cross-pair ρ 0.84 (4 h) and 0.59 (20 h), so N_eff = 65 and 74 |
| **G2 power vs cost** | **FAIL** | See §2. Fails at both horizons, and even with zero slippage and the $0.07 commission |
| G3a reopen bid/ask observable | pass | HistData's first bar is within 15 min of the broker's reopen on 85% of the 132 sampled weekends. Late on 20: 13 by 60 min, 3 by 120 min, 4 by 420 min |
| **G3b provider gaps** | **FAIL (narrow)** | 21.2% of sampled weekends' trade windows touch a HistData gap (limit 20%). The cause is the Feb and May 2023 provider outages |
| G4 mechanism | pass (weak) | Dao, McGroarty and Urquhart (2016) report reversal after large Friday-to-Monday FX moves. **Abstract only:** the full text was not accessible |
| G5 risk fit | pass | A stop of 2 × RMS(20 h) plus costs = 82 pips, which is $8.20 at 0.01 lot: inside $12.50 per trade and $25 aggregate. No weekend gap at entry |

**Decision (preregistered):**
- **FAIL.** No HistData coverage extension was downloaded.
- No hypothesis was frozen for return testing. No strategy was implemented.

## 2. Why the power gate fails (primary design: |gap| ≥ 10 pips, entry 60 min after the reopen)
| Hold | RMS return | N_eff | Smallest detectable net edge | Round-trip cost (BASE) | **Gross reversal needed** | Generous ceiling (¼ of mean \|gap\| 19.6) | Needed as share of the gap |
|---|---|---|---|---|---|---|---|
| 4 h | 16.2 pips | 65 | 6.7 | 4.4 | **11.1 pips** | 4.9 pips | **57%** |
| 20 h | 38.8 pips | 74 | 15.1 | 4.4 | **19.4 pips** | 4.9 pips | **99%** |

- **The smallest detectable edge alone (6.7 pips) exceeds the generous ceiling (4.9 pips) before any cost is paid.** Two
  years of weekends cannot detect a plausible reversal, however cheap execution is.
- **Secondary design (all 420 pair-weekends, information only):** needed 7.5 pips (4 h) and 11.8 pips (20 h), against a
  ceiling of 2.0 pips (mean |gap| 8.1).
- **Costs are dominated by the delayed-entry spread:**
  - median entry spread at +60 min is 2.1 (EUR), 2.6 (AUD), 3.8 (NZD) and 5.8 (GBP) pips;
  - plus the $0.14 commission (1.4 pips) and 0.6 pip of slippage.
- **A gap "filling" is not a trade:** a reversal of half the gap within 4 hours would barely be detectable and barely
  cover costs.

## 3. Weekend timeline (sampled weekends 2023-24, median spread in pips; `REOPEN_SPREAD_PROFILE.csv`)
| Pair | Friday last bar | Reopen bar | +15 min | +30 min | +60 min (entry) | +120 min | Exit 4 h | Exit 20 h |
|---|---|---|---|---|---|---|---|---|
| EURUSD | 4.1 | 5.2 | 2.4 | 2.2 | 2.1 | 0.3 | 0.3 | 0.2 |
| GBPUSD | 8.5 | 12.7 | 5.7 | 6.3 | 5.8 | 1.1 | 1.0 | 0.85 |
| AUDUSD | 5.8 | 6.7 | 4.2 | 4.8 | 2.6 | 1.2 | 1.0 | 1.0 |
| NZDUSD | 5.85 | 9.7 | 6.4 | 4.9 | 3.75 | 1.3 | 1.1 | 1.1 |

- **Where costs fall:** the Friday close and the first hour after the reopen are 3-15× more expensive than normal
  liquid hours.
- **Not used:** the cheap spreads at +120 min were **not** preregistered as an entry and are not used to rescue the gate.
  Even at zero spread, the smallest detectable edge (6.7) exceeds the ceiling.
- **Three prices, kept separate:**
  - Friday-close bid: the project candle;
  - Sunday opening bid/ask: HistData's first quotes;
  - executable entry: the entry-bar bid/ask at +60 min.

  HistData quotes are third-party, **not FundedNext fills**.

## 4. Implementation bug found and fixed during the run (disclosed)
- **Run 1** built the set of "sampled months" from bar timestamps. Each file's last broker-time bars spill into the next
  month (for example, the Feb file reaches 1 Mar), so 80 weekends without HistData data entered the G3 denominators.
  Run 1 reported G3a = 53% and G3b = 15%.
- **Run 2** uses the file names: G3a = 85% and G3b = 21%.
- **Unaffected:** G1, G2 and G5 are identical in both runs, and so is the spread profile (checked).
- **Unchanged:** thresholds and the preregistration.
- **Kept:** run 1's output is `outputs/v12/weekend_power_gate_RUN1_G3_DENOMINATOR_BUG.json`.

## 5. What would be needed before this hypothesis could be retested
1. **Much more history:** about 4× more independent weekends, to bring the detectable edge near 3 pips. That means
   intraday bid/ask data before 2023, which the project's development candles do not cover. HistData has 2018-22 free,
   but any such use would need owner approval and a new data-use statement.
2. **The full Dao et al. (2016) paper:** to learn its effect size, horizon and cost model. It is paywalled; no purchase
   is authorised.
3. **The owner's actual Stellar Lite symbol specification:** to replace the $0.14 commission assumption.

## 6. Recommended next distinct research mechanism
The blocker here is general. Event studies with about 50-100 independent events a year, on two years of development
data and 4+ pip round-trip costs, cannot detect plausible edges. The next mechanism should therefore be one where
**long, free, official history** carries the statistical burden (as with carry). Execution feasibility should be checked
separately.

| Candidate | Why distinct | Data status | Recommendation |
|---|---|---|---|
| **Month-end foreign-equity hedge rebalancing (S004, currently BLOCKED_DATA).** Foreign investors re-hedge equity gains at the month-end London fix, so relative equity performance predicts month-end USD flows (Melvin and Prins 2015, J. Int. Money and Finance; to be read and logged before any registration) | A flow mechanism with a predetermined signal. Not a price pattern, not carry, not the fix-reversal tests S003/S013 | Needs month-end equity index returns (US vs euro area, UK, Australia, NZ) | **Recommended next, if the owner authorises free official or exchange-published index levels up to 2024-12-31.** Power warning: about 12 events a year, so the long pre-2023 history is essential |
| Volatility-managed exposure (v11 H3) | A sizing rule, not a signal | Data available (H.10 daily, 2000-2022) | Acceptable only as a **risk-control study**, never to rescue S019 |
| Intraday central-bank reactions (v11 H2) | Verified release minutes | Only 19 RBA events | Not registrable |

**Nothing is registered by this report.** The S004 data request needs an explicit owner decision.
