# AUD/JPY after the S&P 500 cash close

**27 November 2026. Stop before scoring returns.** The historical MetaQuotes-Demo CFD candidate remains parked. This is a separate cash-index hypothesis. The regular and early closing times are documented, but the studied data do not establish when the official close reached a usable feed. The FX clock has independent summer evidence in two June samples. It is unverified for the full development window.

## Cash close versus data availability

For this preflight only, use **18:00 New York on the cash-session date** as the proposed decision cutoff. This is 01:00 the following day under a New York-plus-seven clock. It avoids relying on the disputed historical CFD server timestamps. It is not a frozen strategy rule. The NYSE standard close is 16:00 New York, giving a two-hour nominal buffer. On the seven dated Black Fridays from 2018 through 2024, the NYSE closed at 13:00 New York (18:00 UTC). The official S&P 500 series has a close for each of those dates, with a five-hour nominal buffer. The early-close check is about availability. Friday evenings were excluded from the provisional trading window count. [NYSE hours](https://www.nyse.com/trade/hours-calendars) · [NYSE 2018–2020 calendar](https://ir.theice.com/press/news-details/2017/NYSE-Group-Announces-2018-2019-and-2020-Holiday-and-Early-Closings-Calendar/default.aspx) · [NYSE 2021 calendar](https://ir.theice.com/press/news-details/2018/NYSE-Group-Announces-2019-2020-and-2021-Holiday-and-Early-Closings-Calendar/default.aspx) · [NYSE 2022–2024 calendar](https://ir.theice.com/press/news-details/2021/NYSE-Group-Announces-2022-2023-and-2024-Holiday-and-Early-Closings-Calendar/default.aspx)

The FRED S&P 500 series has observation dates and values, without a per-observation first-publication time. The date-bounded audit used only the date and whether a value was present. FRED distinguishes a release date from availability on its site. S&P DJI validates prices before distributing its official end-of-day files and can later correct and repost them. A retrospective cash-close value cannot establish that the same value was available by 18:00 New York. [FRED SP500 series notes](https://fred.stlouisfed.org/series/SP500#0) · [FRED release-date limitation](https://fred.stlouisfed.org/docs/api/fred/release_dates.html) · [S&P DJI policies, official closes and recalculation](https://www.spglobal.com/spdji/en/documents/methodologies/methodology-sp-equity-indices-policies-practices.pdf)

Cboe offers a distinct path. Its historical CGIF Main tick product captures disseminated SPX values, and its feed specification defines close markers. The separately sold daily summary is delivered after the next trading day's 09:30 New York open, too late for this entry. A dated tick sample with the original close-marker event time and a match to the official S&P value would address this gap. No licensed data were purchased. [Cboe tick archive](https://datashop.cboe.com/main-channel-tick-data) · [Cboe feed specification](https://cdn.cboe.com/resources/membership/CBOEStreamingIndex-pdf.pdf) · [Cboe daily summary timing](https://datashop.cboe.com/main-channel-end-of-day-summary)

## Independent FX clock check

On four BLS payroll or CPI release dates in June 2018 and June 2024, the BLS release clock was 08:30 New York, or 12:30 UTC. HistData's published fixed UTC−5 convention predicts a raw label of 07:30. UTC−4 predicts 08:30. For both AUD/JPY and USD/JPY, I counted valid two-sided quote updates in the first 30 seconds and compared the rate with the preceding five minutes. All eight pair-by-release comparisons had a larger relative burst at 08:30. The rate was 2.79–5.11 times baseline at 08:30 and 0.70–1.60 times at 07:30. This independently supports UTC−4 for the sampled dates. It does not validate the two series through winter, clock-change weeks, or the unsampled years. Quote counts alone do not establish the time of any trading signal. [June 2018 payroll release](https://www.bls.gov/news.release/archives/empsit_06012018.htm) · [June 2018 CPI release](https://www.bls.gov/news.release/archives/cpi_06122018.htm) · [June 2024 releases](https://www.bls.gov/schedule/2024/06_sched_list.htm) · [HistData clock specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

## Date counts before returns

The provisional column counts Monday through Thursday cash closes, with a preceding observation inside the development range and the following day within the holdout boundary. It applies only a calendar filter. It does not establish publication, actual forex trading availability, quote freshness, or a nonzero signal. Neither source passed the full timing requirement. A full AUD/JPY and causal USD/JPY quote join would therefore give an unverified estimate.

| Year | Official cash-close dates in FRED | Provisional 18:00 New York opportunities | Verified synchronized trades |
|---|---:|---:|---:|
| 2018 | 251 | 199 | 0 |
| 2019 | 252 | 201 | 0 |
| 2020 | 253 | 204 | 0 |
| 2021 | 252 | 202 | 0 |
| 2022 | 251 | 200 | 0 |
| 2023 | 250 | 199 | 0 |
| 2024 | 252 | 200 | 0 |
| Total | 1,761 | 1,405 | 0 |

Zero is the count verified end to end. Actual synchronized coverage remains unknown. No trade returns, stress tests, randomized benchmark, $400 pace score, or portfolio comparison were run. The $12.50 planned risk and original Stellar Lite gates remain in force. Both holdouts and live systems were left untouched. [Reproducible check](cash_close_check.py) · [Counts and release anchors](cash-close-evidence.json)
