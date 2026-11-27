# Gate CVM: carry + value + 12-month momentum portfolio, monthly rebalance, ACCOUNT_C (power-first; no returns)

- **Date:** 2026-11-26
- **Model:** claude-opus-5-5
- **Workspace:** OPUS_100
- **Owner approval (in chat):** "CARRY + VALUE + MOMENTUM PORTFOLIO: GATE ONLY, UNDER ACCOUNT_C".
- **Sealed:** this file was sealed before any number in this gate was computed.

## 1. Registry position (read before sealing)
- **M19 carry:** OPEN, research only.
  - TOP-S014: blocked by data.
  - TOP-S019: research only. Theoretical +3.44%/yr, Sharpe 0.45 over 2000–2022; not significant project-wide; nothing beyond USD exposure; "the swap assumption alone decides the sign".
  - TOP-X2E: blocked, with no historical financing data.
  - SON-SCR-M08: blocked.
- **M38 value:** TOP-B8-VALUE failed the power gate (best t 1.9 vs 3.66 needed; economically incompatible with P0). ARN-N7 underpowered.
- **M01 momentum:** closed as a stand-alone idea.
  - Daily and 20-day variants rejected: TOP-S001, SON-S001, SON-S011, OPUS T15A on 15 years.
  - Monthly 12-month momentum failed True Opus's power gate: required per-trade Sharpe 0.227 vs 0.15; 83 years needed.
- **Why the combination is a new idea (proposed ID M61):**
  1. Its power depends on the **combined** Sharpe of three signals that are published as weakly or negatively correlated, not on any single component.
  2. It is the first gate with **real broker swaps** (MT5 demo export 2026-11-26, sha256 in `DATA_EXT/mt5_spec_20261126/SHA256.txt`).
  3. It runs under ACCOUNT_C, not P0.
- **Limits of that claim:** a "combination" does not rescue closed components. Their earlier in-sample results are not reused as evidence, and if the gate fails, all three components stay where they are.

## 2. Mechanism (plain English)
- **Carry:** investors are paid to hold high-interest currencies because those currencies crash in global sell-offs. It is a crash-risk premium.
- **Value:** currencies far from purchasing-power parity drift back over years.
- **Momentum:** slow-moving capital and policy smoothing make 12-month trends persist for a while.
- **Combining them:** carry loses in crashes, when momentum often gains, and value is slow and roughly independent, so the combined return is steadier than each part.
- **Citations:** none read in this session. Remembered, **not read**:
  - Lustig, Roussanov & Verdelhan 2011
  - Menkhoff, Sarno, Schmeling & Schrimpf 2012 and 2017
  - Asness, Moskowitz & Pedersen 2013
  - Kroencke, Schindler & Schrimpf 2014
- **Assumed effect size:** a generous **per-instrument combined annual Sharpe of 0.6** (monthly 0.173), with a pessimistic 0.4 shown beside it. Published broad-universe portfolio Sharpes (about 0.5–0.9 gross) are for 10–40 currencies, which this account cannot hold.

## 3. Data and what is computed (unconditional quantities only)
**Data:**
- **Prices:** MetaQuotes-Demo M15 bid bars, 8 pairs (AUDUSD, NZDUSD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD, EURGBP), 2010–2024, in `DATA_EXT/mt5_demo_2010_2024`.
- **Months:** month-end = close of the last M15 bar of the month. Evaluation months are 2011-01 to 2024-12 (168); 2010 is warm-up. Nothing after 2024-12-31 is read.
- **Swaps and contract sizes:** from the 2026-11-26 spec export (today's rates, not historical; this is disclosed).

**No signal (carry rank, value, momentum) is ever combined with a future return.** Signal-conditioned returns and the mean monthly return of any portfolio are deliberately **not** computed.

**Computed:**
1. Per pair: RMS of the monthly log return, in return units and in pips.
2. Breadth:
   - m_eff = (Σλ)² / Σλ² from the correlation matrix of monthly returns of the 8 pairs.
   - Tradable breadth = min(m_eff, 3) under ACCOUNT_C.
   - N_eff = 168 × tradable breadth.
   - The number of **distinct currencies** on the demo (from the spec export) is reported as an upper bound on breadth if more history were exported. No history for new symbols is exported in this step.
3. Cost of one monthly position, per pair, in pips:
   - Spread (conservative: EURUSD 1.0, AUDUSD 1.2, GBPUSD 1.4, NZDUSD 1.6, USDJPY 1.0, USDCHF 1.5, USDCAD 1.5, EURGBP 1.5)
   - Slippage of 0.3 pip per side
   - C14 commission converted to pips
   - Plus one month of swap (30.4 rollovers), in two views:
     - **(a) conservative:** the average of the two sides, with a credit counting as 0;
     - **(b) broker markup** = −(long + short)/2 per rollover, the financing cost whatever the direction.
   - (a) is decisive. (b) is reported.
4. Account feasibility per pair, under ACCOUNT_C and under P0 for reference:
   - notional of 0.01 lot at the last 2024 close;
   - the stop that uses the full per-trade risk ($50 / $12.50, net of cost), in pips;
   - the direction-free chance that this stop is touched within a month: the average over months of the long- and short-side indicators of maximum adverse excursion ≥ stop, from M15 highs and lows.
   - Also the share of months where a "natural" 2 × trailing-12-month RMS stop costs more than $50.
5. Economics at the assumed Sharpe: expected $/year of a 3-position book at 0.01 lot, after costs. This comes from the RMS and the assumed Sharpe, never from signals.
6. Information only: the same items for a 5–6-position variant with about $25–30 risk each and the same $150 total. The limits stay as sealed.

## 4. Pass rule (fixed; thresholds are not changed after the numbers are seen)
- **K:** M = 99 configurations; K = z(one-sided 0.05/99) + 0.84. The stricter owner rule z(0.01/99) + 0.84 is reported beside it.
- **S_req:** the required per-trade Sharpe, S_req = K / √N_eff. The cost in Sharpe units is c = cost / RMS (decisive view a).
- **PASS only if all three hold:**
  - **P1:** S_req + c ≤ 0.15.
  - **P2:** the assumed literature per-trade Sharpe 0.173 ≥ S_req + c.
  - **P3:** under ACCOUNT_C, at least 3 pairs fit both notional and risk, and the median chance of the stop being touched within a month is ≤ 25%.
- **Otherwise FAIL.** On a FAIL, the years of data needed at the assumed Sharpe are reported, and the demo-first route is written up as an **owner decision only**.
