# Point-in-time policy-rate dataset

Built by `src/build_rate_dataset.py` from the raw official files listed in OFFICIAL_SOURCE_REGISTRY.md.

| File | Contents |
|---|---|
| `outputs/v9/POLICY_RATES_DAILY.csv` | Calendar-daily in-force policy rate, 1999-01-04..2024-12-31, for USD (Fed target, range midpoint from Dec 2008), EUR (ECB deposit facility rate), GBP (Bank Rate), AUD (RBA cash-rate target), NZD (RBNZ OCR from 17 Mar 1999). Values are carried forward from the last official observation |
| `outputs/v9/RATE_CHANGE_EVENTS.csv` | Every change of 5 bp or more: currency, first in-force date, old and new rate, bp change, source. 2000-2022-08 counts: USD 61, EUR 40, GBP 42, AUD 57, NZD 60. 2022-10..2024-12: USD 9, EUR 12, GBP 9, AUD 8, NZD 8 |
| `outputs/v9/FX_H10_DAILY.csv` | Fed H.10 noon NY rates for the four pairs, 1999-01-04..2022-09-30 (pre-test only) |
| `outputs/v9/rate_dataset_checks.json` | Embargo checks (last dates), BIS cross-checks, event counts |

**Point-in-time rule.** A row dated D gives the rate **in force on D**. Decisions are announced on or before their
effective date, so a rate dated D is public by the end of D. Signals may use it only from the first price strictly after
D. Some FOMC changes in FRED are dated on the announcement day (Dec 2015, Dec 2016); the rule is still causal there.

**Known limits:**
- Release *times* are not encoded, because they were only partly verified.
- RBNZ was not cross-checked against the RBNZ's own site (HTTP 403).
- These are policy rates, not market interbank or OIS rates, and not broker swap rates.

**Embargo:** server-side end dates, and the build script raises on any later row. Max dates: rates 2024-12-31, FX
2022-09-30.
