# Alpha discovery intake and H4 freeze

**Verdict: no candidate clears intake.** The single-leg H4 strategy is permanently rejected as frozen at `e3b3a2de6b2f1ff5ff42c64da54052db36894c1c`. Both development slices lost after modeled costs, including the stop-threshold cases, and both adverse paths stopped on reserve overruns. The owner's reported independent reproduction covered 40 paths and 7,050 closes. The owner also reports that gross directional performance averaged negative before costs. The latter finding could not be checked against the latest Issue #7 comment: the API returned 403 and the web route returned 404. No numeric gross claim was inferred. [Frozen H4 verdict](H4_RELATIVE_STRENGTH_VERDICT.md) · [Source access](../evidence/alpha-source-access.txt)

## Trial registry and overlapping evidence

The [machine-readable registry](../research/strategy_registry.json) records **19 identifiable entries**, nine reproduced development tests or risk screens and ten historical reports. Entries include their data exposure, assumptions, result, decision and mechanism group. The historical archive gap prevents a complete count of all attempts. The available repository identifies R01 as archived material, R21 and R23–R25 as reported outcomes, and R26 as a sizing discrepancy. R02–R20 and R22 lack accessible trial identities. The R21 reproduction claims remain unresolved and its promotion verdict remains reject. [Project state](../PROJECT_STATE.md)

| Shared evidence | Consequence |
|---|---|
| AUDUSD H1 and D1 EV data cover the same 2017–2020 years | D1 breakout, shock fade, monthly ATR screen, D1 month-end, H1 local hours and H4 ranking share calendar exposure to the AUDUSD market. Changing aggregation or splitting a used interval does not restore independence. |
| H1 local hours and H4 relative strength use the identical three-symbol H1 archive | Both depend on the same underlying quotes, provisional USD terms and calendar. The H4 split measures development stability only. |
| Trend continuity, D05, D1 breakout, 12-month momentum and H4 relative strength all rely on price continuation | They have different constructions. A new lookback on this family cannot be presented as a new economic source of edge. |
| October shock reversal and the D1 shock fade share the reversal mechanism | A different horizon or archive is a follow-up on the mechanism. The shared October source also connects pressure, trend, fade and the reported QS02 replay. |
| Cost and stop cases, controls, replay implementations and repeated seed-free runs | They test sensitivity, comparison and reproducibility. Forty H4 paths are not forty independent hypotheses. |

Unknown historical overlap stays unknown. For any future test, log the mechanism, data hash, instruments and date coverage before seeing outcomes. Log every subsequent variant as related. Keep the R21 2014–2016 holdout closed. Leave previously reserved 2021–2023 and other evaluation periods outside this milestone. October 2026 remains inspected development.

## Price, terms and cost evidence

| Inventory | Confirmed accessible | Remaining gap |
|---|---|---|
| EV Trading Labs 2017–2020 spot | H1 AUDUSD, USDJPY, USDCHF and D1 AUDUSD, original ZIPs; supplied manifests state free use with attribution. | Timestamp and calendar semantics lack independent authentication. Aggregations cannot establish intrabar fills. Check authorization separately for redistribution. |
| October 2026 MetaTrader | Private sparse AUDUSD Bid/Ask archive with verified digest and previously audited counts. | Clock and broker provenance remain unresolved. Single inspected month outside the authorized 2017–2020 comparison. |
| Other liquid FX candidates | EURUSD, GBPUSD, USDCAD and NZDUSD are expansion leads. No matching authorized archive, verified historical contract or actual cost record was found for these pairs. | EV, Dukascopy and TrueFX retrieval checks returned proxy 403. Vendor product coverage, licensing and entitlement were not independently verified here. |
| Contract and execution evidence | H1 handoff contains a provisional USD account, 1,000 assumed base units, $0.10 round trip, $100 margin and 17:00 UTC reset. Spread observations exist in spot archives. | No historical funded-venue lot schedule, commission, financing, stop slippage, latency, conversion terms or verified reset. Aggregate spreads cannot substitute for executed costs. |

At an assumed 1,000-unit minimum, USD-base pairs such as USDCAD occupy the full $1,000 cap. EURUSD and GBPUSD would breach that cap whenever the executable USD base valuation exceeds parity. NZDUSD would have room when its executable USD base value is below parity, with contract and risk checks still required. These are conditional sizing relationships, with no fabricated quotes. [EV Trading Labs attribution](https://evtradelabs.com/data) · [Hashed intake](../evidence/alpha-evidence-intake.json)

## Mechanisms worth screening before a strategy exists

1. **Scheduled macro surprise repricing.** New public information changes inventories and currency valuations. Test for directional continuation after restricted news time and actual spread recovery. A same-clock surprise sign permutation within release type and a delayed placebo would control for the market clock. Need archived consensus vintages, first release values and timestamps, plus matched event-time ticks and broker cost evidence. The literature supports price discovery around announcements. It does not establish profitable continuation after waiting. [Andersen et al., Micro Effects of Macro Announcements](https://doi.org/10.1257/000282803321455151)
2. **Official FX intervention response.** An identifiable imbalance from intervention is distinct from a spot move used as a proxy for a shock. Match unaffected days or USD pairs at the same hour. Execution dates published with a lag cannot serve as real-time signals. Need timestamped public information and event quotes. Rare interventions are unlikely to provide adequate independent capacity without evidence of a large net move per event.
3. **Forward-implied carry.** A funding risk premium is distinct from spot continuation. Require dated forward curves and actual long/short financing, with spot and funding P/L separately measured and a matched no-ranking exposure control. At 5% illustrative annual financing and full $1,000 utilization, cash carry contributes $50 before costs and spot P/L. Carry alone would need 40% to deliver $400 at full utilization. [Carry feasibility](FX_MECHANISM_FEASIBILITY.md)

Month-end flow proxies, extra moving averages and variations of H4 relative-strength ranking remain outside this selection. Their prior economic families were already tested. The three leads above have identifiable mechanisms and feasible falsification designs, but none has all the required inputs.

## Selection and capacity gate

Before preregistering one candidate, require all of the following.

- A specific mechanism, point-in-time observable signal, licensed data and matching executable-price resolution.
- Verified lot size and volume grid, direction-specific USD conversion, dated costs and stop assumptions, with a calendar and risk-day convention available at decision time.
- A conservative count of independent risk-eligible opportunities after overlapping holdings, stops and account limits. At 50, 100, 200 or 400 eligible closes, delivery of $400 requires $8, $4, $2 or $1 net per close. The count of H4 quote anchors is an availability statistic. It is not a trade count or a measure of independence.
- A chronological development protocol with genuine controls and a frozen advancement threshold, including positive after-cost expectancy after stress, annual consistency, all reserve/floor halts, and target-before-floor accounting. If a candidate advances, blind evidence still requires a previously untouched, authorized window. Do not open one for intake.

The machine-readable intake records candidate-specific missing inputs and returns no eligible candidate. **No preregistration, trade ledger, or new P/L report was produced.** The most actionable next input is an authorized development-period release and vintage consensus archive matched to authentic Bid/Ask tick files, alongside archived contract and execution terms. Approved safety limits are unchanged. No fees, account activity, trading or deployment occurred.

```bash
python -B -m research.alpha_evidence_gate "$PRIVATE_ARCHIVE_ROOT" | cmp - evidence/alpha-evidence-intake.json
sha256sum -c evidence/alpha-evidence-sha256.txt
```
