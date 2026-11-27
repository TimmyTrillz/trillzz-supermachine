# M68 low-tick-volume daily FX reversal: RESULT (2026-11-27). FAIL

- **Run:** sealed `58fad230` (`M68_PREREGISTRATION.md`), run ONCE with `outputs/code/m68_backtest.py`.
- **Outputs:** `m68_backtest_result.json`, `m68_trades.csv`.

## Sealed run (the verdict)
| Item | Result | Needed |
|---|---|---|
| Ran until | **halted 2010-05-07**: −6% total stop hit after 69 trading days (276 legs) | no halt |
| Net | −$306.76 (−1.9% a month) | > 0 in both halves |
| t-stat (daily net) | −1.49 | ≥ 3.36 |
| Exits | 252 time, 20 stop, 4 halt | — |
| **Verdict** | **FAIL** (all three pass rules fail) | |

## Diagnostic (disclosed; NOT a verdict; same rules with the halt and daily pause switched off, 2010–2024)
- **Net:** **gross +$3,167, costs −$15,987, net −$12,820**, with 0 of 15 years positive (t = −7.2).
- **Gross edge per leg:** about $0.21, i.e. about **0.014 SD**. The published CLS result is 0.115.
  - **What this means:** MT5 tick volume does **not** carry the information CLS volume does. This agrees with Sonnet H4 (M52: "volume adds nothing vs range-matched control").
- **Costs:** C14 costs on 4 legs a day are about 5× the gross edge.

## Conclusion
- **M68 is closed.** No rescue variants: other volume windows, pair sets or holds would be new hypotheses on a proxy shown to carry almost no information.
- **The only route to the published edge** is real CLS daily volume. That is paid data and True Opus's M37 (awaiting a quote).


> **ID correction (2026-11-27, from True Opus):** True Opus had claimed M68–M79 first. In this workspace, **'M68' (low-tick-volume reversal) is now M81**. File names and the sealed preregistration keep the old label; the seal is unchanged.
