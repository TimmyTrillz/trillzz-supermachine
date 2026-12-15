# Next research priorities (after the v8 risk-policy audit)

Date: 2026-11-20. Model: claude-opus-5-5. This file supersedes `NEXT_RESEARCH_PRIORITY.md`, which is kept.

**Standing status:** S011 RESEARCH ONLY; S017 REJECTED; S008 REJECTED (now on corrected evidence). No historical
strategy is promoted.

**Download status:** nothing has been downloaded. Every source below needs the owner's approval before download.

## 1. What the audit implies for research
1. **Edge, not policy, is the bottleneck.** Every valid frozen strategy is ≤ $0 under P0, P1 and P2. Several are
   positive *gross* (S003 +$174, S005 +$88 under P1) but negative after costs. Changing the ceiling changes which
   losses execute, not whether there is an edge.
2. **The $12.50 per-trade budget favours stops under about 113 pips** (at 0.01 lot) and short-to-daily horizons.
   Short horizons pay proportionally more cost: about 24% of a 1-hour standard deviation versus 5% of a 1-day one.
   The workable region is **holds of roughly 4 hours to 3 days, with stops of 30-110 pips**.
3. **Statistical power is the second bottleneck.** Two development years hold about 500 daily observations per pair.
   For slow macro signals (monthly policy or commodity changes) that is only about 24 independent observations.
   A hypothesis should therefore be **pre-tested on long free official daily FX history before 2022**, then confirmed
   once on the workspace M15 2023-2024 data, and only then considered for the protected holdout.
4. **Account fit:**
   - Avoid entries in the 00:00-02:00 settlement window.
   - Avoid same-direction multi-pair exposure, which the firm's one-sided-betting rule restricts. This includes pure
     "short USD everything" baskets.
   - Avoid opening or closing inside ±5 minutes of high-impact news in the funded stage.

## 2. Ranked hypotheses (genuinely distinct mechanisms; none implemented or tested yet)
| Rank | Hypothesis | Mechanism and evidence | Data needed (free, official) | Power and cost fit | Main risks |
|---|---|---|---|---|---|
| 1 | **H1 Rate-differential momentum (daily):** trade XXXUSD in the direction of the recent *change* in the 2-year (or policy-rate) differential | Exchange rates respond to changes in expected policy paths (uncovered-interest-parity deviations). Distinct from S001 price momentum: the signal is rates, not prices | US: Fed H.15 / FRED (Treasury 2y, fed funds target). AU: RBA F1/F2. EU: ECB key rates and yield curve. UK: BoE Bank Rate and yield database. Long daily FX for pre-testing: Fed H.10 (FRED DEXUSAL, DEXUSEU, DEXUSUK, DEXUSNZ) | Daily signals, holds of 1-5 days, 30-110 pip stops: fits the budget and costs are about 5% of 1-day volatility. Pre-test 2000-2021 gives about 5,000 observations | Foreign 2-year yields: ECB/BoE series need checking. RBNZ pages refused automated access (HTTP 403), so the NZD rate source is unverified |
| 2 | **H2 Carry with explicit swap realism** | The best-documented currency premium (Lustig-Verdelhan; Menkhoff et al.). Return comes partly from swaps | Policy rates as for H1. **Broker swap rates for Stellar Lite: not published in readable text**, so they would have to be read from a platform symbol specification (owner action, possibly needing an account) | Slow (monthly) signal; low power within 2023-24. In 2023-24 USD carried the highest or near-highest rate, so carry means short AUD/NZD/EUR: same-direction exposure (**one-sided-betting conflict risk**) | Swap unknown; crash risk; one-sidedness |
| 3 | **H3 Commodity terms of trade for AUD and NZD:** monthly change in commodity prices predicts AUD/NZD | Commodity-currency literature (Chen-Rogoff; Ferraro-Rogoff-Rossi find daily oil to CAD effects) | RBA Index of Commodity Prices (table I2, free). Daily oil: FRED DCOILWTICO (EIA, public domain). GDT dairy index: terms restrict copying and redistribution, research use only with attribution | Monthly signal gives low power; daily oil to AUD/NZD is weak a priori | Weak for AUD/NZD vs CAD; GDT licence |
| 4 | **H4 Risk-appetite conditioning** (equity volatility regime gates other signals) | Carry-crash and risk-off literature | VIX: Cboe requires a licence for any use; FRED VIXCLS is copyrighted. S&P 500 on FRED needs pre-approval. **Licence-blocked**; no free official alternative identified | n/a | Blocked unless the owner obtains permission |
| 5 | **H5 Non-US central-bank decision days** (RBA, ECB, BoE): own-currency drift around decisions | Analogue of the FOMC premium; evidence for non-US banks is weaker and mixed | Decision calendars: RBA cash-rate page (decision table since 1990), ECB key-rates page, BoE Bank Rate page. Prices already in the workspace | About 8-11 events per bank per year gives very low power. Must avoid looking like a cosmetic S011 variant | Same family as S011 (RESEARCH ONLY); funded-stage news rule |

