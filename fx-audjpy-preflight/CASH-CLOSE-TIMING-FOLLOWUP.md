# SPX cash-close and FX clock follow-up

**27 November 2026. Stop before a full quote join or return scoring.** The public historical samples did not establish original SPX close-message delivery before 18:00 New York. The historical MetaQuotes-Demo CFD version stays parked.

## SPX publication timing

I checked the response filename before downloading the Cboe CGIF Main public sample, `main_tick_20240903.zip`. The one CSV contained 300 rows and zero SPX rows. Its four fields are `symbol`, `datetime`, `price`, and `total_option_volume`. It has no close marker, indicative/normal status, or separately identified packet sending time. The public Legacy Market Data Replay sample redirects to the December 24, 2019 **OEX** file. That filename identifies the S&P 100, so I did not load it for the S&P 500 check. [Main Channel Tick Data](https://datashop.cboe.com/main-channel-tick-data) · [Legacy Market Data Replay](https://datashop.cboe.com/mdr-quotes-trades-data)

| Development date | NYSE cash session | S&P DJI daily close via FRED | Original close-message timing |
|---|---|---:|---|
| September 3, 2024 | Regular, 16:00 New York | 5,528.93 | Unverified |
| November 29, 2024 | Early, 13:00 New York | 6,032.38 | Unverified |

The daily values provide the numbers to reconcile against a message archive. An exchange calendar establishes the session close only. The missing evidence for both dates is an original normal SPX close-value message with a UTC packet Sending Time before 18:00 New York, or an equivalent contemporaneous capture with documented receipt time and official-close status. The Cboe feed specification identifies packet Sending Time and template 25 with normal status `N` and close entry type `5`. The historical CSV's next-day delivery time cannot establish the original publication time. I did not purchase data. [Date-bounded FRED observations](https://fred.stlouisfed.org/graph/fredgraph.csv?id=SP500&cosd=2024-09-03&coed=2024-11-29) · [NYSE early-close calendar](https://ir.theice.com/press/news-details/2021/NYSE-Group-Announces-2022-2023-and-2024-Holiday-and-Early-Closings-Calendar/default.aspx) · [Cboe feed specification, sections 4.1 and 5.5](https://cdn.cboe.com/resources/membership/CBOEStreamingIndex-pdf.pdf)

## Independent quote clocks

The FX check uses eight dated BLS releases at 08:30 New York in 2018 and 2024. It compares valid two-sided quote traffic in the first 30 seconds with the preceding five minutes at the raw minute predicted by UTC−5 and UTC−4. January and February test winter. March and early November test weeks when the US and UK clocks differ from their usual relative offset. Mid-November tests after the US change. [2018 winter CPI](https://www.bls.gov/news.release/archives/cpi_02142018.htm) · [2018 spring CPI](https://www.bls.gov/news.release/archives/cpi_03132018.htm) · [2018 autumn payrolls](https://www.bls.gov/news.release/archives/empsit_11022018.htm) · [2018 post-change CPI](https://www.bls.gov/news.release/archives/cpi_11142018.htm) · [2024 BLS release calendar](https://www.bls.gov/schedule/2024/home.htm) · [HistData clock specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/)

| Release date | Anchor in UTC | Stronger offset for both pairs | Burst over baseline, AUD/JPY and USD/JPY |
|---|---|---|---|
| 2018-02-14 | 13:30 | UTC−5 | 2.66×, 2.88× |
| 2018-03-13 | 12:30 | UTC−4 | 4.50×, 5.40× |
| 2018-11-02 | 12:30 | UTC−4 | 3.12×, 3.23× |
| 2018-11-14 | 13:30 | UTC−5 | 3.81×, 4.23× |
| 2024-01-11 | 13:30 | UTC−5 | 4.99×, 3.94× |
| 2024-03-12 | 12:30 | UTC−5 | 6.10×, 4.49× |
| 2024-11-01 | 12:30 | UTC−5 | 5.78×, 6.07× |
| 2024-11-13 | 13:30 | UTC−5 | 4.68×, 3.89× |

Both pairs agreed on every date. In the US/UK mismatch weeks, the two 2018 anchors favor UTC−4 and the two 2024 anchors favor UTC−5 even though the releases occurred at the same UTC time. The prior June samples favored UTC−4 in both years. That pattern is consistent with a shift sometime between US and UK transition dates in 2024, but the bursts establish approximate alignment on sampled dates only. They do not establish exact changeovers, the offset for each trading date, or the clock in 2019–2023. Neither HistData's documented fixed UTC−5 nor a single US daylight-saving schedule explains the complete sample. The missing evidence is a verified date-by-date mapping for both pairs, ideally from the archive provider or cross-checked against a reference feed documented in UTC. [Script](fx_clock_transitions.py) · [Raw counts and burst ratios](fx-clock-transitions.json) · [Prior June evidence](cash-close-evidence.json)

From the workspace root in PowerShell:

```powershell
python fx-audjpy-preflight/fx_clock_transitions.py | Set-Content -Encoding utf8 fx-audjpy-preflight/fx-clock-transitions.json
```

## Research boundary

The prior calendar count of 1,405 is provisional. Zero dates have been verified end to end. I stopped before a full join, scoring, or portfolio comparison. The quote audit used only development samples. Neither holdout was used for research. Live systems were untouched. The planned risk remains $12.50, with the original Stellar Lite gates and standalone qualification requirement.
