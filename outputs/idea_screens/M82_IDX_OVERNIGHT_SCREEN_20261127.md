# BOT-2 timing idea screen — M82 US index overnight premium

**Date:** 2026-11-27  
**Scope:** idea screen only; no historical return replay or new price data inspected. 2025+ market data not used.  
**Decision:** FAIL before a counted test. Do not build or backtest the close-to-open index CFD strategy under the current target and limits.

## Hypothesis and mechanism

The candidate was the already-proposed queue item IDX-OVERNIGHT: hold a US index CFD long from the New York cash close to the next cash open to capture the overnight equity return premium. The economic account in the literature is inventory-risk compensation: market makers absorb closing order imbalances and unwind them as overseas participants arrive. This is distinct from the previously closed intraday session-momentum rule M02, but is already present as the untested Chat 2 queue item B. M82 is used to record this idea-screen failure; it is not permission to reopen or test the mechanism.

The primary literature is Boyarchenko, Larsen and Whelan, Federal Reserve Bank of New York Staff Report 917, using S&P 500 E-mini futures through December 2020. It reports 3.6% annualized for the 16:15–09:30 ET overnight hold. The most pronounced localized window is 02:00–03:00 ET: 1.48 bp mean and 15.78 bp standard deviation, or 0.094 per-window mean/RMS. The paper attributes the drift to overnight inventory resolution and finds the drift persists in 20 of 23 years. Source: https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf

## Target and owner-limit arithmetic

The owner target is $50–$100 net per month on a $5,000 account (1–2%). The owner-set gross notional cap is $10,000. Even if the published 3.6% annualized overnight premium transferred unchanged to the CFD, its gross expected pace at the full notional cap is:

- $10,000 × 3.6% / 12 = **$30/month before spread, commission, swap, slippage, or gaps**.
- The $50 lower target would require $16,667 exposure at 3.6% annualized; $100 would require $33,333. Both exceed the $10,000 gross-notional limit.

That arithmetic is an optimistic transfer of an E-mini futures estimate to a CFD, not a CFD backtest. It already misses the target before costs. FundedNext publishes indices as tradable and challenge leverage of 1:25; its public conditions say overnight/weekend holding is allowed and index triple-swap is Friday. The public conditions page does not state an index commission in its listed fee schedule, and the symbol page refers traders to live symbol details. It says overnight/weekend positions incur swap and indices are triple-charged Friday. These costs remain unverified here: https://fundednext.com/general-rules/cfds/symbols-and-conditions

## Idea-screen power check

Use the skill's generic 1-day `cost/RMS = 0.07` proxy (not an index-specific estimate), one S&P market, 250 weekday entries/year and the allowed time-of-day sample span 2015–2024 (10 years). Because TARGET.md states more than 1,000 tested rule variations, use `tests=1000`, not the skill's example 40:

- K = 4.732
- N_eff = 250 × 10 = 2,500
- MDE = 4.732 / √2,500 = 0.0946 RMS
- S_req = MDE + 0.07 = **0.1646**, above the 0.150 ceiling
- Result: **FAILS COUNTING**, with the generic proxy; the actual index CFD cost/RMS is unresolved, so this cannot be promoted. The separate notional-cap target ceiling already fails before any costs.

The 02:00–03:00 ET subwindow has a literature mean/RMS of 1.48/15.78 = 0.094. The skill's generic 1-hour cost/RMS reference is 0.30, above the 0.15 ceiling before an MDE is added. This does not certify CFD costs; it shows that the focused one-hour form fails the available reference screen.

## Registry and constraints

- Combined register checked: M02 intraday open-to-late-session momentum, M44 same-time return persistence and M96 weekday/Friday effects are closed; the separate US close-to-open index proposal is queue item B and had no completed test row. This screen does not retest the closed mechanisms.
- Current owner risk policy: $25 risk/trade including stressed stop costs; $50 aggregate open risk; $100 daily loss; $4,700 floating-equity floor; $10,000 gross notional; $1,250 margin; lot grid 0.01/0.01 assumed until account spec. No limit was relaxed.
- Data/cost gate: no historical FundedNext SPX500/NDX100 CFD bid/ask and matching index commission/swap series are in this branch. The public site gives live symbol details separately; it does not supply a historical executable cost series here. No user-owned MT5 specification has been read.
- No new candidate return data, trade ledger, stop variant or 2025+ market data was opened or computed for this screen; the only return figures cited above are from the pre-2021 published study.

## Closeout

M82 is recorded as an idea-screen failure (0 counted tests). Queue item B is closed. The conclusion is target-economics and power failure, not proof the underlying overnight anomaly has vanished. Do not create a same-mechanism variant to work around this screen.