**Not recommended:** further price-pattern or indicator variants (cosmetic), and any S011 or S008 rescue.

**Citations in this table** (Lustig-Verdelhan; Menkhoff et al.; Chen-Rogoff; Ferraro-Rogoff-Rossi) are from memory and
were **not re-verified this session**. Their methods must be read and logged in RESEARCH_LOG.csv before any hypothesis
is registered.

## 3. Exact free official sources and date ranges (metadata verified 2026-11-20; no data downloaded or values read)
**Required range:** 2021-10-01 to 2024-12-31 for the workspace test. The 2021 start gives 12 months of warm-up for
lookbacks before the 2022-10 data begin. For the optional pre-test: 2000-01-01 to 2021-12-31.

**Holdout embargo for any download:**
- Request an end date of 2024-12-31 where the publisher supports it (FRED `observation_end`; ECB SDMX `endPeriod`).
- Otherwise truncate at load time with a loader check that raises on any later row, as `src/fxlab/data.py` does.
- Never view later rows.

| Source | Series | Format | Reuse | URL |
|---|---|---|---|---|
| Reserve Bank of Australia | Cash-rate target decisions; F1 money-market daily (f1-data.csv); I2 commodity prices (i2-data.csv) | CSV / XLSX | CC BY 4.0 with attribution; special terms for cash-rate and financial data | https://www.rba.gov.au/statistics/cash-rate/ , https://www.rba.gov.au/statistics/tables/ |
| European Central Bank | Deposit facility rate (key-rates page; Data Portal FM.D.U2.EUR.4F.KR.DFR.LEV) | Data Portal download | ECB copyright and disclaimer page (not yet read) | https://www.ecb.europa.eu/stats/policy_and_exchange_rates/key_ecb_interest_rates/html/index.en.html (Data Portal returned HTTP 503 at check time) |
| Bank of England | Official Bank Rate history (since 1975) | Export on page (format not confirmed) | BoE terms not yet read | https://www.bankofengland.co.uk/boeapps/database/Bank-Rate.asp |
| Federal Reserve Board | H.15 selected interest rates (daily); fed funds target DFEDTARU/DFEDTARL; H.10 FX rates | FRED CSV; H.15 XML package (retiring 2027) | FRED: "Public Domain: Citation Requested" | https://www.federalreserve.gov/releases/h15/ , https://fred.stlouisfed.org/series/DFEDTARU |
| New York Fed | Effective fed funds rate (EFFR) | API | Terms of Use: licence with attribution | https://www.newyorkfed.org/markets/reference-rates/effr |
| US EIA via FRED | WTI crude daily (DCOILWTICO) | FRED CSV | Public domain, citation requested | https://fred.stlouisfed.org/series/DCOILWTICO |
| Reserve Bank of New Zealand | OCR history (series B2) | not verified | not verified | https://www.rbnz.govt.nz/statistics/series/exchange-and-interest-rates (**HTTP 403 to automated fetch**; the owner can check in a browser) |
| **Licence-restricted (do not use without permission)** | Cboe VIX; FRED SP500 (S&P DJI pre-approval); GDT (no redistribution) | - | Restricted | https://www.cboe.com/tradable_products/vix/vix_historical_data/ , https://fred.stlouisfed.org/series/SP500 , https://www.globaldairytrade.info/ |

**Not checked this round:** the FRED H.10 series pages for long daily FX history (DEXUSAL, DEXUSEU, DEXUSUK, DEXUSNZ).
They are Federal Reserve H.10 data and should be verified the same way before use.

## 4. Decisions needed from the owner
1. **Risk policy:** keep P0, which the preregistered rule selects, or grant a documented P1 exception (see
   UPDATED_FINAL_STATUS.md). P2 is not recommended under any reading.
2. **Data:** approve downloading the free official rate series above (and FRED H.10 for pre-testing), embargoed at
   2024-12-31. This unblocks H1, the top-ranked hypothesis.
3. **Per-trade budget:** whether the 0.25% ($12.50) budget is meant as permanent. It, not the ceiling, sets the pace
   toward any profit target.
