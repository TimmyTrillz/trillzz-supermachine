# Next three research gates: preregistration (power-first; no returns)

Date: 2026-11-24. Model: claude-opus-5-5. Hashed in `outputs/mt5/NEXT_GATES_SEAL_SHA256.txt` before any gate number was
computed.

## Data
- **Bars:** MetaQuotes-Demo M15 bid bars (`external_data/mt5_demo/hist`, 2010-2024).
- **Time-of-day gates:** use only **2015-01..2024-12**, where the server clock is consistent (UTC+2/+3 EU rule; weekend
  edges stable). 2010-2014 shows a different weekend-edge pattern and an unverified clock.
- **Daily and weekly gates:** use 2010-2024.
- **Costs** (the MT5 bar spread field is not a cost source):
  - spreads from HistData medians by pair and session (`outputs/v12/ticks_v12/EXECUTION_COST_DISTRIBUTIONS.csv`,
    2023-24);
  - plus 0.3 pip slippage per side;
  - plus $7 per lot per side (1.4 pips per 0.01-lot round trip).

  Same BASE as all earlier gates.

**Only unconditional quantities are computed:** counts, RMS of window returns, cross-pair correlation, costs. No signal
is combined with a future return.

## Gates
| Gate | Mechanism | Window and sample | Pass rule |
|---|---|---|---|
| **G1: weekend-reopen reversal (H1 re-gate)** | H1 was BLOCKED in v12 by power (G2) and provider gaps (G3b), **not rejected on returns**. Same frozen design: \|gap\| ≥ 10 pips, entry 60 min after the reopen, horizons 4 h / 20 h | 2015-2024 weekends, 4 pairs | The v12 thresholds unchanged: N_eff ≥ 60; MDE_net + cost ≤ 0.25 × mean \|gap\| at either horizon |
| **G2: Tokyo-fix USD demand (AUD, NZD)** | Japanese importers buy USD into the 09:55 JST Tokyo fix (literature on USDJPY, Ito and Yamada; **not read this session**). Spillover hypothesis: AUDUSD and NZDUSD dip in the pre-fix window. Distinct from London-fix S003/S013 and home-hours S009 | 00:00-00:55 UTC (09:00-09:55 JST; Japan has no DST) on every weekday, 2015-2024 | MDE_net + cost ≤ **0.15 × RMS(window return)**, i.e. a required per-trade Sharpe ≤ 0.15 (generous for a calendar anomaly) |
| **G3: weekly dollar-factor reversal** | After an extreme weekly USD move (equal-weight basket of the 4 pairs), inventory and liquidity pressure partly reverses the next week. Distinct from S001 (daily own-pair momentum) and S008 (cross-sectional) | Friday close to Friday close, one basket trade per week, 2010-2024 | MDE_net + basket cost ≤ **0.15 × RMS(weekly basket return)** |

**Common rules:**
- Threshold for detection: t = 2.5 with 80% power, so MDE = 3.34 × RMS / √N_eff.
- G2: one weekday is one event; the two pairs are combined with m_eff = 2/(1+ρ).
- G3: one basket per week (N = weeks).

## Decision
A gate that passes allows ONE hypothesis to be frozen and hashed before any return is computed. A failing gate stops
that mechanism.

These thresholds are not changed after the numbers are seen.
