# Issue #19 — prospective macro surprise source gate (2026-11-24)

**Decision: economics research only. NO authenticated pre-release consensus vintage, NO market-event backtest, NO validated alpha, NO funded or live trades.**

## What the real one-day data actually showed

On 2026-11-23, the owner reported 261,385 original AUDUSD MetaQuotes-Demo callbacks SHA256 `170539b7a5028daa3e37f8db6fd8541cb42c7ca8e03073a97daead01b73d0900`. Under scheduled hourly 0.01-lot trades, **always long and always short lost in all 9 combinations** of 5/15/60-minute holds and 0/1/2-pip additional slippage per side, after observed Bid/Ask and provisional $0.14 round-trip commission. At 60 minutes with 2-pip-per-side stress: 22 eligible slots, always-long −$12.67, always-short −$12.93, **hindsight-only direction/opt-out +$4.50**. Hindsight is *not* a tradeable forecast. Selecting 60 minutes after looking at this one day is a preregistered engineering design choice for NEW future events, not an independent optimum or proof of future event-day capacity. V2/V3 native EA remains frozen.

## Source-verified future event and compliance

- Official BLS 2026 schedule: November **core CPI monthly** data are due **December 10, 2026, at 08:30 Eastern = 13:30 UTC**. https://www.bls.gov/schedule/2026/12_sched.htm?view=full . Source release page https://www.bls.gov/news.release/cpi.htm . Agency schedule may change; reverify.
- FundedNext news-trading policy updated Nov 2026: **challenge accounts exempt from the News Reward Share Rule**; on qualifying FundedNext funded accounts, **5 minutes before and after** relevant high-impact news, only **40% of positive trade profits counted**, while **100% of losses count**. Both entries/exits including pending stop/TP orders can be affected. https://help.fundednext.com/en/articles/10701447-is-news-trading-allowed-at-fundednext . Our planned post-release entry window is **T+6 to T+8 minutes**, and any near-simultaneous high-impact release blocks the simulated trade. This is not a way to circumvent any actual account restriction; reverify account rules before deployment.
- FundedNext official Stellar Lite FAQ: 8% Phase-1 and 4% Phase-2 targets, firm daily 4%/max 8% risk and account-specific EA/add-on provisions. https://help.fundednext.com/en/articles/17253939-stellar-lite-account . **Internal protection is stricter**: $12.50/0.25% trade risk, $50 daily pause, $4,850 equity floor, $1,000 notional cap, one position.
- Trading Economics says it offers point-in-time economic-calendar snapshots plus survey consensus, but **we have NOT authenticated access or obtained a verifiable as-of forecast snapshot**. https://tradingeconomics.com/api/calendar.aspx . A hindsight calendar row is NOT acceptable pre-release forecast evidence.
- Cleveland Fed publishes a free daily CPI nowcast https://www.clevelandfed.org/our-research/indicators-and-data/inflation-nowcasting ; it is a MODEL NOWCAST, **NOT a survey-consensus forecast**, and therefore is forbidden as a silent substitution into this preregistered hypothesis.

## Completed code

- `research/macro_pit_gate.py`: fail-closed, no-order validator for original pre-release forecast timing/hash/provenance, independently evidenced UTC clock mapping, official release timing, BLS actual, at least 6 minutes post-release, 0.8-pip maximum executable spread, actual ±0.10 percentage-point core CPI monthly surprise, 40-pip stop, 60-minute fixed exit, $1,000 notional, and $0.14 commission. Modelled **2-pip slippage each side + 20-pip gap buffer** requires $6.54 worst-case per-trade reserve, **not** the frozen V3 baseline's $6.20. V3 is NOT updated; any future executable EA requires independent prospective risk engineering. The gate emits only a hypothetical *research signal*, never an order or proof of an eligible fill.
- `tests/test_macro_pit_gate.py`: 18 deterministic synthetic regressions **executed locally and all passed** (see evidence file); fake provider/forecast and actual fixtures are marked examples, not real snapshots.
- `research/macro_cpi_registration_20261124.json`: one-event pre-registered mechanism and controls. **No outcome from Dec 10 was available at registration**.

Run locally in the repository root:

```powershell
python -B -m unittest tests.test_macro_pit_gate -v
python -B -m research.macro_pit_gate
```

The second command produces a hard arithmetic event-throughput table with **no forecast or event backtest**. Only when a legitimate *original* forecast source file and pre-release archived Git commit have been independently authenticated should a private forecast metadata JSON be supplied. Do not invent placeholder timestamps, hashes or data.

## Decisive evidence requirement

First find an authorized provider for genuinely point-in-time core CPI **survey consensus**, and capture original source bytes at least **one hour before** the 2026-12-10 scheduled release. Record URL, provider published time, timestamped retrieval, SHA256, git commit creation prior to release, and exact metric/units. Separately establish actual server-to-UTC clock offset from independent observation. **If either cannot be established, this proposal is DATA_UNAVAILABLE and the signed-surprise signal must be blocked.** No external-provider login workaround or paid purchase.

One monthly CPI event gives at most **12 events/year**; at 0.01 lot = $0.10/pip and a $400 target that implies **333.33 net pips per event if all 12 win**. Stronger absolute hurdle if many release surprises fail the gate. Even a positive handful of release days cannot establish confidence bounds or challenge-passing capacity. For statistical inference, event DAYS (not 261k ticks) are independent units. No parameter search on protected 2014–16 or 2021+ historical alpha data, no live orders, no funded connection.
