# Official source registry (batch 4: interest-rate research)

Date: 2026-11-20. Model: claude-opus-5-5. Downloads were authorised by the owner on 20 Nov 2026: free official data
ending no later than 31 Dec 2024.

**How the files were fetched:**
- All files were fetched with `curl` using a generic client name, **with the end date limited by the server**.
- Files are stored unmodified in `external_data/raw/<source>/`. Full hashes are in `outputs/v9/V9_SEAL_SHA256.txt`.
- `src/build_rate_dataset.py` raises if any rate row is after 2024-12-31 or any FX row is after 2022-09-30. Checks are
  in `outputs/v9/rate_dataset_checks.json`. Nothing later was received.

No account, payment, premium data or broker access was used.

## 1. Downloaded series
| Item | Publisher | Series | Request (server-side limits) | Received | sha256 (first 16) | Reuse terms |
|---|---|---|---|---|---|---|
| US fed funds target (to 2008-12-15) | Federal Reserve Board via FRED | DFEDTAR | `fredgraph.csv?id=DFEDTAR&cosd=1999-01-01&coed=2024-12-31` | 1999-01-01..2008-12-15 | 7f78a15ab2f3c3d0 | Public domain, citation requested |
| US target range upper/lower | Federal Reserve Board via FRED | DFEDTARU, DFEDTARL | same, ids DFEDTARU/L | 2008-12-16..2024-12-31 | a728a932… / 59b3d15b… | same |
| UK Bank Rate | Bank of England IADB | IUDBEDR | `_iadb-fromshowcolumns.asp?...Datefrom=01/Jan/1999&Dateto=31/Dec/2024&SeriesCodes=IUDBEDR` | 1999-01-04..2024-12-31 | 193e51bcc8844f86 | BoE terms (page not read; data public) |
| Euro area deposit facility rate | ECB Data Portal API | FM.D.U2.EUR.4F.KR.DFR.LEV | `data-api.ecb.europa.eu/service/data/FM/D.U2.EUR.4F.KR.DFR.LEV?startPeriod=1999-01-01&endPeriod=2024-12-31` | to 2024-12-31 | 4ea6e00f1c227b0d | ECB reuse policy (not read) |
| Australia cash-rate target | BIS (compiled from the RBA) | WS_CBPOL D.AU | `stats.bis.org/api/v1/data/WS_CBPOL/D.AU/all?startPeriod=1999-01-01&endPeriod=2024-12-31` | to 2024-12-31 | 153aa22fa6e234e6 | BIS terms |
| New Zealand OCR | BIS (compiled from the RBNZ) | WS_CBPOL D.NZ | same, D.NZ | to 2024-12-31; OCR used from 1999-03-17 | 6164b81845c2ba32 | BIS terms |
| Cross-check US/GB/euro area | BIS | WS_CBPOL D.US / D.GB / D.XM | same | to 2024-12-31 | 806453ec… / 3b9cc8fa… / f0d7fc0f… | BIS terms |
| Daily FX, pre-test only | Federal Reserve Board H.10 via FRED | DEXUSAL, DEXUSEU, DEXUSUK, DEXUSNZ | `cosd=1999-01-01&coed=2022-09-30` | 1999-01-04..2022-09-30 (disjoint from the M15 development data) | 249a5ae9… / 96f104cb… / f400eff3… / bd5b193d… | Public domain, citation requested |

## 2. Verification of the downloaded series
- **AUD:** BIS change dates match the RBA's own published list **exactly** (57 of 57 changes, 2000-2022-08) and all 8
  changes in 2022-10..2024-12. The RBA list was read from rba.gov.au.
- **USD:**
  - FRED and BIS agree on 72 of 74 change dates.
  - The two differences are Dec 2015 and Dec 2016: FRED dates the announcement day and BIS the effective day.
  - FRED change dates also match the Fed's open-market table read from federalreserve.gov.
- **GBP:** BoE and BIS agree on all 58 change dates. They match the Bank Rate history page.
- **EUR:**
  - BIS's euro-area series is the MRO rate until 17 Sep 2024, a different instrument, so levels differ; dates agree
    51 of 56.
  - The deposit facility rate used here matches the ECB key-rates table dates read from ecb.europa.eu.
- **NZD:** checked against BIS only. The RBNZ site returned HTTP 403 to automated access, so this series is not
  independently verified. Before 17 Mar 1999 the BIS series is a market rate, so it was excluded.
- **Noise:** BIS AUD contains sub-basis-point fluctuations (e.g. 5.5000 → 5.5007). Only changes of 5 bp or more are
  treated as policy changes.

## 3. Release dates and availability timestamps
**Verified from official pages, 2022-09..2024-12:**
- **RBA:** "2.30 pm" media release after each meeting, effective the following day (rba.gov.au). The time zone is not
  stated on the page.
- **ECB:** decisions released at 14:15 CET, from a summary of ecb.europa.eu, not verbatim.
- **FOMC:** 19 meeting dates verified, with changes effective the next day.
- **BoE:** change dates verified.
- **Not verified:** the Fed 2:00 p.m. ET and BoE 12:00 release times, and ECB and BoE hold meetings (pages returned
  HTTP 404).

**Consequence:** the study does **not** rely on intraday announcement times. Each change is used only from the first
price **strictly after its in-force date**. A rate in force on date E was always announced on or before E, so this rule
cannot use information before its public release, whatever the release time. The tests in
`tests/test_v9_point_in_time.py` check this.

## 4. Literature (abstract level only; see V9_PREREGISTRATION.md)
**Read:** Eichenbaum & Evans 1995 (QJE; NBER w4271), Lustig & Verdelhan 2007 (AER; NBER w11104), Brunnermeier, Nagel
& Pedersen 2008 (NBER w14473).

**Failed:** Kuttner 2001 (403), Engel 2016 (DOI 404), Faust et al. 2003 (DOI resolved to a different article),
Andersen et al. 2003 (403). These are not used as evidence.

## 5. Broker specifications (FundedNext, official help centre, read 20 Nov 2026)
| Item | Finding |
|---|---|
| Stellar Lite leverage | **NOT CONFIRMED.** The leverage tables (article 8019669) are images with empty alt text. "1:100" appears only for a generic "Stellar Account" and a "6K Stellar 2-Step" (article 10804932). "1:30" appears only in a worked example with a $5,000 balance (article 10816788). Neither is labelled Stellar Lite. **The conservative 1:30 is used** |
| Minimum lot, volume step | Not stated in readable text (0.01 / 0.01 remains a provisional assumption) |
| Forex commission | The table is an image (article 10701368). A new structure takes effect "12/01/2026" (ambiguous: 1 Dec or 12 Jan) |
| Spreads | Not published in any page read |
| Swaps | Charged, and they count toward daily loss. A Swap-Free add-on exists. Rates and method are not published |
| EAs | Allowed on MT4/MT5 below $50,000 with conditions. An "additional EA usage fee" is mentioned without an amount |
