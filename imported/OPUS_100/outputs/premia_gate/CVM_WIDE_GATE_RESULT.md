# Gate CVM-WIDE (more currencies): FAIL on limits, 2026-11-27 (gate only, no returns)

- **Registry:** a new configuration of M61 (CVM), not a new mechanism. **M = 103**, so K = z(0.05/103) + 0.84 = **4.14**.
- **Inputs:**
  - the 2026-11-26 MT5 demo spec export;
  - FRED series pages (read-only);
  - literature-typical monthly volatilities, **not computed from data** (no data for these currencies is on disk).
- **Not touched:** the demo forward test.

## Candidates on the demo with Federal Reserve H.10 data (12 USD pairs)
**Usable (6): NOK, SEK, ZAR, SGD, INR, BRL**

| Currency | FRED series | Swap markup (USD per month, 0.01 lot) | Markup / monthly move | Stop touched in a month at $40 | Interest-rate data |
|---|---|---|---|---|---|
| NOK | DEXNOUS | $0.54 | 1.8% | ~18% | IR3TIB01NOM156N ✓ |
| SEK | DEXSDUS | $0.14 | 0.5% | ~18% | IR3TIB01SEM156N ✓ |
| ZAR | DEXSFUS | $0.86 | 1.9% | **~37%** | IR3TIB01ZAM156N ✓ |
| SGD | DEXSIUS | $0.83 | 5.5% | ~1% | not on FRED/OECD (MAS needed) |
| INR | DEXINUS | $0.13 | 0.9% | ~1% | **IR3TIB01INM156N does not exist** |
| BRL | DEXBZUS | $0.51 | 1.1% | **~37%** | not checked |

- **Monthly moves** are typical values: NOK/SEK 3%, ZAR/BRL 4.5%, SGD/INR 1.5%. Stop touch uses a random-walk approximation.
- **Spreads for exotic pairs are unknown** (not in the export). The usual retail spreads are several times the majors'.
- **Licences:** H.10 public domain; OECD citation required.

**Excluded (6):**
- **HKD and DKK:** pegged to USD and EUR, so they add nothing.
- **CNH and KRW:** the demo shows 0 swap, which is unreliable.
- **MXN:** the demo pays swap on both sides, an anomaly.
- **THB:** a swap markup of about $6.5 a month, about 30% of a monthly move.

## Power: why more currencies don't help under your limits
| Case | Required per-trade Sharpe |
|---|---|
| 14 years (MT5): current 7 currencies (breadth 2.84) | 0.190 |
| 14 years (MT5): wider universe | **0.184** (breadth capped at 3) |
| 49 years (FRED): current | 0.101 |
| 49 years (FRED): wider | **0.099** (capped at 3) |
| 49 years (FRED): wider, *if* positions were not capped (m_eff ≈ 4.5) | 0.081 |

- **Positions are the limit, not currencies.** ACCOUNT_C v5 allows at most 3 positions, and the 120 danger total fits only about 2 slow trades in practice (three £40 trades use all of it). So extra currencies cannot add independent bets: breadth goes from 2.84 to 3.0, only a 2–3% gain.
- **Some extra currencies make things worse.** The high-volatility ones (ZAR, BRL) would have their $40 monthly stop touched in about 37% of months, above the 25% bar.

## Verdict: FAIL
**Reason:** limits, not costs. The binding constraint is the number of positions an account of this size can hold at 0.01 lot with monthly stops.

**What would have to change:**
1. **More simultaneous positions.** That needs a larger danger total, which means a larger account. FundedNext's funded rule is 3% of the account: $150 on $5k, $300 on $10k, $750 on $25k. This is an owner decision about account size, not a research result.
2. **Or a higher edge per trade rather than more trades.** One untested idea: picking the 3 strongest currencies from a wider list might give stronger signals ("selection quality"). The gate's power formula cannot credit this. It could only be shown by a new sealed backtest (M = 104) on free FRED history, and that is weak justification on its own.

**No downloads requested.**
