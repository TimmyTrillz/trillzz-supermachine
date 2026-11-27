# Broker timezone verification (FOMC statement test)

**Question:** which clock does the broker use? Three hypotheses:
- **H_EU**: UTC+2 in winter, UTC+3 under EU summer time (the working assumption since batch 1)
- **H_NY**: UTC+2/+3 switching on US DST dates (the common 'New York close = 00:00' MT4/MT5 convention)
- **H_FIX2**: fixed UTC+2 with no DST

**Event:** the FOMC statement. Dates come from the Federal Reserve calendar (https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm, read 2026-11-20). The 2:00 pm ET release time is general knowledge; the page fetch did not state it. 14:00 ET is 18:00 UTC under US summer time and 19:00 UTC under US winter time.

The hypotheses predict different broker times only in DST-mismatch weeks (US on summer time, EU not yet or no longer). Those weeks are 2023-03-22, 2023-11-01 and 2024-03-20. Fixed UTC+2 also differs on every summer date.

Observed = open time of the largest-range EURUSD bar between broker 17:00 and 23:45 on the statement day.

| Date | US DST | EU DST | H_EU predicts | H_NY predicts | H_FIX2 predicts | Observed | Range pips | Match |
|---|---|---|---|---|---|---|---|---|
| 2023-02-01 | False | False | 21:00 | 21:00 | 21:00 | 21:30 | 85.2 | H_EU, H_NY, H_FIX2 |
| 2023-03-22 | True | False | 20:00 | 21:00 | 20:00 | 20:00 | 65.9 | H_EU, H_FIX2 |
| 2023-05-03 | True | True | 21:00 | 21:00 | 20:00 | 21:00 | 43.4 | H_EU, H_NY |
| 2023-06-14 | True | True | 21:00 | 21:00 | 20:00 | 21:00 | 54.3 | H_EU, H_NY |
| 2023-07-26 | True | True | 21:00 | 21:00 | 20:00 | 21:30 | 46.9 | H_EU, H_NY |
| 2023-09-20 | True | True | 21:00 | 21:00 | 20:00 | 21:00 | 53.4 | H_EU, H_NY |
| 2023-11-01 | True | False | 20:00 | 21:00 | 20:00 | 20:30 | 33.9 | H_EU, H_FIX2 |
| 2023-12-13 | False | False | 21:00 | 21:00 | 21:00 | 21:00 | 66.5 | H_EU, H_NY, H_FIX2 |
| 2024-01-31 | False | False | 21:00 | 21:00 | 21:00 | 22:00 | 45.6 | none |
| 2024-03-20 | True | False | 20:00 | 21:00 | 20:00 | 20:00 | 33.7 | H_EU, H_FIX2 |
| 2024-05-01 | True | True | 21:00 | 21:00 | 20:00 | 21:30 | 44.1 | H_EU, H_NY |
| 2024-06-12 | True | True | 21:00 | 21:00 | 20:00 | 21:00 | 25.8 | H_EU, H_NY |
| 2024-07-31 | True | True | 21:00 | 21:00 | 20:00 | 21:30 | 16.0 | H_EU, H_NY |
| 2024-09-18 | True | True | 21:00 | 21:00 | 20:00 | 21:00 | 36.9 | H_EU, H_NY |
| 2024-11-07 | False | False | 21:00 | 21:00 | 21:00 | 21:30 | 32.2 | H_EU, H_NY, H_FIX2 |
| 2024-12-18 | False | False | 21:00 | 21:00 | 21:00 | 21:00 | 73.5 | H_EU, H_NY, H_FIX2 |

**Score (out of 16)**: H_EU=15, H_NY=12, H_FIX2=7

Combined with the batch-1 payroll evidence (US 08:30 ET release at broker 14:30 on 2023-11-03 and 2024-11-01, otherwise 15:30), this is strong internal evidence for H_EU. It is still **not a broker document**: the broker is unidentified, so no published server-time statement can be checked. Label: **SUPPORTED BY DATA, UNVERIFIED BY BROKER DOCUMENTATION**.
