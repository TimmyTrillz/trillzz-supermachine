# Hunt H1 result: 0 of 12 survived training, so no validation was run and there are no winners

Date 2026-11-27 · model claude-opus-5-5 · sealed e2ccb86e · `src/hunt_h1.py` (tests `tests/test_hunt_h1.py`, 3/3) ·
`train.csv`, `result.json`.

**Survival bar (training 2010-2017):** twin z >= 2.638 (Bonferroni over 12) AND net > 0 at FundedNext costs.

| ID | Strategy | Trades/mo | Gross | Net (FN costs) | Twin z | Years + | Survives |
|---|---|---|---|---|---|---|---|
| M68 | Gold London-open continuation | 21.4 | +$413 | -$305 | 1.82 | 2/8 | no |
| M74 | Gold daily reversal (physical dip buying) | 20.0 | +$572 | -$99 | 0.92 | 4/8 | no |
| M77 | Gold -> AUD/NZD intraday | 20.7 | +$227 | -$626 | 0.75 | 1/8 | no |
| M70 | Gold NY follows London | 20.1 | +$276 | -$401 | 0.60 | 3/8 | no |
| M76 | Equity sell-off -> gold next day | 18.4 | +$234 | -$229 | 0.52 | 2/6 | no |
| M73 | Gold AM-fix -> PM-fix continuation | 21.0 | +$91 | -$615 | 0.26 | 3/8 | no |
| M72 | Dollar move -> gold, same day | 20.2 | +$90 | -$588 | 0.19 | 3/8 | no |
| M71 | Gold COMEX-settlement reversal | 20.1 | -$11 | -$688 | -0.06 | 0/8 | no |
| M75 | Dollar move -> gold next day | 20.0 | -$136 | -$807 | -0.22 | 3/8 | no |
| M69 | Gold COMEX-open continuation | 21.0 | -$234 | -$939 | -0.83 | 1/8 | no |
| M78 | Gold -> AUD/NZD next day | 21.0 | -$408 | -$1,275 | -0.84 | 1/8 | no |
| M79 | Equity -> risk currencies next day | 18.9 | -$1,236 | -$2,406 | -3.24 | 0/6 | no |

Units: gold per 1 oz, FX per 0.01 lot per leg, over 8 years.

## Notes
- **Best case:** none came near the bar. The best, M68, has z 1.82 against 2.638 needed, and is negative after costs.
- **M79 is strongly negative** (z -3.24): risk currencies *reversed* the day after equity moves.
  - Reversing it now would be choosing a rule after seeing the result, so it is not done.
  - It may be logged as an idea for a separately sealed future test with its own reason. It must not be added to
    this batch.
- **All 12 lose at FundedNext costs in training.**
- **Clock:** 2010-2014 intraday times are on the unverified clock. That can blur intraday edges but cannot create
  false ones.
- **Validation 2018-2024 was never touched** for any strategy. Those years stay unseen for future sealed tests of
  *other* mechanisms.
