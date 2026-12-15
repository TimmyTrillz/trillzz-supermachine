# Errata v1: the "$64 per year", "about six years to $400" and "Sharpe 6+" claims

Date: 2026-11-20. Model: claude-opus-5-5. This errata **supersedes the wording** in:
- `outputs/v7/V7_PORTFOLIO_DASHBOARD.html`;
- `outputs/NEXT_RESEARCH_PRIORITY.md`;
- `outputs/UPDATED_FINAL_STATUS.md` (v7 version, archived in `outputs/archive_pre_v8/`);
- `outputs/S011_FUNDED_ACCOUNT_FEASIBILITY.md` §2.

Those files are preserved unchanged as historical records. Reconstruction scripts: `src/feasibility_v7.py` (original)
and `src/position_sizing_feasibility.py` (this check).

## 1. Exact reconstruction
**$64 per year** (AUDUSD; NZDUSD gives $59.5):
- daily close-to-close standard deviation, 2023-2024 broker days: **39.93 pips** (520 trading days, i.e. 260 a year);
- annualised: 39.93 × √260 = 643.9 pips;
- × $0.10 per pip at 0.01 lot = **$64.39**.

**About six years to $400:** years = $400 ÷ (SR × $64.39). At SR = 1 this is **6.2 years**; at SR = 0.5, 12.4 years
(NZDUSD: 6.7 and 13.4).

**"Sharpe 6+" in one year:** SR = $400 ÷ $64.39 = **6.2**. The v7 feasibility table gives 6.34 for 1-day holds,
because it assumes 250 rather than 260 trades a year.

**Assumptions behind all three numbers:**
1. The P0 $1,000 ceiling, so only one 0.01-lot AUDUSD or NZDUSD position at a time.
2. The position is held **every trading day** (100% time in the market).
3. Volatility is constant at its 2023-2024 level.
4. A Sharpe ratio defined on that position's own dollar volatility, with no compounding.
5. No account for the chance of hitting a loss limit first.

## 2. What the numbers mean, and three quantities that must not be confused
| Quantity | AUDUSD, 0.01 lot, 2023-2024 | Meaning |
|---|---|---|
| **Volatility** (1 standard deviation of one year's P&L if always held) | **$64/yr** | How wide the range of *outcomes* is. Not a profit, not a loss, not a "move" |
| **Absolute price travel** (sum of \|daily moves\|) | **$793/yr** (mean \|daily move\| 30.5 pips) | How far the price wanders. No strategy can capture it all, because direction is unknown in advance |
| **Expected return / realised profit** | Unknown; it requires an edge. Buy-and-hold AUDUSD 2023-24 net change: **−617 pips (−$62 over two years)** | What a strategy actually earns. Every frozen strategy's risk-compliant realised P&L was ≤ $0, except invalid or artifact rows |

## 3. Corrections
| # | Original wording (location) | Problem | Corrected statement |
|---|---|---|---|
| E1 | "Even a position held every single day only moves about $64 a year" (v7 dashboard) | Calls volatility a "move". The price travels about $793 a year at 0.01 lot | "A 0.01-lot AUDUSD position held every day has a one-year P&L standard deviation of about $64. That is the typical size of a year's *outcome*, positive or negative, not its expected profit." |
| E2 | "~6 years to an 8% target, even with a strong strategy" (v7 dashboard) | Hides its conditions: P0 ceiling, 100% exposure, SR exactly 1, no loss-limit risk. "Strong" is undefined | "Under the $1,000 ceiling, at 0.01 lot, fully invested, a strategy with an annual Sharpe of 1 would expect about 6 years to earn $400, if its edge held that long. Under P1/P2 the same strategy would expect about 2.5-3.7 years, because the $12.50 per-trade budget, not the ceiling, then binds (POSITION_SIZING_FEASIBILITY.md). Even then, the chance of reaching $400 before the internal −$150 stop *within one year* is only about 1-10%." |
| E3 | "An 8% target would need an annual Sharpe of about 6+ in one year" (UPDATED_FINAL_STATUS v7, NEXT_RESEARCH_PRIORITY) | Correct only under P0. Presented as if general | "Under P0, about 6.2; under P1/P2 about 2.5-3.7 for hypothetical 1-hour to 1-day strategies. Both are far above the 0.5-1 typical of documented FX strategies." |
| E4 | "At 0.01: about $63/year means ~6.3 years to reach Phase 1's $400 at the observed rate" (S011_FUNDED_ACCOUNT_FEASIBILITY §2) | This $63 is S011's **realised P&L per year** ($127.11 ÷ 2), a different concept from the $64 **volatility**. The near-equality is a coincidence. S011's figure was later corrected ($122.60 in v4) and the basket is not executable under P0 (v7) or under the $25 aggregate cap (v8) | "S011's historical realised rate was about $61-63 a year at 0.01 lot per leg, before execution constraints. It is not achievable under the risk policy and is not evidence of future income." |
| E5 | "Only 1 AUDUSD or NZDUSD position can be open at a time" (v7 dashboard) | True only under P0 at 0.01 lot. Not a FundedNext rule | "Under the internal $1,000 ceiling (P0), only one AUDUSD or NZDUSD 0.01-lot position fits. FundedNext itself sets no fixed lot cap." |
| E6 | "0 strategies profitable inside the limits" (v7 dashboard) | S008 showed +$9.36 in v7 and +$18.50 in v8, both from an invalid one-leg file | "No *valid* strategy is profitable inside the limits. S008's positive figure comes from an invalid signal file (S008_PAIR_INTEGRITY_AUDIT.md)." |
| E7 | "the frozen policy makes an 8% target infeasible" (v7 status) | Attributed the infeasibility to the notional ceiling alone | "Two internal limits make an 8% target slow even with real edge: the $12.50 (0.25%) per-trade budget and the ceiling. The ceiling decides only *which* trades can execute; the per-trade budget decides *how large* they can be." |
| E8 | FEASIBILITY_TABLE.csv columns `implied_annual_sharpe_needed` and `years_to_400_if_annual_sharpe_1` | Numerically identical by construction (years at SR 1 = SR needed for one year). Not wrong, but redundant | Kept as is; noted here |

## 4. What remains true
- Under the internal policy no valid frozen strategy has positive expectancy. Projections from historical P&L are
  therefore not meaningful ("never" in RISK_COMPLIANT_REPLAY.csv).
- Projections are conditional arithmetic, not forecasts or income. Historical development-data results do not predict
  the protected 2025-2026 period, which remains unopened.
