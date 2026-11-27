# US500 clock and AUD/JPY quote follow-up

**27 November 2026. Stop at the coverage gate.** The sample proves direct AUD/JPY bid and ask quotes and backward-looking USD/JPY conversion quotes are available. The historical MetaQuotes-Demo US500 session close and UTC mapping are still unverified. No trade returns were calculated.

## What the dated references establish

ICE documents the NYSE cash market's Black Friday early close at 13:00 New York on each sampled date. CME documents a separate E-mini S&P 500 futures schedule ending at 17:00 New York on regular sessions. US and EU authorities establish when their clocks changed. None of these schedules establishes the historical rules of the MetaQuotes-Demo CFD. MetaTrader's session API accepts a weekday and returns a time of day. It has no historical date argument for a 2018–2024 CFD schedule. [NYSE 2018–2020](https://ir.theice.com/press/news-details/2017/NYSE-Group-Announces-2018-2019-and-2020-Holiday-and-Early-Closings-Calendar/default.aspx) · [NYSE 2021](https://ir.theice.com/press/news-details/2018/NYSE-Group-Announces-2019-2020-and-2021-Holiday-and-Early-Closings-Calendar/default.aspx) · [NYSE 2022–2024](https://ir.theice.com/press/news-details/2021/NYSE-Group-Announces-2022-2023-and-2024-Holiday-and-Early-Closings-Calendar/default.aspx) · [Dated CME reference](https://www.cmegroup.com/education/lessons/product-e-mini-s-and-p) · [US clock rules](https://www.nist.gov/pml/time-and-frequency-division/popular-links/daylight-saving-time-dst) · [EU clock dates 2017–2021](https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX%3A52016XC0217%2801%29) · [EU clock dates 2022–2026](https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A52021XC0427%2801%29) · [MetaTrader session API](https://www.mql5.com/en/docs/marketinformation/symbolinfosessiontrade)

- **Routine dates.** On 1,505 of 1,682 dates where the US and EU daylight-saving status agreed, the last CFD bar started at 23:45 server and fit the 17:00 New York futures reference under either tested server-clock mapping. The denominator excludes the seven Black Fridays below and includes other calendar exceptions. The fit cannot distinguish an offset change from a change in the CFD's own schedule.
- **Black Friday.** All seven published 13:00 New York cash closes equal 18:00 UTC. With winter UTC+2, the final cash-session M15 bar would begin at 19:45 server. The CFD archive ends at 20:00 in 2018–2023 and 22:45 in 2024. The cash close cannot be substituted for the archive's last CFD bar.
- **Clock-change weeks.** When the US and EU daylight-saving status differed, a 17:00 New York reference predicts a 23:45 last bar under a New York-aligned broker clock or 22:45 under a European-aligned broker clock. The CFD used 23:45 on all 70 sampled mismatch dates in 2018–2021. In 2022 it used 23:45 in spring and 22:45 in autumn. All 15 mismatch dates in 2023 used 22:45. In 2024 the 19 dates had three different endings, 22:45 on nine, 23:00 on six, and 23:45 on four. No single clock rule explains the sample.

[Timestamp comparison code](check_index_clock.py) · [Reference comparison data](index-clock-reference.json)

## Direct quote checks

Decoded four pre-2025 Generic ASCII ZIPs from HistData, AUD/JPY and USD/JPY for June 2018 and June 2024. Every table count requires a valid AUD/JPY bid and ask within 30 seconds after both proposed endpoints, and a USD/JPY quote at or before each selected AUD/JPY timestamp with an age of at most 30 seconds. The script records counts only. A June working broker offset of UTC+3 is used for this diagnostic. HistData publishes fixed UTC−5. UTC−4 is shown as a sensitivity because the related project found deviations from its published clock in some historical files. A higher join count does not establish the correct offset. [HistData file format and time-zone specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [Sample code](probe_quotes.py) · [Sample output](quote-samples.json)

| Sample | Schedule dates | Both times in June archive | Both joins at UTC−5 assumption | Both joins at UTC−4 assumption |
|---|---:|---:|---:|---:|
| June 2018 | 21 | 20 | 17 | 20 |
| June 2024 | 20 | 20 | 11 | 20 |

The archived schedule yielded 254, 255, 257, 257, 257, 254 and 257 possible dates for 2018 through 2024, respectively. **Zero dates are verified end to end in each year.** That is a verification count. Actual synchronized coverage is unknown. Complete date coverage was not audited after the CFD clock remained unverified. The $12.50 risk, stress, randomized benchmark and $400 pace gates remain pending for a candidate with verified coverage. Both project holdouts stayed sealed. Live systems and outside project files were untouched. No portfolio comparison was run.
