# OPUS_100 PROJECT AUDIT (2026-11-26)

Asked for by the owner: "audit the project now, what needs doing to reach the winning goal".
- **Code:** `outputs/code/audit_20261126.py`
- **Numbers:** `audit_findings.json` and `CONSERVATIVE_RESCORE.csv` (this folder)

## 1. Verified OK today
| Check | Result |
|---|---|
| Engine v2 unit tests | 29/29 pass |
| No-future-data test (scrambling all prices after 2024-03-01 changes no earlier signal; 90 runs) | pass |
| Trade sanity (no loss > 1.5× stop in 38,206 trades) | pass |
| Signal file schemas | 32/32 valid |
| Data files: 120 copied 2010–2024 files plus the MT5 spec export | all hashes match; no 2025+ rows |
| Six sealed files (pre-registrations, registers, ACCOUNT_C) | all seals match |
| Trial ledger | 207 rows; 100 configurations; no duplicate IDs; every row has a decision |

## 2. Problems found (most important first)

### A. ACCOUNT_C does not fully match FundedNext's funded 3% rule. **Owner decision needed.**
- **What FundedNext's page says** (risk-limits page, dated 2026-07-06, re-read today): risk is the potential loss from stop-losses **plus "realized and unrealized (Floating) losses across all trades"**, against the initial balance, at most 3% ($150) "at any given time". **No time window or reset is stated.**
- **The flaw:** ACCOUNT_C caps only **open stop risk** at $150. Under the strict reading, losses already taken count too. Example: two closed trades at −$50 each, then three new trades at $50 risk each, gives $100 + $150 = $250, which is a breach.
- **What a breach means:** it does **not** close the account. The first breach brings a warning and removes that trade's profit from the payout; the second brings a permanent cut to 1%. It would still wreck a funded account.
- **This rule applies to the funded stage.** The Stellar Lite page lists it under funded-account rules. Challenge phases use 4% daily ($200) and 8% total ($400).
- **Fix (proposed ACCOUNT_C v2; not applied, needs your yes):** the bot counts **open stop risk + floating losses + losses realised since the start of the payout cycle**, and keeps that at or below **$120**. That leaves $30 of headroom for gaps and slippage. Per-trade risk is about $40, so 3 positions fit only when no losses are banked; after losses, the bot automatically trades smaller or fewer.
- **Ask FundedNext support** whether realised losses reset per day, per payout cycle, or never. Until they answer, use the strict reading.

### B. The engine's "base" costs were cheaper than the project's own conservative standard
- **The difference:** OPUS engine base spreads are EURUSD 0.7, AUDUSD 1.0, GBPUSD 1.0, NZDUSD 1.4, with no slippage. The conservative standard (`trillzz-costs`) is 1.0 / 1.2 / 1.4 / 1.6 plus 0.3 pip slippage per side.
- **Re-score:** all 32 strategies were re-run at conservative costs, C14 and engine v2 (`CONSERVATIVE_RESCORE.csv`). **No verdict changes:**
  - only **S030** stays positive in both years and under stress: +$26.64 over 52 trades in 2 years;
  - S025 is +$24 overall, but lost money in 2024 and under stress;
  - S034: −$75; S040: −$76.
- **Out-of-time result:** S034's 2015–2022 result (+$48.57 at the old base costs) would be close to zero or negative at conservative costs. Rejected either way.

### C. S030, the only survivor, is a duplicate of a closed idea
- S030 (month-end move reverses around the London 4pm fix) is mechanism **M05**, which True Opus rejected as S013 and which is on the do-not-retest list.
- **The projects disagree, and S030 has never been tested on other years.**
- A one-off, sealed, out-of-time test of the **frozen** S030 on 2015–2022 would settle it with no new parameters. Expect a rejection: one project already rejected it, and 52 trades is a tiny sample.

### D. Past "P0 replays" counted closed P&L only
The $50 daily pause in the replays ignored floating losses (this was disclosed). A real bot must use **floating equity** for the daily and total limits, as FundedNext does. It affects no verdict.

### E. Swap assumption for the 15-year trend test
- The test used an assumed −0.5 pip per night. The real demo markups are smaller for 6 of 8 pairs and larger for AUD and NZD.
- The test lost money before any swap (−$1,690), so the verdict is unchanged.

### F. 2010–2014 broker clock not verified
- The clock is verified only from 2015. T15A used daily bars split on the broker date, so it is barely affected. The time-of-day tests already used 2015+ only.
- **Rule:** no time-of-day work on 2010–2014.

### G. Shared registry is out of sync. **Owner decision needed.**
- **Rebuild risk:** the registry's build script excludes OPUS_100 on an earlier owner instruction, so **a rebuild would delete the 3 rows added today** (M01, M59 ×2).
- **Stale fields:** `MECHANISMS.csv` still shows M01 as OPEN, and `COUNTS.json` still says 37 closed.
- **Fix:** allow OPUS_100 as a registry input, then rebuild. This writes outside this workspace, so it needs your approval.

