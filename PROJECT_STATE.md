# Current state and evidence reconciliation

## Verified / reported project facts to preserve
- Goal: profitable after-cost FX strategy, subject to FundedNext Stellar Lite nominal USD 5,000, eventually MT4. MT5 real-tick Strategy Tester and MQL5 research have also been used. Mobile-first owner; no iPhone-hosted EA.
- Prior EURUSD TradingView V1/V2 screenshots lost money; do not relabel results as profitable.
- GOLD02 historic 35 trades, 60% wins/PF 2.63 in source-reported provider economics, **not** compliant 0.01-lot $5k execution; under strict notional guard 0/35 executable in earlier analysis.
- AUDUSD H1 D05 breakout/EMA200/ATR: reported 630 trades, PF 0.83, -$150.07; reject.
- R21 development: 102 trades; one historical report +$175.40 base, +$134.60 under doubled costs. Original notional/risk gates and negative clustered-bootstrap lower bound fail; no authorization to open sealed 2014–2016 holdout. Later user-context reports claim 102/102 replay and 25/25 tests; an accessible 2026-11-18 Library `TRILLZZ_R21_RECOVERY_GATE_20261118.json` explicitly states original ZIP bytes, complete row ledger and frozen source **were unavailable to that particular audit**. These are different evidentiary levels / possibly different sessions. **Resolve using original bytes and manifests, not by choosing whichever report is more favourable.** Either way R21 has not met a funded-executable promotion standard.
- R23 risk-gated diagnostic reportedly +$33.90 base, +$8.50 doubled-cost before further disqualifying observations. R24/R25 diagnostics negative. NNFX 2025 EURUSD negative. Preserve rejection logs.
- Recent AUDUSD October 2026 quote replay ~3,373,787 rows, large spread spikes / zero-spread records. QS02 offline execution tests reportedly 28/28 passing but its diagnostic schedule lost ~$14.70. This tests a simulation harness, **not positive alpha or FundedNext fills**.
- R26 MT5 tick-value discrepancy reported (theoretical $1.00 versus snapshot $0.743389), blocking real sizing certification until independently explained against the actual symbol contract.
- Earlier provisional internal safety caps: $1,000 gross notional, $12.50 stop-risk per position, $50 daily loss, $4,850 equity floor on a $5,000 example. These are **stricter research assumptions**, not verified FundedNext requirements. They can cause **no trade** under minimum broker lot: never secretly relax them to improve returns. Validate actual lot grids, base/quote FX conversions, commission and tick-value before any change.

## Truthful status on 2026-11-19
- No demonstrated robust profitable, funded-executable, independent OOS + forward validated strategy.
- No broker authorization, live EA deployment, current terminal state, or ten-account approvals established by this package.
- Earlier backtest result counts are historical reported evidence, not reruns of original data in this scaffold.

## Immediate priority
1. Create immutable evidence inventory: raw file SHA256, source provenance, clock timezone & DST, data licence, bid/ask completeness, executions, costs, broker symbol spec.
2. Reconcile R21 source/ledger conflicts without reopening failed-hypothesis holdouts or inventing recovered bytes.
3. Define one *new, economic* strategy hypothesis with a preregistered dev/test protocol, a realistic broker-execution simulator and no leakage from contaminated periods.
4. Implement/verify MQL4 or MQL5 **only after** the strategy has cleared statistical and broker-size feasibility gates. Independently compare native EA signals/position sizes with reference Python bar-by-bar (including restarts, netting/hedging, clock rollover, stale quotes).
5. Demo forward test with authentic broker quote-side fills and immutable logs. Ask human permission before evaluation/live activation.
