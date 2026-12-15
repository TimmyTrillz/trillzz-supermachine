# v15 execution-cost reconciliation: commission basis

21 November 2026, claude-opus-5-5. This is accounting only: no new strategy, no optimisation, no trading, no spending, no risk-policy change and no holdout access.
- All 55 original inputs are byte-identical to the v14 provenance.
- Corrected figures live only in this folder.

## 1. What the broker actually states
The official Symbols & Conditions page (https://fundednext.com/general-rules/cfds/symbols-and-conditions, read 2026-11-21) says:
- **Stellar Lite:** "$7 on Forex and Oil" and "Commission charged per side, fixed by account model".
- **Other models:** Stellar 1-Step / 2-Step $5, Instant $7.
- **Leverage:** Stellar Lite forex 1:100 in both the challenge and funded stages.

**Not stated on that page:** the lot basis (per standard lot is the convention, not quoted text), USDJPY or any per-symbol row (it points to a separate Symbols page), and the page date.

**Applied here:** only the Stellar Lite schedule, read as **$7 per standard lot per side**. That is $0.07 per side, or **$0.14 per round trip at 0.01 lot**. No other account's terms are assumed. **The lot basis remains unverified** until the account's MT5 symbol specification or a real trade confirmation shows it.

## 2. Where each engine stood (`commission_trace.csv`)
| Engine | As implemented | vs official $0.14 RT |
|---|---|---|
| Opus engines v1–v8 | `commission_usd_rt` = $0.07 BASE / $0.10 STRESS per round turn per 0.01 lot | Understated by $0.07 / $0.04 |
| Opus v11 regression and carry v11 | Already ran a $0.14 RT variant | Matches |
| Arena A1, D1, D2-01..19 (`FEE=.07`) | $0.07 per **round trip**, also inside the $12.50 risk check | Understated by $0.07 |
| Arena D2-20 | $0.07 per **leg** (2 legs per week) | Understated by $0.14 per week |
| Arena pip-cost proxy (2.4 / 4.1 pips) | Includes a 0.7-pip fee | Corrected to **3.1 / 4.8 pips** |
| **X1 Stage 0** | **$0.07 per side × 4 lot-sides = $0.28 per cycle** | **Matches. No correction** |

Because commission is subtracted after the price path, the correction is exactly −$0.07 per 0.01-lot round trip. Opus v11's frozen rows confirm this: S003 −$145.04 over 2,072 trades = −$0.0700 each. No Arena trade sat close enough to the $12.50 risk boundary to be refused under the higher fee.

## 3. X1 fill-by-fill audit (2016 medians; `x1_fill_audit.csv`)
Mid 112.17. 1 pip = 0.01 JPY. 0.01 lot = USD 1,000, so **$0.0892 per pip**.

| Fill | Action | Half-spread | Slippage | Commission |
|---|---|---:|---:|---:|
| 09:50 JST | BUY 0.01 at ask | 0.275 pip | 0.10 | $0.07 = 0.785 pip |
| 09:55 fix | SELL 0.02 at bid (close long + open short) | 0.500 | 0.20 | $0.14 = 1.570 |
| 10:00 JST | BUY 0.01 at ask (close short) | 0.300 | 0.10 | $0.07 = 0.785 |
| **Total (2 round trips)** | | **1.075** | **0.40** | **$0.28 = 3.140** → **4.62 pips** |

- **The arithmetic is correct.** Each round trip pays one full spread (two half-spreads), and commission is charged on 4 lot-sides.
- The sum of medians (4.62) differs slightly from the median of per-day sums reported in Stage 0 (4.69).
- **The paper's gross move** is 1.8 bp, which is 2.02 pips at this price.
- **Cost / gross:**
  - **2.29** under the official per-side reading;
  - **1.51** even under the old Arena $0.07-per-round-trip assumption.
- **X1 stays REJECTED under either reading.** There is no independent reason to revisit its gate, and it was not re-optimised.

## 4. Which earlier results change (`corrected_arena_results.csv`, `corrected_opus_results_from_v11.csv`)
- **Every Arena and Opus net result falls by $0.07 × the number of round trips.** For high-turnover strategies this is large: S006 −$175, S003 −$145, S009 −$145, D2-06 −$35.
- **Sign flips (base):**
  - **S012** goes from +$2.22 to **−$7.23**;
  - **D2-15** goes from +$0.09 to −$0.61;
  - **D2-16** goes from +$2.71 to −$0.51;
  - **D2-18** goes from +$0.54 to −$0.51.

  All four were already rejected (on validation or stress), so no decision changes.
- **Decisions:** none change, because rejected results only get worse. The confidence intervals of the INCONCLUSIVE screens were not recomputed; their point estimates shrink as shown in §5.
- **Shared P0 account (v14):**
  - all 23 strategies: the $150 shutdown now comes earlier, on **2023-09-29** (base) instead of 2024-04-08, and on 2023-07-04 (stress);
  - the 6 non-rejected screens: **+$18.78 base / +$11.44 stress** (was +$23.05 / +$15.71).
- **N7:** −0.008%/yr. Negligible; still UNDERPOWERED_UNRESOLVED.
- **Selection gate:** the cost threshold rises to 1.5 × 3.1 = 4.65 pips. That only strengthens the earlier DO_NOT_RUN decisions.

## 5. Implications for the historical positive-looking candidates
| Candidate | Before → after (base) | Effect |
|---|---|---|
| S011 (research only) | +$122.60 → **+$118.12** (64 legs) | −3.7%. Commission is not its problem; non-deployability (≈$3.6k gross notional) and weak statistics are. Unchanged |
| S008 (invalid result) | +$53.08 → +$44.61 | Still INVALID |
| S003 / S005 / S006 (positive only before costs) | Cost per trade rises 2.4 → 3.1 pips vs a gross of 0.84 / 0.96 / 0.05 pips | The gap widens. Unreachable |
| D2-02 (PIT defect) | +$33.67 → +$29.68 | Still not evidence |
| D2-03 | +$15.62 / +$11.18 → **+$12.68 / +$8.24** | Still inconclusive (42 trades) |
| D2-10 | +$6.25 → +$5.34 | Still inconclusive (13 trades) |
| D2-19 / D2-04 | +$5.42 → +$5.21 / +$2.83 → +$2.76 | 3 and 1 trades |
| D1-B | +$2.70 / +$1.17 → +$2.07 / **+$0.54** | 9 events |
| D1-F, D2-05 | +$3.94 → +$1.28; +$0.70 → +$0.07 | Already rejected on stress |
| S019 carry | Opus v11 already reported the $0.14 case | Unchanged: research only |

**Net effect:** nothing that was rejected comes back. Every remaining positive-looking item gets smaller, and the most cost-sensitive ideas move further from viability.
- Under the official schedule, a 0.01-lot round trip costs about **3.1 pips** (base) all-in, before real spreads are verified.
- Any future intraday mechanism therefore needs a **measured gross edge well above about 4–5 pips per trade** to clear a 1.5× cost margin.

## 6. Still unverified before any future programme
- The commission **lot basis** (MT5 spec or trade confirmation).
- Actual Stellar Lite spreads by symbol and hour.
- Swaps and the server timezone.
- USDJPY / AUDUSD / NZDUSD minimum lot and step.

Until these are read from the account itself, every cost here is an assumption anchored to the published schedule, not broker-verified execution.

```powershell
& "C:\Users\joshp\ClipForgeAI\.venv\Scripts\python.exe" -I C:\Users\joshp\Downloads\workspace-01a1fae7-9df0-745d-99b4-d6786a0e1f6a\trillzz_cost_reconciliation_v15\correct_costs.py
```