### H. Two projects, two different risk policies
True Opus still runs Sleeve C: a 5-day minimum hold and a required 3R take-profit. OPUS_100 runs ACCOUNT_C, with no minimum hold and a 4R default. Send True Opus the same instruction if both should match.

### I. Status documents are out of date
`FINAL_STATUS.md` and `UPDATED_FINAL_STATUS.md` still describe P0 as the policy. They are kept as history. `CURRENT_STATUS.md` is now the page to read.

### J. My explanation earlier today was incomplete
- **What I said:** "$150 at risk is not the same as losing $150; the account isn't blown". The second part is right; the account is only closed at −$200 in a day or −$400 in total.
- **What I missed:** FundedNext's funded rule also counts losses already taken. Your concern was valid, and fix A addresses it.

## 3. What needs doing to reach "a winning bot" (in order)
| # | Step | Who | When |
|---|---|---|---|
| 1 | Approve ACCOUNT_C v2 (fix A) | you | today |
| 2 | Ask FundedNext support how long realised losses count in the 3% rule (draft below) | you | today |
| 3 | Sealed out-of-time test of frozen S030 on 2015–2022 (fix C) | me | today, about 1 hour |
| 4 | Build the demo EA's **risk engine**: ACCOUNT_C v2, floating-equity daily and total stops, drawdown and finish-line brakes, 2-trading-day rule, full logging. Reusable for any strategy that passes | me | today–tomorrow |
| 5 | CVM long-history route: list the free data, you approve, seal, run once | me + your approval | this week |
| 6 | Whatever passes 3 or 5 goes into the EA on the **demo**, untouched for at least 6 months, judged by pre-set rules | both | from this week |
| 7 | Only then decide about buying the challenge | you | after the demo |

**Honest bottom line:** nothing in the project is a proven winner today. The audit found no hidden winner, and no past rejection was a mistake. Two things *were* wrong, and both are now fixed or ready to fix: the risk rule (A) and the cost level (B). The fastest real progress is steps 3 and 4 today. Step 4 means a bot will be ready to run on the demo the moment a strategy earns it.

## Addendum: second audit pass, after v2 and v3 (2026-11-26, evening)
**Re-checked OK:**
- Engine tests 29/29; risk checks v3 20/20, v2 20/20, v1 8/8.
- All eight seals match, including v2 and v3.
- Ledger: 210 rows, no duplicates.
- **Item A is fixed by v3** (sealed `80b34726`). Item B is unchanged.

**New findings:**
- **K. Old documents still showed the old limits.** `FUNDEDNEXT_TARGET.md` claimed v1 matched FundedNext's 3% rule; it didn't, and a correction banner is now added. `WHAT_NEEDS_TO_CHANGE.md` and `ROUTE_TO_PROFIT_ANSWER.md` now carry superseded banners. `CURRENT_STATUS.md` is corrected.
- **L. CVM still fits v3, with less room.** At 40 per trade, the monthly stops are 280–480 pips. All 8 pairs fit, and the median chance of the stop being touched within a month is **12.5%** (it was 6% at 50). That still passes the 25% bar (`CVM_FIT_UNDER_V3.json`).
- **M. The brakes suit fast strategies, not slow ones (owner decision).**
  - **The problem:** halving the risk halves the stop distance. For a monthly strategy, that turns a 12.5% stop-touch rate into **40%** (one brake) or **69%** (both brakes). After a drawdown, the bot would mostly be stopped out by noise.
  - **Option 1:** for strategies with a hold of 5 days or more, a brake **cuts the number of positions** (3 → 2 → 1) instead of the stop width. Per-trade risk is unchanged, and total risk falls the same way.
  - **Option 2:** keep v3 as it is and accept that a slow strategy mostly sits out after a drawdown.
  - This would be v4. Nothing is changed without the owner.
- **N. The FundedNext pass-odds table assumed v1 sizing.** It must be recomputed under v3 before it is relied on.

**Roadmap after this pass** (it replaces the table in section 3; steps 1, and the v3 part of 4, are done):
1. ~~Approve the risk fix~~ → **done (v3)**.
2. Ask FundedNext support about the realised-loss window (owner; draft below).
3. S030 sealed out-of-time test (expect a rejection).
4. Demo EA risk engine enforcing v3, with no strategy logic, tested against `risk_policy.py`.
5. Owner choice on finding M (how slow strategies brake).
6. CVM long-history route: data list → owner approval → seal → one run, scored on the FundedNext pass odds under v3.
7. Whatever passes goes into the EA on the demo, untouched for at least 6 months. Then the challenge decision.

## Draft question to FundedNext support (for you to send; I won't send it)
> Hi, on the Stellar Lite funded account, the 3% risk rule counts "realized and unrealized losses across all trades". Over what period do realised losses count: per trading day, per payout cycle, or since the account started? And does a profit offset earlier realised losses? Thanks.
