# S-MT1: multi-asset weekly trend following under Sleeve C (gate + one-shot replay)

Date: 2026-11-26. Model: claude-opus-5-5.

**Owner instructions in chat:**
- "go but sameway lets work towards a winning profiitable deployable bot";
- earlier, a locked-rules backtest "shown exactly as it comes out", with a visual chart.

This file is sealed in `MT1_SEAL_SHA256.txt` before any return from this strategy, or any gate number, is computed.
Engine: `src/multi_trend.py`, mechanics-tested on synthetic data only (`tests/test_multi_trend.py`).

## Registry position and mechanism
- **New master ID M61: multi-asset time-series trend.** The mechanism is the same family as M01 (own-return
  momentum), but this universe adds metals and equity indices. That is the setting where the evidence is strongest:
  Moskowitz, Ooi and Pedersen (2012); Hurst, Ooi and Pedersen (2017, "A century of evidence on trend-following"),
  both **not read this session**.
- The FX-only monthly M01 failed its gate on power and its replay. That failure is disclosed, and this test is not
  claimed as independent of it.
- **Plain English:** markets that have risen or fallen over the past year tend to keep going a little longer.
  Proposed reasons: slow reaction to news, hedging flows and risk-managed funds. Holding several unrelated markets
  smooths the ride.

## Universe and data
- MetaQuotes-Demo M15 bid bars, `external_data/mt5_demo/hist/` (new files hashed in `hist_multi5_SHA256SUMS.txt`).
  Nothing after 2024-12-31 is read.
- **FX (2010-2024):** AUDUSD, NZDUSD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD.
- **Metals (2010-2024):** XAUUSD, XAGUSD.
- **Indices (2012-08 to 2024):** US500, US30, DE40.
- **Excluded before any return was seen, on data availability alone:** XPTUSD (no bars), COPPER (2023+), USTEC
  (2022+), UK100 (gaps), JPN225, AUS200, EUSTX50 and HK50 (2019+). The demo has no oil.

## Rules (as implemented in `src/multi_trend.py`)
**Signal:** at each week's last bar close, per symbol:
- `r52 = ln(C_w / C_{w-52})`;
- `vol` = sd of the last 52 weekly log returns;
- `score = |r52| / (vol x sqrt(52))`.
- The direction is sign(r52).

**Selection:** at the first bar at or after **Monday 10:00 server time**, walk the ranking from the highest score
down. Keep a symbol only if its **minimum lot** fits $50 planned risk at its last known close. Stop after **3
symbols**. Unaffordable symbols are skipped and logged.

**Position management:**
- A held symbol that is re-selected in the same direction is **kept**: no new cost, and the original stop and
  target stay.
- Otherwise it is closed at that rebalance bar's open.
- **Stop:** 3 x weekly vol from entry.
- **Target:** 4R.

**Size:** the largest lot on the symbol's volume grid such that both of these hold, and at least the minimum lot.
- planned risk (stop + round-trip cost) <= $50;
- total open notional <= $5,000.

**Risk:**
- SLEEVE_C via `fxlab.risk_policies` (seal-verified): at most 3 positions, $150 total risk, $100 daily, $300 overall
  (permanent shutdown).
- Equity is marked every M15 bar at the worst extreme. Execution checks the stop before the target in the same bar.

**Costs (conservative assumptions):**
| Item | Assumption |
|---|---|
| FX spread | E table, as in earlier gates (pips) |
| Metal and index spreads (price units) | XAUUSD 0.35, XAGUSD 0.035, US500 0.8, US30 3.0, DE40 2.0 |
| Slippage | 0.25 x spread per side |
| Commission | $7 per lot per side for FX and metals; $0 for indices (unverified) |
| FX carry | demo swap debits (credits counted as 0); Wednesday x3 |
| Metal and index carry | 6% a year of notional per calendar night, charged both long and short |
| Currency conversion | profit currency converted to USD at the latest FX close; HKD at a 7.8 peg (unused) |

**Period:** decisions from 2011-01-03. Indices enter only after 52 weeks of their own history. The run ends
2024-12-31, and open positions close at the last bar.

## Gate numbers (computed and reported; multiple-testing K with 32 project tests)
- Weekly RMS and mean |pairwise corr| over 2011-2024.
- N_eff = active weeks x 3 / (1 + 2 x rho_bar).
- Cost/RMS assumes a full round trip every week plus one week of carry, which is conservative.
- S_req = K / sqrt(N_eff) + mean cost/RMS.
- **Gate PASS** requires S_req <= 0.15 AND S_req <= the literature per-trade weekly Sharpe 0.4 / sqrt(52) = 0.055.

## What counts as "winning" in the replay (decided now; all four must hold)
- **W1:** no Sleeve C overall shutdown.
- **W2:** net profit after all costs > $0.
- **W3:** at least 9 of the 14 calendar years (2011-2024) net positive.
- **W4:** maximum closed-equity drawdown < $300.

A replay WIN is **still not proof**. It can only lead to a 6-month demo forward test (`trillzz-forward-test`), and it
is weighed together with the gate verdict.

## One shot
- The replay runs once and its result is published as it comes out, good or bad.
- No parameter (52 weeks, 3 vols, top 3, 4R, the universe) is changed after seeing it. A changed rule is a new
  strategy and starts at stage 1.
