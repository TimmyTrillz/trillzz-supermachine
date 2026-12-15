# M59 FROZEN SPECIFICATION - European fixing-window reversal ("W-pattern"), 2015-2017 development test
Frozen 2026-11-26 by the Sonnet session, BEFORE any 2015-2017 price outcome was computed or viewed by this session. The SHA-256 of this file is in `M59_FROZEN_SPEC.sha256`; the test code must refuse to run if it differs. Shared-registry ID: `SON-M59-SPEC` (master mechanism M59). **Not run. Running it needs the owner's go-ahead; one session only.**

## 1. Hypothesis and source (full text read; `research_downloads/Krohn_Mueller_Whelan_2021_BoC_SWP2021-48.pdf`)
Krohn, Mueller & Whelan (BoC SWP 2021-48; J. Finance 79(1), 2024): dealers absorb predictable USD demand into the European fixes and unwind after them. Foreign currencies **fall against the USD from the European open to the ECB fix** and **rise from the 4pm London fix to the New York close**. Their "Europe" reversal portfolio is short the foreign currency pre-ECB and long post-London (their eq. 4). Breedon & Ranaldo (2013) find the same direction and report the open-to-close version profitable after interdealer spreads for EURUSD only.
- Published size (EUR, annualised % converted at mean 2023-24 price, 252 days): pre-ECB -8.87%/yr = **3.81 pips/day**; post-London +6.87%/yr = **2.95 pips/day**; both legs **6.76 pips/day gross**. GBP: post-London between 3.89% and 6.87%/yr (exact figure not extracted) - **pip size for GBP is UNKNOWN**.
- The effect was weaker in 2014-2019 (paper) and the paper says most profit disappears at full indicative spreads.
- Sonnet's 2023-24 H1 diagnostic (same windows) found gross +0.6 (leg E, EUR+GBP) and -0.17 (leg L, 4 pairs) pips. That sample was too short to judge (MDE80 about 2.9 / 4.5 pips). 2023-24 is not used here.

## 2. Data (read-only; no other data)
- MetaQuotes-Demo M15 bid OHLC exported by the True Opus session: `HISTORICAL_DEVELOPMENT_DATA_MetaQuotesDemo_M15_2010-2024_AUDUSD_NZDUSD_EURUSD_GBPUSD.zip`, SHA-256 `291a072111d9b9104cefe7665787b4fa871ac90173186bec2526a9398cf21635`. Only these member files are opened (manifest hashes):

| File | SHA-256 |
|---|---|
| EURUSD_M15_2015.csv | 9aa418043484d1edbfbe9bd6c394926758e098da9ee2a76d8688f0c4afcf293c |
| EURUSD_M15_2016.csv | 1ce59211a7711e228f362113a5f7a9c5897f4e4c05ad4587ef329cef708578b0 |
| EURUSD_M15_2017.csv | e32629cb39c627fcbfaabdc7ccf0060f4a25cd535509d240db0cf3771ad254cc |
| GBPUSD_M15_2015.csv | 0f957cd2fe68c982cdad3d7f1d2258d087bc62bd8fdb03a412dc67d892f95e43 |
| GBPUSD_M15_2016.csv | f34464d95422b053611cdd43f87e76ac9bb4914dd5ccbddca03ca59ee897795b |
| GBPUSD_M15_2017.csv | 5dd66c866340ac78e3c6cb8cdf190d94feb9178ebbf47aa566e0ce2ff28b88a7 |
| AUDUSD_M15_2015.csv | 349e882c04a4847d3b03c23f25506f7da4567f9c96856d69b897c660b654c9dd |
| AUDUSD_M15_2016.csv | 7c1b37c367791804f84e538e826628882d6407447935df0beb1278f3177c5dca |
| AUDUSD_M15_2017.csv | b1d66646c2f631c4684ed4175a4a13528907261d5eec026928a804e52e50cbd6 |
| NZDUSD_M15_2015.csv | 98339898adc6a765a5d3381083d619a23642352c146e9aa07e5c6273b92a86e3 |
| NZDUSD_M15_2016.csv | 9a9344d2e132ef15933b5e5a0632742a62bfb13fcc5df95f1fa9acc8dc83b260 |
| NZDUSD_M15_2017.csv | 361236e4ffcf5d79f3e11e59d64d59ad1bae0922a73b5d592be5f4c4065c7ee6 |

- **Clock:** server time = UTC+2 in winter and UTC+3 on European summer-time dates (verified by True Opus from 2015). The data's 2015 file starts 2015-01-02 09:00.
- **Prior exposure, disclosed:** no project has computed returns for these windows in 2015-2017. True Opus computed only RMS/volatility (no directional returns) on 2015-2024 for its G1-G3/X1E gates. Arena's X3 used HistData 2010-2017 AUD/NZD for different (Asia-Pacific) windows. 2018-2022 stays sealed (Arena designation); 2025+ is protected and never opened.

