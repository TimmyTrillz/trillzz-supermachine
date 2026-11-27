# M63-RA1 (gold PM-fix reversal at FundedNext-level costs): gate PASS, replay NOT WIN. M63 closed for good.

Date 2026-11-27 · model claude-opus-5-5 · seals 39422525 + RA1 fd6ad641 · `src/m63_ra1_replay.py` →
`ra1_gate.json`, `ra1_result.json`, `ra1_trades.csv`, Backtest Lab v9.

**Gate (decision cost $0.35/oz):**
- N 2,434, RMS $7.66.
- S_req **0.123** (K36) / 0.131 (K127). **PASS.**
- Sensitivity: 0.097 @ $0.15, 0.168 @ $0.69.

**Replay at $0.35/oz:** 2,433 trades (20.3 a month), win rate 47.9%.

| Measure | Result |
|---|---|
| Net 2015-2024 | **-$5,386** |
| Net 2020-2024 | -$3,129 |
| Years positive | 1 of 10 (only 2015) |
| Max drawdown | $7,610 |
| 7% stop | **hit on 2019-08-23** |
| Annual Sharpe | -0.56 |
| Random twins | beat 79.3% (95% needed); twin median -$7,828 |

**Win rules:** W1-W6 all FAIL.

**Sensitivity:**

| Cost per oz | Net 2015-2024 | Net 2020-2024 | Years positive | 7% stop hit |
|---|---|---|---|---|
| $0.15 | **-$897** | -$1,363 | 2 of 10 | never |
| $0.69 | -$12,876 | - | 1 of 10 | 2016-11 |
| $0.94 | -$18,249 | - | 0 of 10 | 2016-09 |

Note: the summary keeps counting trades after the 7% stop for information. The sealed rule (W1) treats the stop as
permanent.

**$5k Stellar Lite odds at 1% risk, about 20 trades a month (trillzz-challenge-math):**

| Within | M63 at Sharpe -0.56 | Luck (Sharpe 0) |
|---|---|---|
| 6 months | **13%** pass, 64% fail | 22% pass, 51% fail |
| 12 months | 18% pass, 79% fail | 31% pass, 65% fail |

The strategy is **worse than coin-flipping**.

**Verdict:**
- The gold-fix reversal has no edge in 2015-2024 even at the cheapest plausible cost. It made money only in 2015.
- **M63 is closed for good:** no further amendments, windows or filters. Cost was not the real problem; the effect
  isn't there.
