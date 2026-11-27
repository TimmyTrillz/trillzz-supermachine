# Equity source feasibility for S004 (batch 7)

Date: 2026-11-20. Model: claude-opus-5-5.

**Requirement (unchanged, from the sealed S004 gate):** daily country-level equity closes for USD, EUR, GBP, AUD and
NZD, for 2018-2024, that are:
- known before 15:00 London on the last UK business day;
- in local currency (the paper's signal);
- under terms that permit this research use;
- excludable after 2024-12-31.

**How requests were made:** every request carried a server-side end date ≤ 2024-12-31 (`guard_url`, tested). No
scraping. No accounts created.

## Results by block
| Block | Best free candidate found | Daily 2018-24 | Close time | Price vs total return | Currency | Methodology | Permission for this use | Verdict |
|---|---|---|---|---|---|---|---|---|
| **US** | FRED `SP500` (S&P 500) | Yes (FRED holds about 10 years) | Close, typically 16:00 ET (FRED note) | **Price** (FRED note) | USD (local) | S&P DJI | FRED notes: reproduction prohibited without S&P DJI's written permission. Personal non-commercial use only. **Use for funded-account research is not verified** | Data fits; **permission unverified** |
| US (alt.) | FRED `NASDAQCOM` | Yes, from 1971 | not stated | not stated | USD | Nasdaq | Nasdaq copyright; same issue | Permission unverified |
| **Euro area** | FRED `NASDAQNQEURO` (Nasdaq Eurozone) | Yes (listing start 2001-03-30) | **not stated** | **not stated** (separate TR/NTR series exist) | **USD** ("Index Currency: USD", Nasdaq page) | float-cap weighted; base 2012-12-03 = 1000 | FRED tag **"Copyrighted: Pre-Approval Required"**: personal or non-commercial educational use only without the owner's written permission | **Fails:** USD denomination contaminates the local-market signal; timing unknown; permission unverified |
| | ECB Data Portal FM (Euro Stoxx 50) | **No:** monthly averages only (daily key 404) | - | price | EUR | STOXX | ECB reuse | Fails (frequency) |
| | STOXX website | Daily file requires login (SFTP credentials) | - | - | EUR | STOXX | Conditions of Use reserve all rights not expressly granted | Fails (licence/login) |
| **UK** | FRED `NASDAQNQGB` (Nasdaq UK) | Yes | not stated | not stated | **USD** | as above | Pre-approval required | **Fails** (as euro area) |
| | FTSE Russell "Historic Index Values" | Month-end values, about 2 years, selected indices | - | - | GBP | FTSE | Full daily history is a licensed product | Fails |
| **Australia** | FRED `NASDAQNQAU` / `NASDAQAUAC` (Nasdaq Australia / All Cap) | Yes | not stated | not stated | **USD** (NQAU page) | as above | Pre-approval required | **Fails** |
| | RBA statistical table F18 (S&P/ASX 200) | **Month-end only** | - | price | AUD | S&P/ASX | RBA attribution | Fails (frequency) |
| | S&P DJI / ASX | Daily history not free (performance reports are monthly) | - | - | AUD | - | Licensed | Fails |
| **New Zealand** | FRED `NASDAQNQNZ` (Nasdaq New Zealand) | Yes | not stated | not stated | **USD** | as above | Pre-approval required | **Fails** |
| | NZX / S&P DJI | No free download: paid or on request (data@nzx.com) | - | - | NZD | - | Licensed | Fails |

**Not used:** third-party aggregators (Yahoo, Investing.com, Stooq, EODData, Barchart). Their terms either prohibit
storage or reuse without permission, or need an account (account creation is not authorised). They were not checked
further.

## Can USD-denominated Nasdaq indices be converted to local currency?
Only by dividing by the exchange rate **at the index's own (unstated) calculation time**. That needs the same
intraday FX history whose availability is the second blocker. It also creates a mechanical link between the signal and
the currency being predicted. **Not adopted:** it would be a proxy built to pass the gate.

## For power estimation only (never as the signal)
OECD Main Economic Indicators share-price indices via FRED: `SPASTT01USM661N`, `…EZ…`, `…GB…`, `…AU…`, `…NZ…`.
- **Coverage:** monthly **averages**, local currency, 2017-12..2024-12; server-side end date applied.
- **Hashes:** in `external_data/raw/equity/EQUITY_MANIFEST.jsonl`.
- **Use:** only to estimate the typical size of monthly relative equity moves (S004_UPDATED_POWER_ASSESSMENT.md).
  Monthly averages cannot give the second-last-day signal.
- **Licence tag:** not verified. Raw files are kept locally and not redistributed.

## Conclusion
**Not all five inputs can be obtained** with daily frequency, local currency, known timing and verified permission.
**Q3 fails. S004 remains BLOCKED_DATA under its original preregistration.**

Per Part G, the search for this data stops here.