## 3. Exact trades (no parameters to tune)
Because the server follows European daylight saving, the European fixes sit at constant server times all year:
- **Leg E (pre-ECB), EURUSD and GBPUSD, SELL.** Enter at the open of the 09:00 server bar (08:00 Frankfurt, the European open). Exit at the close of the 15:00 server bar (= 15:15, the 14:15 Frankfurt ECB fix).
- **Leg L (post-London), EURUSD and GBPUSD, BUY.** Enter at the open of the 18:00 server bar (= 16:00 London fix). Exit at the close of the last bar ending at **17:00 New York time**, converted per date with US daylight-saving rules: normally the 23:45 bar (ends 00:00 server); in US/EU mismatch weeks the 22:45 bar (ends 23:00 server). This exits before the 17:00 ET rollover, so no swap.
- **Primary unit:** one *pair-day* = Leg E + Leg L for the same pair and server date (two round trips). Days are Monday-Friday server dates in 2015-01-01..2017-12-31.
- **No stops, targets or filters** in this research test (pure window returns, as in the paper). Stops belong to a later strategy stage only if this passes.
- **Missing data (fail-closed):** if the entry bar of a leg is missing, that leg is not traded and the pair-day is dropped. If the exit bar is missing, the exit uses the first available bar after it (never an earlier price). The window must not contain a gap > 1 hour; otherwise the pair-day is dropped. All drops are counted and reported.
- **Fills on bid data:** BUY pays ask = bid + spread at entry and exits at bid; SELL enters at bid and exits at ask = bid + spread.

## 4. Costs
- **Primary: C14.** $0.14 commission per 0.01-lot round trip (= 1.4 pips on USD-quote pairs) + modelled spread EURUSD 0.8, GBPUSD 1.1 pips (x2 if the paying bar is in server hour 23 or 0) + 0.1 pip slippage per side. Base round trip about **2.4 (EUR) / 2.7 (GBP) pips; a pair-day has two**.
- **Sensitivities (reported, not decision-bearing):** C07 ($0.07); stress = spread x1.5 + 0.3 pip slippage per side + C14; gross (no cost).
- The bars' `spread` field is not used (shown unreliable).
- If FundedNext's FX commission is later confirmed to differ, the result is recomputed under the confirmed rate **as an additional sensitivity**. The decision below is not changed.

## 5. Statistics and decision (frozen)
- **Statistic:** mean NET pips per pair-day (C14), pooled EURUSD + GBPUSD, 2015-2017.
- **Uncertainty:** calendar-week block bootstrap (blocks keep both pairs and all days of a week together), 4,000 resamples, seed 20261126; cluster-robust SE as a cross-check.
- **Power first:** before the mean is revealed, compute the simulation-calibrated MDE80 (method of `code/m03_power.py`, t critical value, alpha 0.005 two-sided) of the NET test on the demeaned series. Reference effect = published EUR net: 6.76 - 2 x 2.4 = **1.96 pips per pair-day**.
- **PASS** requires all of:
  - pooled net mean > 0 with the 99.5% interval's lower bound > 0;
  - net mean > 0 in each of 2015, 2016 and 2017;
  - stressed net mean > 0;
  - at least 200 pair-days per year.
- **Verdict:**
  - all criteria met: **PASS (development only)**;
  - not met and MDE80 <= 1.96: **REJECT**, and M59 joins DO_NOT_RETEST;
  - not met and MDE80 > 1.96: **INCONCLUSIVE (underpowered)**: no rescue, no parameter changes; the only path is more data.
- A significantly negative result is reported as such. Reversing the direction is not a new hypothesis.
- **Secondary, descriptive only (never decision-bearing):**
  - each leg separately;
  - each pair and year;
  - gross;
  - C07;
  - Leg L for AUDUSD and NZDUSD: the only pairs your P0 $1,000 notional limit allows. The paper reports post-London appreciation for all non-JPY currencies.

## 6. If and only if PASS
1. Freeze the code by hash. Get owner approval to open **2018-2022 once**, with the identical code.
2. Validation passes if the pooled net mean > 0 with the 95% interval's lower bound > 0, and at least 3 of 5 years are positive.
3. **Account feasibility is separate.** EURUSD (about $1,080) and GBPUSD (about $1,270) exceed the P0 $1,000 notional, so even a validated result is research-only under P0. Trading it needs an owner policy decision (P1 is research-only). At 0.01 lot, a 2-pip net edge on about 500 pair-days a year is about $100 a year.

## 7. Implementation and verification (when run)
- Code in `outputs/code/m59_test.py` (engine-v2 fill semantics), plus an independent re-implementation (integer price points, own parser) that must reproduce pair-day counts and means exactly before any verdict is reported.
- Every pair-day is written to a ledger with entry and exit times in server time, UTC and New York time.
- Unit tests:
  - ET-to-server conversion across 2015-2017 mismatch weeks;
  - exit-bar selection;
  - the fail-closed rules.
- The shared registry row `SON-M59-SPEC` is updated with the verdict. No other file in any project is changed.
