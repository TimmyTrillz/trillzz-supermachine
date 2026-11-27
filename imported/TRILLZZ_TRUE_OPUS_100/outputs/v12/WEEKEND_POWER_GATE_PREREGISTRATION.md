# Weekend-reopen power gate: preregistration (v12)

Date: 2026-11-20. Model: claude-opus-5-5. Frozen and hashed **before** any statistic in this gate was computed.
The hash is in `outputs/v12/WEEKEND_GATE_SEAL_SHA256.txt`.

**What this is:** a power-first feasibility gate. It decides whether a weekend-reopen reversal hypothesis is worth
data extension and preregistration. It is **not** a test of the hypothesis.

**What may be computed (unconditional / second-moment quantities only):**
- event counts;
- absolute gap sizes;
- spreads;
- root-mean-square post-entry returns;
- uncentred cross-pair second moments.

No mean of a signed trade return (gap sign × later return) is computed anywhere. No strategy return is inspected.

## Event and execution timeline (all designs)
| Element | Definition |
|---|---|
| Sample | Project M15 BID candles, development 2023-01-01 to 2024-12-31. 2025-26 is not accessible and is not used |
| Weekend event | A bar whose gap to the previous bar is > 40 h (one per pair per calendar weekend) |
| Friday-close price | The bid close of the last bar before the gap |
| Reopen price | The bid open of the first bar after the gap (the broker's first bar of the week) |
| Gap | Reopen − Friday close, in pips |
| Entry (executable) | The open of the first bar starting ≥ 60 min after the reopen bar, a fixed delay so that the widest reopening spreads are avoided |
| Exit horizon A | Entry + 4 h (bar close of the 16th bar) |
| Exit horizon B | Entry + 20 h (about the Monday New York close) |
| Direction (for the future test only) | Against the gap. It is never evaluated here |

## Designs
- **PRIMARY: large gaps.** |gap| ≥ 10 pips. This matches the "large Friday-to-Monday move" mechanism of the only
  peer-reviewed source found (Dao, McGroarty and Urquhart 2016, J. Multinational Financial Management 37-38,
  doi:10.1016/j.mulfin.2016.11.001). **Read at abstract level only:** the full text was paywalled or blocked.
- **SECONDARY (information only, cannot pass the gate):** all weekends.

## Costs (gate uses BASE; sensitivities reported only)
| Component | BASE |
|---|---|
| Spread | Half the observed HistData spread at the entry bar plus half at the exit bar. Measured on sampled weekends from the derived bid/ask M15 bars (v11, NY-local convention), median by pair |
| Slippage | 0.3 pip per side |
| Commission | $0.14 per 0.01-lot round trip = 1.4 pips (the official $7 per side read as per standard lot). The sensitivity uses $0.07 |

## Gate conditions (all must hold for the PRIMARY design)
| ID | Condition |
|---|---|
| G1 sample | Effective independent observations N_eff ≥ 60. N_eff = n / (1 + (m̄ − 1)·ρ̄), where m̄ is the mean number of qualifying pairs per weekend and ρ̄ is the mean uncentred cross-pair correlation of reversal-signed returns (a second moment; it reveals no mean) |
| G2 power vs cost | MDE_net + C_rt ≤ 0.25 × mean\|gap\| of the qualifying events, at either horizon. MDE_net = (2.5 + 0.84) × RMS(return) / √N_eff. The 0.25 ceiling is a deliberately generous prior: the average qualifying gap reverses by a quarter **after** the 60-minute entry delay |
| G3 data | (a) HistData's first Sunday quote is within 15 min of the broker's first bar on ≥ 80% of the sampled weekends, so reopening bid/ask is observable; and (b) the provider gaps (Feb/May 2023) touch ≤ 20% of the sampled weekends' entry-to-exit windows |
| G4 mechanism | At least one peer-reviewed source documents FX weekend-gap reversal. Satisfied at abstract level only (weak) |
| G5 risk | A 0.01-lot position with a stop of 2 × RMS(horizon-B return) plus costs fits the $12.50 cost-inclusive per-trade stop risk. At most two concurrent legs fit the $25 aggregate cap. Weekend gap risk at entry is nil (entry is after the reopen); horizon B does not cross a weekend |

## Decision rule
| Outcome | Then |
|---|---|
| **PASS** (all of G1-G5) | Extend HistData to all 2023-24 months (same guard and terms), then freeze and hash ONE hypothesis before any return is inspected |
| **FAIL** (any) | No extension download, no strategy implementation. Document the blocker and recommend the next distinct mechanism |

The thresholds above will not be changed after the numbers are seen.
