# Free S&P 500 source preflight

**Verdict: stop at source verification.** As checked on 27 November 2026, the free download that supplied both quote sides did not identify the broker CFD or listed contract. The documented broker CFD candidates tested here supplied no usable historical sample. No qualifying feed reached the 961-date audit.

| Candidate | What the check established | Blocker |
|---|---|---|
| HistData SPX/USD | Downloaded the October 2026 Generic ASCII ZIP without an account. Verified paired bid/ask endpoints in one cash-open window. | The specification identifies an S&P 500 series but does not identify a named broker CFD or a listed ES contract and roll. |
| FXOpen #SPXm | FXOpen lists this as its US SPX 500 index CFD. Its linked quote utility connected and negotiated the feed protocol with the default settings. | The server disconnected before a quote export was written. The anonymous REST probes returned HTTP 403. |
| FXCM SPX500 | Checked the broker’s public sample catalog and probed the historical tick host for August 2025 and October 2026. | Both probes returned HTTP 403. Its catalog directs tick requests to its premium data contact. |
| Dukascopy USA500.IDX/USD | Officially documented index CFD and historical bid/ask format. | The earlier public probes returned HTTP 429 and the browser export was unavailable. The current archive requires AWS Requester Pays. |
| Listed CME ES | CME publishes the customary equity-index roll calendar. The tick vendors examined provide limited samples or require an account or paid access for full history. | The accessible free bar samples lack tick bid/ask. No free anonymous ES quote archive was verified for the required period. |

[HistData specification](https://www.histdata.com/f-a-q/data-files-detailed-specification/) · [HistData instrument FAQ](https://www.histdata.com/f-a-q/) · [FXOpen contract](https://support.fxopen.com/portal/en/kb/articles/contract-specifications) · [FXOpen quote downloader](https://support.fxopen.com/portal/en/kb/articles/quotes-downloader) · [FXCM sample catalog](https://github.com/fxcm/MarketData) · [Dukascopy archive](https://wiki.dukascopy.com/en/development/data-export/) · [CME rolls](https://www.cmegroup.com/trading/equity-index/rolldates.html) · [ES sample catalog](https://historicalfuturesdata.com/en/browse/ES) · [ES tick vendor](https://ticksstart.com/data/es-mes/)

## Verified sample window

On 30 October 2026, HistData’s fixed UTC−05:00 clock mapped 08:30 to 13:30 UTC and 09:30 New York. The file contained a valid quote at the open and at 13:44:59 UTC. Those two ticks were 128 ms and 776 ms from the respective archived broker EUR/USD timestamps. That verifies one sample window and provides no estimate of coverage on the other dates. The download hash, timestamps and both quote sides are in the [sample record](artifacts/histdata-sample.json).

The 90% overall and 85% per-year floors remain unverified. No EUR/USD forward returns or November 2026 onward quotes were opened. The original eligibility, matching, $12.50 planned risk and Stellar Lite gates remain the reference for this study.
