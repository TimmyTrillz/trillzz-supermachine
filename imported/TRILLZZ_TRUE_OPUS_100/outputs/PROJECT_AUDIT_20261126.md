# TRILLZZ project audit, 2026-11-26

## Update: final test S-MT2 and the finish line (same day)
The rules were sealed as f19e62e0 and run once: the same trend rules as S-MT1, on a $25k FundedNext-sized research
policy, with real demo overnight fees.

| | |
|---|---|
| Result after costs | **+$1,908 over 14 years = 0.55% a year** on $25,000. This is the first positive net result in the project. |
| Before costs | +$6,131. Overnight fees cost $3,350 and trading costs the rest. |
| Years positive | 8 of 14 (the win rule needed 9) |
| Worst drop from a peak | -$3,324. The 7% stop below the start was never hit. |
| Win rules | W1 pass, W2 pass, **W3 fail, W4 fail** (0.55%/yr against the 4%/yr required). **Not a win.** |
| Statistical check | S_req 0.154 against the 0.15 ceiling: fail |
| Phase 1, by start month (rough estimate) | 59 of 156 reached +8% first, 22 hit -8% first, and 75 reached neither by the end of 2024. The median wait to pass was 26 months. |

**Finish line, agreed before the run:** a failed win rule means the strategy search on free data stops. That
applies now.

- **What the result means:** trend-following across markets has a small real-looking gross effect in this data.
  After realistic costs, what is left is too small and too uneven to build a bot on, and to fund a challenge.
- The tools, data and safety system all remain available.

## Verdict
**No strategy has shown a provable, after-cost edge, so there is nothing yet that justifies a live bot or a challenge
purchase.**
- That holds across about 72 executed tests in all TRILLZZ projects, including 5 new ones today.
- The tooling, data and safety system are now in good shape. The missing piece is still the edge itself.

## What exists now
| Area | State |
|---|---|
| Organisation | `CLAUDE.md` holds the rules and names this folder the single home. 7 skills: gate, costs, mt5, closeout, status, forward-test, plus the shared-registry lookup. |
| Data | MT5 demo M15 2010-2024 for 7 FX pairs, EURGBP, gold and silver. S&P 500, Dow and DAX from 2012-08. CFTC hedge-fund positioning 2006-2024. Every file hashed; nothing after 2024 opened. |
| Safety | P0 (the old $12.50 rules) and **Sleeve C** ($50/trade, 3 positions, $100 daily, $300 overall), seal-verified in code. In the M01 replay the $300 shutdown fired exactly as designed. |
| Engines | Sealed one-shot replays with worst-case equity marking, stop-before-target, real lot grids and currency conversion. 207 tests pass. |
| Ledger | 500 rows, append-only, failures included. |
| Visuals | Backtest Lab page (YouTube-style demo next to the honest test). |

## Today's five tests
| Test | Result | Why |
|---|---|---|
| M01 monthly FX momentum (gate) | FAIL | Too few independent bets: about 83 years of data would be needed |
| M01 replay (owner override) | LOST: -$300 shutdown in 2013-09 | Lost before costs |
| M30 hedge-fund crowding, weekly (gate) | FAIL by a hair (0.157 vs 0.150) | Realistic edges are below what 15 years can prove |
| M61 multi-asset trend (gate) | FAIL (0.159) | Same arithmetic |
| S-MT1 multi-asset trend replay | DID NOT WIN: -$283, 3/14 years positive, frozen from 2019 | Trend profit **+$212 before costs**, but overnight financing (assumed) cost $423 |
| YouTube-style demo | 19 of the 20 best-looking of 744 versions lost on new data | Picking the best past result picks luck |

## The four walls this project keeps hitting
1. **Fees kill short trades.** On an hourly hold, costs are 23-39% of the typical move.
2. **Small samples hide slow edges.** Monthly and weekly holds have low costs, but 15 years gives too few independent
   bets to separate a real edge from luck.
3. **The account is too small for the markets with the best trend evidence.** On a $5,000 account with a $50 risk
   cap, the minimum lot of gold, silver, the Nikkei, the ASX, Euro Stoxx and Hang Seng is unaffordable: there were
   1,578 skipped choices in S-MT1. After one drawdown the $300 limit froze trading for 5 years.
4. **Overnight financing is the hidden cost of holding.** It decided S-MT1. The 6%/yr rate charged in both
   directions was a cautious assumption; the real demo rates for metals and indices are **unknown**.

## What should happen next (recommendation)
1. **Do not buy a challenge.** With no proven edge, a challenge is close to a coin flip minus the fee, which is how
   prop firms earn.
2. **Get the real overnight financing rates for gold, silver, the S&P 500, Dow and DAX** from the demo, using
   SpecExport (about 10 minutes, read-only).
   - Financing was the single biggest cost in the best-looking test.
   - **Rule:** S-MT1 stays failed. Real rates would be a disclosed cost correction, not a pass.
3. **One last preregistered test, then a decision.**
   - Same trend rules, sized for a realistic FundedNext account ($25k-$50k) with FundedNext's own limits and the real
     financing rates.
   - This removes walls 3 and 4. It is a new test with its own seal and win rules.
4. **Finish line, set now:**
   - If that test fails, stop searching for strategies on free data. The honest answer is then that this route does
     not produce a bot with an edge.
   - If it passes, it goes to a 6-month demo forward test (`trillzz-forward-test`) before any money is involved.

## Housekeeping still open
- Add M61, the M30 result and today's M01 replay to the shared registry, then run closeout (handoff zip). The
  `trillzz-closeout` skill covers it.
- About 12 old handoff zips (around 10 MB each) sit in the project root. Move them to an archive folder, with the
  owner's OK.

## Update 2026-11-27: S-MT3, the cost-aware redesign (owner override)
- Sealed as d451b467 and run once on 2011-2024. The engine change was mechanics-tested on synthetic data, and S-MT1
  and S-MT2 still reproduce exactly.
- **Result: rejected.**
  - The 7% overall stop was hit on **2020-03-12** (COVID crash).
  - Net -$1,751. Gross was **-$998 before costs**, and carry was only $525.
  - 4 of 14 years were positive. W1-W4 all fail.
  - The account peaked at +$2,622 (2016-10) before the slide.
  - Phase 1 by start month: 35 passed, 61 failed, 60 neither.
- **Reading:**
  - Cutting the turnover and the carry did cut costs: carry fell from $3,350 to $525.
  - It also removed the gross profit. S-MT2's pre-cost gain came with its frequent weekly re-ranking, and does not
    survive a slower, cheaper version.
  - The likeliest explanation is that S-MT2's gross was mostly noise, not a robust trend edge.
- Per the seal, **no S-MT4 is built from these results.**
