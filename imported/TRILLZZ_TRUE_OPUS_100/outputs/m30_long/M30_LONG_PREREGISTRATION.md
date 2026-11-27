# M30-LONG: fade speculator crowding, weekly, 1986-2024 (gate + replay rules, power-first)

Date: 2026-11-27. Model: claude-opus-5-5. Sealed in `M30_LONG_SEAL_SHA256.txt` before any number is computed from
these data.

**Owner, in chat:** "Just try it" in reply to a prompt approving:
- the CFTC legacy COT (1986-2024) and Federal Reserve H.10 (to 2024) downloads;
- this gate.

Downloads are hashed in `external_data/raw/cftc_legacy/MANIFEST.csv` and `external_data/raw/fred_h10_long/MANIFEST.csv`.

## Disclosure
- **M30** (fade leveraged-fund crowding, weekly) **FAILED** its gate on 2010-2024 (sealed 66637ea9): S_req 0.157 vs
  0.150, the narrowest miss in the project.
- **The only intended change is longer history.** Under the project finish line, new data is a legitimate reason to
  re-gate.
- **Unavoidable data differences:**
  - **Positioning category:** the legacy report has no "leveraged funds" category before 2006, so this test uses
    **non-commercial** (large speculator) positioning, the closest long-history equivalent.
  - **Prices:** Federal Reserve noon rates, not broker bid bars.
- Counted as test **#35**.

## Mechanism (unchanged from M30)
When speculators are unusually heavily positioned in a currency, few new buyers or sellers remain, and unwinding
pushes the price against the crowd over the following week(s). References, **not read this session**:
- Tornell and Yuan (2012), JFM;
- Klitgaard and Weir (2004), NY Fed.

## Data
**Positioning:**
- CFTC legacy futures-only reports, `As of Date in Form YYMMDD` <= 2024-12-31.
- `x = (Noncommercial Long - Noncommercial Short) / Open Interest (All)`.

**Contract codes:**

| Currency | Code |
|---|---|
| AUD | 232741 |
| NZD | 112741 (from 1999) |
| GBP | 096742 (from 1988) |
| JPY | 097741 |
| CHF | 092741 |
| CAD | 090741 |
| EUR | **094741 (Deutsche mark) up to 1998-12-31, then 099741 (Euro FX) from 1999-01-01**, spliced into one series |

- Reports were every two weeks before about 1992. The latest available report is always used.

**Prices:** H.10 daily noon buying rates:
- DEXUSAL (AUDUSD), DEXUSNZ (NZDUSD), DEXUSUK (GBPUSD), DEXJPUS (USDJPY), DEXSZUS (USDCHF), DEXCAUS (USDCAD);
- EURUSD = DEXUSEU from 1999. Before 1999 the proxy is 1/DEXGEUS (USD per DEM); returns are spliced.
- **Weekly price** = the H.10 rate on the Tuesday, or the last available day before it.

**Hard cutoff:** nothing after 2024-12-31 is read. Any 2025+ row makes the scripts refuse.

## Signal (identical to sealed M30 except the data above)
- `z` = (x - mean) / sd over the trailing **156 reports**, current one included. At least 156 reports are needed.
- The report as of Tuesday t is acted on at the weekly price of **Tuesday t+7**, and held one week to Tuesday t+14.
- **Trade selection:**
  - each week, take the currencies with |z| >= 1.0, then the **3 with the largest |z|** (ties in the order AUD, NZD,
    EUR, GBP, JPY, CHF, CAD);
  - fade the crowd: z > 0 means sell the currency against USD, z < 0 means buy it;
  - pair mapping as in M30 (XXXUSD for EUR, GBP, AUD, NZD; USDXXX for JPY, CHF, CAD).

## Gate (unconditional only: no signal x future return)
- **Per pair:**
  - RMS of the weekly (Tuesday-to-Tuesday) log return over all weeks with a tradable report;
  - mean |pairwise corr| (rho_bar).
- **COT-only counts:** n_w = number traded per week.
  - N_eff = sum over weeks of n_w / (1 + (n_w - 1) x rho_bar).
- **Cost per trade:** today's conservative retail costs (as in M30):
  - spread (E table: EURUSD 1.0, AUDUSD 1.2, GBPUSD 1.4, NZDUSD 1.6, USDJPY 1.0, USDCHF 1.5, USDCAD 1.5 pips);
  - slippage 0.3 pip per side;
  - C14 commission ($0.14 per 0.01-lot round trip);
  - 7 demo swap charges (debits only, averaged over long and short).
- **K** = z(1 - 0.05/35) + 0.8416.
- **S_req** = K / sqrt(N_eff) + mean(cost / RMS).
- **PASS, all of these:**
  - **P1:** S_req <= 0.150.
  - **P2:** N_eff >= 300.
  - **P3:** the median P(Sleeve C $50 stop hit within a week) <= 25%.
- **Decision:** a PASS allows the replay below, **only after the owner says so in chat**. A FAIL closes M30 for
  good: no further variants.

## Replay rules (frozen now; run only on owner approval after a PASS)
- **Position:** 0.01 lot per selected pair per week, at the weekly entry price, exiting at the next week's price. There
  are no intraweek stops, because daily H.10 data cannot fill them honestly. Costs as in the gate.
- **P&L:** USD at 0.01 lot (USD-quote pairs at $0.10 per pip; USD-base pairs converted at the exit price).
- **Random twin:** 1,000 replays with the same weeks, same pairs and same trade count, but random directions (seed
  20261127).
- **Periods:** all weeks from the first with >= 156 reports (about 1992) to 2024-12. Sub-period: 2010-2024.

**Win criteria (all must hold):**
- **W1:** net profit after costs > $0 over the full period.
- **W2:** beats the random twin; at least 95% of twins have lower net (one-sided p <= 0.05).
- **W3:** at least two-thirds of full calendar years are net positive.
- **W4:** the 2010-2024 sub-period is also net positive, so the edge is not only in the old years.

**What a WIN means:**
- Candidate only. Next comes either a demo forward test or the one-time 2025+ exam, chosen by the owner beforehand.
- It would be a *second, independent* candidate next to CVM (which uses rates, value and momentum, not positioning).
- Thresholds are not changed after any number is seen.
