# Execution feasibility (batch 4) and P1 worst-case stress test

Date: 2026-11-20. Model: claude-opus-5-5.

**Scope:** P1 ($5,000 notional) is authorised **for research and simulation only**. It is a documented post-audit
exception and does not change the preregistered selection: **P0 remains the formal winner and the safety baseline**.
Nothing here is activated in any live, funded or broker-connected system.

## 1. P1 against BOTH internal stops (`src/p1_stress_v9.py` → `outputs/v9/P1_STRESS_TEST.csv`)
Losses from an instantaneous adverse move applied to the whole book. The $25 planned stop budget does **not** cap
these losses, because a gap jumps over the stops.

| Shock (2023-24 dev data unless stated) | Size | Loss at full P1 ($5,000) | vs $50 daily | vs $150 overall | Largest notional that stays within $50 / $150 |
|---|---|---|---|---|---|
| Worst open gap vs previous close | 0.78% | $39.18 | ok | ok | $6,381 / $19,143 |
| Worst 15-minute adverse move | 1.35% | $67.50 | **BREACH** | ok | $3,704 / $11,111 |
| Worst daily close-to-close move | 2.34% | $116.98 | **BREACH** | ok | $2,137 / $6,411 |
| Hypothetical 5% gap (owner's stress) | 5.00% | **$250.00** | **BREACH** | **BREACH** | **$1,000 / $3,000** |

**Books actually reached in the P1 replay** (max concurrent notional, 0.01 lot):
- Under the 5% gap, 7 of 12 strategies breach **both** stops: S002, S003, S005, S006, S011, S012 and S013, each at
  about $3,600-3,800 of notional and losses of $181-189.
- The other five breach the daily stop.
- Under the worst 15-minute move, four books breach the daily stop: S003, S005, S006 and S013 at $50.30-51.12.

**Conclusion:**
- Under the owner's 5% gap stress, **only a book of $1,000 or less stays within the $50 daily stop**, and only one of
  $3,000 or less stays within the $150 overall stop.
- **P1 cannot be recommended for future deployment** under the current internal policy. It remains a research and
  simulation setting only.
- A deployable ceiling consistent with both stops under this stress is **P0 ($1,000)**.

The $12.50 per-trade and $25 aggregate *planned* stop risk do not change this: they bound losses only when stops fill
near their levels.

## 2. Broker terms (official FundedNext pages; details in OFFICIAL_SOURCE_REGISTRY.md §5)
- **Leverage:** not confirmed for Stellar Lite (image-only table). **The conservative 1:30 is used.**
- **Margin at 1:30 = notional ÷ 30:**
  - P0 full $1,000 needs $33 (0.7% of equity);
  - P1 full $5,000 needs $167 (3.3%);
  - the largest P1 replay book, $3,787, needs $126 (2.5%).

  Margin is never binding; the internal loss stops are.
- **Not published in readable text:** minimum lot and step, forex commission, spreads, swap rates. The BASE/STRESS
  assumptions remain provisional and are not broker facts.
- **EAs:** allowed on MT4/MT5 below $50,000, with conditions and an unstated fee. Not relevant while nothing is
  deployed.

## 3. Feasibility of the rate-differential idea (H-RD)
H-RD was rejected on evidence (RATE_DIFFERENTIAL_EVENT_STUDY.md), so no execution study of S018 was run, as the
preregistration requires. For the record:
- **The edge is far below cost.** Costs per 5-day trade are about 5.6 pips (spread, slippage, commission and
  7 × 0.5 pip swap). The historical gross signed drift was −4.0 pips, so even a perfectly executed version loses.
- **The account fit would have been acceptable.** A fixed 80-pip stop at 0.01 lot = $8.77 cash risk (within $12.50).
  Entry at 19:00 broker time is outside the 00:00-02:00 settlement window and away from typical announcement minutes.
- **Swaps are the unknown cost.** Theoretical financing is 0.02-0.47 pips per night at 0.01 lot (2023-24). It is
  smaller than the 0.5-pip charge used, but the broker's markup is unpublished.
