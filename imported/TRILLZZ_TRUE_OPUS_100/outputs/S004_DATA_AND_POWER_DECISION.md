# S004 data and power decision (batch 7)

Date: 2026-11-20. Model: claude-opus-5-5.

## Decision: S004 remains BLOCKED_DATA under its original preregistration
| Question | Answer | Evidence |
|---|---|---|
| Can all five daily, local-currency equity inputs be obtained free, with known timing and verified permission? | **No** | EQUITY_SOURCE_FEASIBILITY.md |
| Would 84 month-ends (2018-24) satisfy the preserved Q1 threshold? | Yes (84 ≥ 60) | S004_UPDATED_POWER_ASSESSMENT.md |
| Would 84 month-ends give adequate power for the real (not 10%) signal size? | **No:** expected pooled t ≈ 1.35 (2.1 without the regime adjustment) vs 3.34 needed | same |
| Is the expected after-cost value material even if the effect is real? | **No:** +0.3 / +0.7 pips per trade (EUR / GBP, about $0.03-0.07 at 0.01 lot); negative for AUD / NZD, the only legs P0 allows | same |
| Was 2018-22 FX downloaded? | **No** (220 files, about 3.2 GB): no approved test would use it | HISTORICAL_EXTENDED_DATA_MANIFEST.md |
| Were directional S004 returns computed? | **No** | gate rule |
| Was an EA or strategy created? | **No** | - |

## Classification rules applied
- **No modification:** the original S004 hypothesis and gate thresholds are **unchanged**.
- **Not adopted** (any of these would be a **new, exploratory** hypothesis):
  - a USD-only signal;
  - converted USD-denominated Nasdaq indices;
  - a monthly-average signal.
- **Not labelled confirmatory:** no S004 result exists, confirmatory or otherwise.

## Stop rule (Part G)
The search for S004 equity data **ends here**.

**Reopen only if the owner supplies, or authorises, one of these:**
- a licence-verified daily local-currency index source for the euro area, UK, Australia and New Zealand;
- written permission from Nasdaq for the FRED-hosted series, together with local-currency versions and documented
  close times.

**Even then:** the power assessment shows the expected economic value is close to zero after costs.
