# H4 single-leg relative-strength feasibility

**Verdict: conditional sizing feasibility, no performance test.** The quote archive supports constructing aligned four-hour inputs and an illustrative minimum-lot risk budget. Eligible broker contracts and historical trading costs are still unverified, and the literature does not establish an edge for a one-leg H4 adaptation. The strategy remains unselected. No parameters were tuned and no entry, return or P/L series was generated.

The completed mechanism verdict was pushed and verified at `23e020d6b60a912d41370b6d6e95e3f9d6a20220`. Issue #7's comments API returned 403 and the issue web path returned 404. The additional owner package was not attached or present in the available workspace. The supplied H1 handoff remains the latest accessible costing material and explicitly labels its USD-account terms provisional. The current report makes no claim about the unavailable review. [Access evidence](../evidence/h4-capacity-source-access.txt)

## Structural rationale and limits

Candidate research direction: use relative returns of AUD, JPY and CHF against USD, after aligning quote orientation. Use completed H4 blocks only. Ask whether leadership reflects continuing currency-specific demand rather than a move in the shared USD leg. A strategy could hold the single leading currency versus USD, with only one position and the same risk controls as today. Such a position has direct USD exposure. Conventional cross-sectional currency momentum compares winner and loser portfolios, which this construction cannot replicate. Published currency momentum supports investigating the mechanism in a broad universe, with different horizons. It does not substantiate the proposed three-currency H4 directional adaptation. [Menkhoff et al., Currency Momentum Strategies](https://doi.org/10.1016/j.jfineco.2012.06.009)

Before any performance measurement, freeze the ranking horizon and comparator, use the first executable quote after the signal, and benchmark against a same-clock common-USD direction control and a fixed time-stratified rotation that uses identical costs, stops and risk. For a defensible preregistration, first verify the source clock and eligible trading hours, match broker lot terms, and get actual commission, slippage and financing evidence. No ranking horizon or rule was selected without those inputs. The rejected price-breakout and local-hours rules remain frozen.

## Quote-only audit

The SHA-pinned EV archive and source-derived calendar reproduced the known member hashes. The audit uses nominal four-hour UTC grid labels under the provisional interpretation. A usable block needs all four quotes for all three markets, with no forward filling. There are 6,016 joint complete blocks. Of those, **5,798** also have a complete prior block, split 1,451 / 1,449 / 1,445 / 1,453 by 2017–2020. These are quote anchors and an upper bound for a once-per-block schedule. They are not independent trades, proven open sessions or risk-eligible opportunities across an equity trajectory.

For the sizing screen only, assume a USD account, 1,000 base units per 0.01 lot, one minimum-lot increment as the volume step, one pip adverse slippage per side, $0.10 commission per 1,000 units, a 40-pip stop plus a 20-pip buffer, and starting equity of $5,000. These are the prior hypothetical H1 terms, with no trading rule inferred. At the observed opening quote, AUDUSD notional is the base quantity times USD ask plus the illustrative entry slippage. USD-base notional is $1,000 per increment. USDJPY and USDCHF quote-currency losses convert using the bid, with a stressed lower bid for reserve sizing. Gains would use the ask. This is conditional conversion arithmetic. Broker contract size, lot step, commission, margin, financing, actual fillability, and reset remain unsupported by archival evidence.

| Symbol | Notional per assumed minimum lot | USD loss per pip observed at open | Median illustrative round-trip cost | Median modeled reserve |
|---|---:|---:|---:|---:|
| AUDUSD | $556.14–$810.81 | $0.1000 | $0.39 | $6.20 |
| USDJPY | $1,000 | $0.0846–$0.0978 | $0.31 | $5.69 |
| USDCHF | $1,000 | $0.0972–$0.1136 | $0.41 | $6.35 |

The cost estimate charges one observed opening spread, two slippage pips and a commission. It does not measure an exit spread or rollover. Reserve is the larger of both directions, before daily gross losses and floor proximity. Higher actual costs, a wider stop or a thinner equity cushion could eliminate eligibility. [Machine-readable audit](../evidence/h4-single-leg-capacity.json)

## Exposure sensitivity and target

Each row assumes one position. Hypothetical caps change only the research calculation of maximum notional. The $12.50 or 0.25% equity cap, $50 daily protection and $4,850 equity floor are unchanged. The screen starts at $5,000 with no earlier daily loss. No account policy or simulator configuration was modified.

| Gross cap | Anchors allowing two increments in at least one pair | Pair-specific result |
|---|---:|---|
| $1,000 approved | 0 / 5,798 | All three pairs conditionally allow one increment at all anchors. |
| $1,500 hypothetical | 3,860 / 5,798 | Only AUDUSD can fit a second increment. |
| $2,000 hypothetical | 5,798 / 5,798 | AUDUSD and USDJPY fit two throughout; USDCHF fits two at 1,090 anchors under the unchanged reserve limit. |

**$400 requires 40% of the $1,000 gross cap.** At 50, 100, 200 or 400 completed trades the required average net profit is $8, $4, $2 or $1 per close. At minimum-lot AUDUSD those equal 80, 40, 20 or 10 net pips. With the illustrative AUDUSD median cost of $0.39, 100 trades would need about 43.9 gross pips on average before the modeled costs. These are trading-frequency requirements conditional on favorable expectancy. No observed H4 performance or independence estimate supports that expectancy. Increasing size cannot create edge and the per-trade protection still binds. Annual P/L stability, halts and target-before-floor probability remain unmeasured.

## Reproduce and unblock

Extract only the provisional calendar member into private workspace storage; keep the original ZIP and bars private. The report and aggregate counts may be reproduced without inspecting reserved years.

```bash
unzip -p "$HANDOFF_ZIP" h1_source_derived_calendar_DEV_ONLY.json > /tmp/trillzz-h4-calendar.json
python -B -m research.h4_capacity "$H1_ZIP" /tmp/trillzz-h4-calendar.json
sha256sum -c evidence/h4-single-leg-sha256.txt
```

The next inputs are the owner's capacity package and archived evidence for each intended symbol's minimum lot, volume step, contract size, fees, conversion terms, risk reset, margin, and source clock. If that evidence clears intake, freeze one candidate and its independent controls before measuring outcomes. No sealed data was opened, and no purchases, trades, deployment or merges occurred.
