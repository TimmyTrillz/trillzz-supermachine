# S034 FINAL ROBUSTNESS (frozen)

**Verdict: S034 is NOT a validated or profitable strategy. These are sensitivity analyses, not optimisation; no clock offset or schedule was selected, and none is recommended on the basis of these numbers.** The original S034 code, parameters, signals and results are frozen and unchanged (SHA-256 below). All tests use engine v2 with identical base/stress cost assumptions, 2023-2024 data only (no 2025-26 data opened).

## 0. Frozen assets

| File | SHA-256 |
|---|---|
| outputs/signals/S034.csv | `fc80930e62047080f20c3814e7ca65ee8e9e5c15eb255d081d8eaa9b65b3836e` |
| outputs/code/engine.py | `8fd99c0f440b7246c83999de8d5874fdd9e3ccf8eb001ad16b2277945f1b1d65` |
| outputs/code/engine_v2.py | `7380ce17190998ba864f39e02852a939e4746dffca1e7703f7ac6be6120a49dd` |
| outputs/code/run_next.py | `459042336fe8863a2f73bf5b9ab25ba4f52d7ab41776a01ffbeab9b28f4e6754` |

Schedule T0 regenerated from the same rule reproduces the frozen signal timestamps exactly: **True** (519 signals).

## 1. Intended European-session hours (reconstruction)

