# Data options for the five data-blocked mechanisms (research only, 2026-11-27)

Model claude-opus-5-5. Nothing was downloaded, bought or tested. Prices and coverage come from public web pages found
today (sources at the end). Prices marked "not published" need a sales quote.

## Counting rule used (no returns)
- **Gate:** `S_req = K/sqrt(N_eff) + cost/RMS <= 0.150`, with K = 3.865 (this would be test #40).
- **cost/RMS by holding period:**
  - 1 hour about 0.23 (trillzz-costs);
  - 4 hours about 0.16 (estimate);
  - 1 day about 0.067 (estimate, USDCAD-like costs);
  - 1 week 0.034 (measured in M22).
- **N_eff needed:**
  - **impossible below about 1 day,** because cost alone uses up the ceiling;
  - **about 2,170 at 1 day;**
  - **about 1,110 at 1 week.**
- **Cross-pair dependence:** 7 pairs at an assumed mean correlation of 0.5 count as 1.75 independent trades per date.
  That is an assumption; the real gate measures it.

## Results

| Mech | Data source | Price | History / frequency | Holding period | N_eff (estimate) | Counting verdict |
|---|---|---|---|---|---|---|
| **M37 dealer / customer order flow** | CLS FX Flow (CLSMarketData; also sold via Nasdaq Data Link, ex-Quandl): hourly buy/sell flow by participant type (corporate, fund, non-bank, bank), 40 pairs | **not published**; email data@cls-services.com | from 2012-09-03, hourly, updated daily | 1 day | ~5,400 | **PASS** with room to spare |
| | | | | 1 week | ~1,120 | borderline (needs 1,110) |
| **M54 option risk reversals** | Bloomberg (what published papers use) | terminal, commonly quoted around $30k a year (not checked today) | 25-delta, daily, about 2005+ (pair-dependent) | 1 week | ~1,820 | PASS on counting |
| | Data In Harmony vol surfaces | not published | **only 5 years** | 1 day | ~2,190 | borderline, and too short to train and validate |
| **M36 macro surprise vs consensus** | Trading Economics API | ~$149-299/month (third-party; calendar access per tier unconfirmed) | consensus history depth unconfirmed | 1 day | ~3,400 (about 400 high-impact releases a year, half counted) | passes counting, but see the warning |
| | Financial Modeling Prep calendar | from ~$100/month | about 10 years | | | |
| | Bloomberg ECO | terminal | long | | | |
| **M34 option-strike pinning** | DTCC public swap-data dashboard (free CSV), ISDA SwapsInfo | free | about 2013+; strike and expiry fields **not confirmed** | hours (pinning happens before the 10am NY cut) | n/a | **FAIL**: cost/RMS >= 0.23 at any count |
| **M29 dealer positioning** | CFTC TFF "dealer" category | free, **already on disk** (2006-2024) | weekly, published with a 3-day lag | 1 week | ~1,730 crude | **not worth it**: same data as M30, which measured 0.157 (FAIL); M29 is already REJECT_DEV |

## Warnings per option
- **M36:**
  - Published surprise effects happen mostly in the first minutes after a release, where costs kill the trade.
  - A next-day version is close to closed **M15** (post-08:30 data-shock continuation, rejected twice).
  - It is cheap, but the mechanism is weak at a horizon we can afford.
- **M54:** the mechanism is plausible (big players paying up for crash protection). But the only long-history source
  costs roughly $30k a year, which is not proportionate for a $25k account.
- **M37:**
  - **The mechanism:** customer flows (funds, corporates) move prices as dealers lay off inventory over hours to days.
    Published work using CLS or bank flow data finds that some participant flows predict next-day returns. Papers
    not read this session:
    - Menkhoff, Sarno, Schmeling and Schrimpf (2016), "Information flows in foreign exchange markets";
    - Ranaldo and Somogyi (2021), "Asymmetric information risk in FX markets".
  - **Risks:**
    - The price is unknown and probably institutional.
    - It has only 12 years of history, so a training/validation split leaves about 6 years each.
    - Whether a delayed daily feed is good enough for retail timing has to be checked in the licence and delivery
      terms.

## Recommendation
**M37 with CLS FX Flow at a daily holding period** is the best bet for a second forex bot:
- it is the only option that passes counting comfortably;
- it has a genuine "who is forced to trade" mechanism;
- it has published support;
- it does not overlap OPUS 1. CVM is monthly rates, value and momentum; edge #2 is gold and index trend.

The first step is only a price quote from CLS. That is a message the owner sends; Claude does not contact vendors.
If the quote is too high, M36 at about $100-300/month is the cheaper fallback, with lower odds.

## Sources
- CLSMarketData product page: https://www.cls-group.com/products/data/clsmarketdata/
- CLSMarketData sheet (Aug 2023, history start 2012-09-03): https://www.cls-group.com/media/hyycynue/clsmarketdata_aug2023.pdf
- CLS and Quandl distribution: https://www.cls-group.com/news/cls-and-quandl-to-distribute-aggregated-fx-data/
- Trading Economics API: https://tradingeconomics.com/calendar/api ; pricing (third-party): https://apis.io/plans/tradingeconomics/tradingeconomics-plans-pricing/
- Financial Modeling Prep calendar: https://datarade.ai/data-products/economic-calendar-api-350-indicators-financial-modeling-prep
- Data In Harmony FX vol surfaces: https://www.datainharmony.com/financial-data/fx-option-volatility-surfaces/
- DTCC public price dissemination: https://dtcclearning.com/helpfiles_secure/rds/noa_lp/Content/Topics/service_helps/noa/coveo_exclude/ppd_dashboard.htm ; ISDA SwapsInfo FX: https://www.isda.org/?p=1246772
