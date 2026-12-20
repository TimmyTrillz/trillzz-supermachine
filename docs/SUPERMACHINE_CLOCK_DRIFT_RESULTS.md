# Offline same-clock drift results

**NO-GO.** The [frozen candidate](SUPERMACHINE_CLOCK_DRIFT_REGISTRATION.md) failed its feasibility gate on newly retrieved October 2026 HistData bid/ask data. September was warm-up. November was not opened. The draft PR and broker-gated sign-transition rule were left as they were.

| October 2026 feasibility metric | Result |
| --- | ---: |
| Weekdays | 22 |
| Candidate nominations | 48 |
| Executed and timely closes after shared-account constraints | 48 |
| Fills per week | 10.91 |
| Required net per fill for $7.94/week | $0.73 |
| Median best executable after-cost liquidation per fill | $0.40 |
| Observed frequency × favorable median | $4.39/week |

The last two values grant favorable exits in hindsight. They describe liquidation opportunities and do not measure trading returns. The pace gate therefore prevented the actual P&L comparison against same-entry opposite direction, unconditional long USD and cash. There is no validated progress toward the $400 target. The threshold shortfall was about $0.33 per filled trade at observed frequency. Keeping the $0.40 proxy constant would require about 19.7 fills per week, beyond the schedule's 15-slot maximum. Frequency alone cannot close the measured payoff gap. Close this clock-drift rule.

The 07:10, 10:20 and 13:30 starts produced 9, 17 and 22 fills respectively. All reached their scheduled closes on timely paths. No stop-gap loss occurred. Reproduction to retain the private path evidence yielded identical nominations and feasibility figures.

Next, screen for higher payoff per executable fill at the same cap before scoring another direction. Use the recorded October pair/window paths to quantify where the existing candidate's small payoff occurred. Freeze a distinct predictor on separable dates only if there is enough after-cost movement on its own nominated trades at their measured frequency. Do not open November to repair the rejected rule.

## Reproduce the screen

From the research checkout, use Python 3.11+ with IANA time-zone data. Place the five October ASCII tick ZIPs in `$work/clock-drift`, the existing September ZIPs in their research directories, and the fixed illustrative configuration at `$work/five-year/base.json`. The private receipt records source archive hashes. [HistData source](https://www.histdata.com/download-free-forex-historical-data/)

```powershell
python supermachine_clock_drift.py "$work" --screen-audit "$private/supermachine-clock-drift-paths.json" > "$private/supermachine-clock-drift-first.json"
python -m unittest discover -s tests
```

Keep all quote, signal and path artifacts private. No broker session, order or purchase was used.