Intended window (from Krohn et al. and Breedon & Ranaldo): start = 07:00 London local (Europe's trading open); end = 08:00 New York local (US open and about the ECB-fix hour; Krohn pre-ECB window 02:00-08:15 ET). Broker clock ASSUMED = New York + 7h year-round (supported by the weekly open Monday 00:00 and by Section 2 below; not confirmed by the broker). Rules coded: US DST 2nd Sun Mar -> 1st Sun Nov; UK/EU DST last Sun Mar -> last Sun Oct.

| Regime | 07:00 London in UTC | in New York | Broker start | End 08:00 NY in UTC | End in broker | Original schedule start (broker) | Original schedule in UTC | Match? |
|---|---|---|---|---|---|---|---|---|
| both on summer time | 06:00 | 02:00 EDT | 09:00 | 12:00 | 15:00 | 09:00 | 06:00 | yes |
| both on standard time | 07:00 | 02:00 EST | 09:00 | 13:00 | 15:00 | 09:00 | 07:00 | yes |
| MISMATCH: US on DST, UK on standard (spring, ~2-3 weeks) | 07:00 | 03:00 EDT | **10:00** | 12:00 | 15:00 | 09:00 | 06:00 | **no (starts 1h early; window 5h not 6h)** |
| MISMATCH: UK back on standard, US still on DST (autumn, ~1 week) | 07:00 | 03:00 EDT | **10:00** | 12:00 | 15:00 | 09:00 | 06:00 | **no** |

Counts in the 2023-24 weekday sample: {"MISMATCH(US_DST,UK_std)": 35, "both_summer": 305, "both_winter": 181}. Mismatch days = 35; whole ISO weeks excluded = 7 (35 weekdays). Frankfurt/CET-based reading of 'Europe' would move the window by another hour; the papers' table (Breedon & Ranaldo) uses +5h vs New York, i.e. London, which I follow.

## 2. Evidence for the broker-clock assumption (tick-volume profiles)

If the broker clock followed New York (DST-aligned), the 15-minute tick-volume profile in broker time should be the same in summer and winter (lag 0 correlation maximal). A fixed-UTC+2 server would instead show the winter profile shifted by 4 quarter-hours (1h) relative to summer.

| Pair | best lag (quarter-hours) | corr lag 0 | corr lag +4 | corr lag -4 | top-5 bins summer | top-5 bins winter |
|---|---|---|---|---|---|---|
| EURUSD | 0 | 0.9743 | 0.7882 | 0.7832 | 15:30, 17:00, 16:30, 16:45, 17:45 | 15:30, 17:00, 16:30, 17:45, 16:45 |
| GBPUSD | 0 | 0.9781 | 0.7891 | 0.7915 | 15:30, 17:00, 16:30, 17:45, 16:45 | 15:30, 17:00, 16:30, 16:45, 17:45 |

(mismatch weeks excluded; months May-Sep vs Dec-Feb.) A best lag of 0 with clearly higher correlation than lag +-4 supports the NY-aligned clock assumption; it does not prove it, and does not confirm the +7h offset itself (a NY-aligned clock offset by any constant would look the same), which rests on Monday 00:00 = 17:00 New York Sunday.

## 3. Results by schedule (identical costs; no selection)

Format for yearly cells: trades / net USD (base) / net pips per trade (base, incl. 0.7 pip commission) / profit factor / max daily-equity drawdown USD. Gross = zero-cost mean pips per trade of the same trades. Bootstrap = moving-block (10 trades), 5000 resamples, seed 20261119.

### All weeks

| Schedule | n | gross pips/trade (2023 / 2024) | net pips base [95% CI] | t | net USD base | PF | maxDD $ | net USD stress | 2023 (base) | 2024 (base) | 2023 (stress net USD) | 2024 (stress net USD) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 original broker-clock schedule (09:00-15:00) | 519 | 1.559 (1.638 / 1.48) | 0.125 [-1.722, 1.878] | 0.12 | 6.47 | 1.013 | 38.31 | -41.14 | 259 / 3.9 / 0.151 / 1.014 / 29.79 | 260 / 2.57 / 0.099 / 1.012 / 35.99 | -19.47 | -21.67 |
| T1 clock shifted -1h (08:00-14:00) | 519 | 0.622 (0.713 / 0.532) | -0.827 [-2.614, 0.925] | -0.81 | -42.93 | 0.911 | 71.68 | -91.13 | 259 / -20.63 / -0.797 / 0.923 / 45.48 | 260 / -22.3 / -0.858 / 0.896 / 45.07 | -44.39 | -46.74 |
| T2 clock shifted +1h (10:00-16:00) | 519 | 1.15 (1.1 / 1.199) | -0.339 [-2.737, 1.857] | -0.26 | -17.6 | 0.972 | 62.53 | -76.12 | 259 / -13.56 / -0.524 / 0.962 / 56.13 | 260 / -4.04 / -0.155 / 0.985 / 47.12 | -48.48 | -27.63 |
| T3 timezone-aware (07:00 London -> 08:00 NY; 10:00 start in mismatch weeks) | 519 | 1.41 (1.625 / 1.196) | -0.023 [-1.941, 1.674] | -0.02 | -1.17 | 0.998 | 47.26 | -48.72 | 259 / 3.65 / 0.141 / 1.013 / 31.35 | 260 / -4.82 / -0.185 / 0.978 / 43.38 | -19.65 | -29.06 |

### Excluding EU/US DST-mismatch weeks

| Schedule | n | gross pips/trade (2023 / 2024) | net pips base [95% CI] | t | net USD base | PF | maxDD $ | net USD stress | 2023 (base) | 2024 (base) | 2023 (stress net USD) | 2024 (stress net USD) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| T0 original broker-clock schedule (09:00-15:00) | 484 | 1.55 (1.743 / 1.354) | 0.102 [-1.871, 1.879] | 0.1 | 4.94 | 1.011 | 39.17 | -39.87 | 244 / 5.55 / 0.227 / 1.023 / 32.17 | 240 / -0.61 / -0.025 / 0.997 / 39.17 | -16.91 | -22.95 |
| T1 clock shifted -1h (08:00-14:00) | 484 | 0.474 (0.432 / 0.517) | -0.984 [-2.954, 0.744] | -0.97 | -47.63 | 0.892 | 68.46 | -92.76 | 244 / -26.72 / -1.095 / 0.889 / 50.74 | 240 / -20.91 / -0.871 / 0.895 / 43.68 | -49.31 | -43.45 |
| T2 clock shifted +1h (10:00-16:00) | 484 | 1.23 (1.296 / 1.163) | -0.278 [-2.864, 1.994] | -0.21 | -13.47 | 0.976 | 57.28 | -69.25 | 244 / -8.96 / -0.367 / 0.972 / 47.92 | 240 / -4.51 / -0.188 / 0.982 / 50.08 | -43.04 | -26.2 |
| T3 timezone-aware (07:00 London -> 08:00 NY; 10:00 start in mismatch weeks) | 484 | 1.55 (1.743 / 1.354) | 0.102 [-1.912, 1.85] | 0.1 | 4.94 | 1.011 | 39.17 | -39.87 | 244 / 5.55 / 0.227 / 1.023 / 32.17 | 240 / -0.61 / -0.025 / 0.997 / 39.17 | -16.91 | -22.95 |

## 4. Original vs timezone-aware schedule

T3 differs from T0 only on mismatch-week days (start 10:00 instead of 09:00). All-weeks base net USD: T3 -1.17 vs T0 6.47; excluding mismatch weeks both give 4.94 (identical rows, consistency check). So the entire 7.64 USD gap between the two schedules comes from 35 mismatch-week trades (about 7% of trades): the sign of S034's tiny base total flips depending on how ~35 trades are scheduled. That is what noise around zero looks like; it is not evidence that the timezone-aware schedule is better or worse. Neither schedule is approved.

Clock-shift sensitivity (not optimisation): -1h gives base net -42.93 USD and +1h gives -17.6 USD, both negative and both with stress-cost losses; the small positive base total of the original schedule is therefore fragile to a one-hour clock error, which is a further reason not to rely on it. I have not chosen, and will not choose, a schedule by these numbers.

## 5. Reconciliation: +1.89 gross pips (diagnostic) vs about +0.125 net pip (strategy)

| Step | Mean pips per trade |
|---|---|
| 1 diagnostic: open(09:00)->open(15:00), SELL pips, days with 09:00/15:00/23:00 bars (n=510) | 1.886 |
| 2 same measure on the strategy's own 519 trade days (those with 09:00 and 15:00 bars; n=518) | 1.833 |
| 3 actual strategy exit rule, NO stop/target, zero cost (exit = close of 14:45 bar; n=519) | 1.848 |
| 4 + 50-pip stop and 100-pip target, zero cost (this is the 'gross' strategy mean) | 1.559 |
| 5 + modelled spread (0.7 pip; SELL pays at exit) and spread-induced extra stop-outs, no commission | 0.825 |
| 6 + commission $0.07/round trip = 0.7 pip => NET pips per trade (base) | 0.125 |

Interpretation (all numbers from the table above and the cost model):
- Step 1 -> 2: dropping/adding a few days (510 vs 519 sample) changes the mean slightly (sampling noise of a ~25-pip-sd series).
- Step 2 -> 3: the strategy exits at the close of the 14:45 bar and the diagnostic uses the 15:00 open; differences are small but non-zero (bar-to-bar change).
- Step 3 -> 4: the 50-pip stop (hit 21 times in zero-cost run) removes the tail of favourable moves AND losses, net lowering the mean.
- Step 4 -> 5: the modelled 0.7-pip spread (SELL pays the ask at exit) plus spread-induced extra stop-outs (22 stops with spread vs 21 without) reduce the mean by ~0.7 pip.
- Step 5 -> 6: the $0.07 round-trip commission is 0.7 pip at 0.01 lot and is the second half of the cost hurdle (total modelled cost 1.4 pips).
So the 1.89-pip diagnostic is a **gross, mid-style, cost-free event mean**; after executed-strategy mechanics and 1.4 pips of modelled cost, roughly 0.1 pip per trade remains, which is statistically indistinguishable from zero (see CI in section 3) and negative under stress costs (spread x1.5 + 0.3 pip slippage per side = about 2.65 pips round trip). The diagnostic therefore cannot be read as expected profit.

## 6. Conclusions (frozen)
- Under every schedule and cost level the strategy's net result is within noise of zero (base) or negative (stress); no schedule is approved and none is selected.
- The timezone-aware correction and the exclusion of DST-mismatch weeks do not rescue or destroy the result; they are small perturbations relative to the 1.4 pip cost hurdle.
- S034 remains: **REJECTED as a trading strategy; retained as a documented weak, cost-limited time-of-day tendency consistent with the literature** (Breedon & Ranaldo; Krohn et al's pre-ECB-fix USD appreciation). Not recommended for referee holdout. No further S034 variants will be tried.

## 7. Limitations
- Broker clock offset and DST behaviour remain assumptions (Section 2 supports only that the clock is DST-aligned with a NY-type server).
- Constant-spread cost model; real 09:00-15:00 EURUSD spreads could be lower or higher; swap not modelled.
- Both years were observed before this audit; sensitivity analyses are descriptive, not an out-of-sample test.
