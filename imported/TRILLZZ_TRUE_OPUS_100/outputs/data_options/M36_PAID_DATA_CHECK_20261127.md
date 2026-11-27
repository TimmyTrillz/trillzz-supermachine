# M36 paid-data check: FMP vs Trading Economics (research only, 2026-11-27)

No sign-ups, purchases or downloads. FMP's own site refused automated reads (HTTP 403), so FMP facts come from
third-party reviews and are marked as such.

| | Financial Modeling Prep (FMP) | Trading Economics (TE) |
|---|---|---|
| **Consensus?** | The field is called `estimate`. Whether it is market consensus or FMP's own estimate: **not stated** where readable | Docs: "average forecast among a representative group of economists". There is also a separate `TEForecast` (their own). `Forecast` is **often blank** in the samples |
| **Actuals** | First print vs revised: not stated | "from official sources". A separate `Revised` field exists; first print is not explicitly stated |
| **History depth** | Not stated for the calendar. The plans advertise 5 years (Starter) and 30 years (Premium) of history in general (third-party) | **Not stated**. Samples run 2016-2023. Date-range queries are supported |
| **All 8 currencies?** | Not confirmed | Many countries in the samples (US, UK, Japan, Australia, Canada, NZ...), but forecast coverage per country is unknown |
| **Price for 1 month** | Starter $29 (calendar limited to a 1-year range), **Premium $69**, Ultimate $139 (third-party, read 2026-11-14) | Standard about **$149-199**, Professional about $299-399. Third parties disagree; several say **calendar API is Enterprise-only (custom price)** |
| **Licence for personal research/trading** | Not readable (403). The "Personal Use" tab exists (third-party) | Terms page 404, so not readable |

## Trade-count estimate vs the ~3,500 needed (counting only)
- **If a source has real consensus for USD + EUR + GBP + JPY back to 2012** (the coverage pattern MT5 showed, but
  longer): USD ~180 release-days a year x 1.75 + 3 x ~35 = ~420 a year, x 13 years = **~5,400**. That passes.
- **If it also covers AUD, NZD, CAD and CHF:** about 600 a year, so **~7,700**.
- **If consensus only starts around 2017-18,** as in MT5: about 2,600-2,900. That **fails**, the same as the free data.
- **The deciding fact is unknown without access:** whether pre-2018 consensus exists. Neither vendor states it
  publicly.

## Recommendation
- **FMP Premium, one month ($69), only as a data check:**
  - before paying, the owner reads FMP's terms (personal use) on the site;
  - after paying, Claude pulls only enough rows to measure consensus coverage per currency and year (no prices, no
    returns), then the owner can cancel.
  - If pre-2018 consensus is missing, M36 stops there.
- **Not TE:** dearer, calendar API access is disputed (possibly Enterprise-only), and `Forecast` is often blank in its
  own samples.
- **Honest odds that the news edge exists at a 1-day hold: low to medium,** whatever the data.

## Sources
- TE calendar docs: https://docs.tradingeconomics.com/economic_calendar/ and https://docs.tradingeconomics.com/economic_calendar/snapshot/
- TE pricing: https://tradingeconomics.com/api/pricing.aspx ; third-party TE pricing: https://tradingtoolshub.com/review/tradingeconomics/ , https://apis.io/plans/tradingeconomics/tradingeconomics-plans-pricing/ , https://fxmacrodata.com/articles/best-macroeconomic-data-apis-2026
- FMP pricing (third-party): https://edgrapi.com/blog/financial-modeling-prep-api-pricing , https://narwhalapi.com/compare/financial-modeling-prep-review , https://tradingdatacompare.com/providers/financial-modeling-prep/
