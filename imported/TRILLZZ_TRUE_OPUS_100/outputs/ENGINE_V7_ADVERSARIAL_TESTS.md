# Engine v7 adversarial verification (v7 preserved unchanged) and engine v8

Date: 2026-11-20. Model: claude-opus-5-5.

**Files:**
- Tests: `tests/test_v7_adversarial_v8.py`.
- Full suite: `python -m pytest -q tests -p no:cacheprovider -rxX` gives **80 passed, 5 xfailed (strict)**. The JUnit
  log is in `outputs/v8/junit_all_tests.xml`.
- `src/fxlab/engine_v7.py` is byte-identical to the v7 checkpoint (sha256 `14a95f3a…`).

## 1. Properties confirmed on v7 (tests PASS)
| Requirement | Adversarial test | Result |
|---|---|---|
| Mandatory baskets execute all-or-none | Two strategies at the same time, a two-leg basket and a single, competing for $1,000: nothing is admitted, and no partial basket appears. At $2,000 all three legs are admitted | PASS |
| Signal ordering cannot create new strategies | A four-leg basket with one leg over the cash-risk budget is rejected whole under 6 random leg orders. Identical basket IDs in two strategies are not merged | PASS |
| Stop-risk admission includes spread, commission and slippage | A 119-pip stop is $11.90 stop-only (v6 would pass it) but $12.61 with costs, so it is rejected. With a zero-cost model it is $12.40 and admitted | PASS |
| Open trades remain unrealised at data boundaries | A position held past the data end is OPEN_AT_DATA_END: realised $0, positive unrealised, and it keeps occupying capacity | PASS |
| Shared positions and concurrent signals are portfolio-level | A strategy B order is rejected because strategy A's open position uses the cap | PASS |
| A stop is not a loss guarantee | A gap through a 10-pip stop: realised loss is above the admitted cash-risk estimate (in v7 and v8) | PASS |

## 2. New v7 limitations found (strict xfail: they must keep failing; v7 is not edited)
| # | Limitation | Consequence | Fixed in v8 |
|---|---|---|---|
| L1 | **Admission look-ahead:** cash risk uses the recorded spread of the **fill** bar (i+1), which is unknown when the decision is made at the close of bar i | An order could be rejected or admitted using future information. In the frozen replays this changed **no** admission under BASE costs (parity check below), but it is a causality flaw | Q2: causal spread (scheduled fill-slot assumption plus the signal bar's recorded spread) |
| L2 | **Lot size ignored in P&L:** paths are booked at 0.01 lot whatever the intent's lot size | Harmless at the frozen 0.01 size; any larger-size study on v7 would be wrong | Q3: every path is scaled by m = lots/0.01 |
| L3 | **Floating equity marked at closes only:** an intrabar dip that recovers by the close is invisible | Daily-loss and drawdown understated against FundedNext's "equity at any point" rule. Test: a 61-pip intrabar dip shows $0 daily loss in v7 and $6.18 in v8 | Q5: equity is also marked at each bar's adverse extreme |

Not a defect but a scope gap: v7 **measured** daily and overall loss and did not **enforce** internal loss stops. v8
enforces them (Q5).

## 3. Engine v8 tests (all PASS)
- **Causality and sizing:** causal admission (the counterpart of L1); P&L scales exactly with lot size (L2);
  intrabar floating loss is measured (L3).
- **Daily stop:** a floating daily-stop breach liquidates everything, with the realised loss beyond the stop
  (overshoot reported). New orders are blocked for the rest of the broker day and accepted on the next day.
- **Overall stop:** the $150 overall stop is permanent.
- **Realised gap loss:** a realised gap loss that breaches the daily stop with nothing left open still halts the day,
  under the default policy. The admitted risk was $11.05 and the realised loss about −$56.
- **Stop-risk caps:** the $25 aggregate cap rejects a third $8.71 position. Under the registered policy, a 1-lot order
  is rejected first by the $12.50 per-trade budget, and then by the $25 aggregate cap.
- **Baskets:** a four-leg basket is rejected whole at $1,000 and admitted whole at $5,000. The decision is identical
  under 5 shuffles and under swapped symbol prices or labels.
- **Allocation:**
  - A unit that cannot fit even alone is rejected for its own reason and does not drag down a feasible unit at the same
    time. v7 rejected both.
  - A genuine joint conflict still rejects all units.
- **Capacity release:** capacity is released at the close of the exit bar, not one slot later.
- **Reporting and sizing:** notional, margin (notional/leverage) and stop-risk are reported separately. RISK_BUDGET
  sizing picks m = floor(12.50/4.71) = 2, and an open position stays unrealised.

## 4. Parity diagnostic: v7 vs v8 with v8's new protections switched off (`outputs/v8/PARITY_V7_V8.csv`)
| Strategy | v7 executed / $ | v8-parity executed / $ | Admission differences and cause |
|---|---|---|---|
| S001 | 43 / −30.94 | 44 / −54.83 | 8 admitted only in v8 (capacity released at the exit bar, or the alone-first rule); 7 knock-on |
| S002 | 34 / −13.94 | 93 / −31.35 | 59 v8-only: EURUSD and GBPUSD singles that cannot fit alone no longer veto co-timed AUDUSD and NZDUSD orders |
| S005 | 152 / −21.22 | 179 / −45.67 | 42 v8-only, 15 knock-on |
| S006 | 654 / −158.89 | 754 / −196.94 | 164 v8-only, 64 knock-on |
| S008 (invalid file) | 3 / +9.36 | 4 / +18.50 | 1 v8-only |
| S010 | 139 / −32.24 | 163 / −38.11 | 24 v8-only |
| S012 | 6 / −9.23 | 15 / −14.06 | 9 v8-only |
| S003, S007, S009, S011, S013 | identical | identical | 0 |

**No difference came from L1 (causal spread).** All differences come from v8's corrected capacity mechanics, which
were preregistered before the replay. v7's conflict rule was stricter than necessary: an order that could never fit
vetoed others at the same time. The extra admitted trades are mostly losers, so v8's corrections do **not** flatter
any strategy.
