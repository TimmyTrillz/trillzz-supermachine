# RESEARCH DIAGNOSTICS - NEXT PHASE

Pre-registration: `NEXT_BATCH_REGISTER.csv` SHA-256 `fd2bf5bbf87e11b1aba90e529155ce07223c57c2f4054759d9380ce165a3b304`, written NEXT_BATCH_REGISTER.csv **before** any diagnostic ran (scripts assert the hash). All statistics are produced by `outputs/code/diagnostics_next.py` (stdlib; moving-block bootstrap, 5000 resamples, seed 20261119) on 2023-2024 data only (2022 only as look-back). Nothing from 2025-26 was accessed.

## Honest framing
- **Both years were already observed during batches 1-2**; 2024 is therefore not a clean out-of-sample test, and my choice of hypotheses was influenced by earlier results.
- **Multiplicity:** 5 hypotheses, 6 decisive primary tests (2 S034 legs, S035, S036, S037, S039); the 95% intervals below are NOT multiplicity-corrected. A borderline pass would not survive correction.
- **Power:** weekly tests have ~100 observations (~2 years); effects of realistic size (Sharpe ~0.5) are not detectable. A failed weekly test means 'no evidence', not 'no effect'.
- Units are pips of gross price movement in the traded direction **before** costs; break-even = modelled base round-trip cost (spread + $0.07 commission = 0.7 pip).

## 1. What I actually read (full text vs abstract) and what it implies

| Hypothesis | Source (full text retrieved?) | Method as actually described | Limitations / correction recorded |
|---|---|---|---|
| S034 | Breedon & Ranaldo, SNB WP 2011-4 (Nov 2010) - **full text read** | EBS (inter-dealer) data 1997-2007, six crosses; hourly mid-quote returns by trading session (Europe 07-15 local, US 08-16 NY etc.), t-tests + GARCH + sign tests; trading rule: short base currency in its own hours, long in counter-currency hours, using bid/ask | After bid/ask costs only EURUSD was profitable (Sharpe ~1.3 morning short, ~0.9 afternoon long); GBPUSD and AUDUSD were **not**; sample ends 2007; EBS covers <5% of GBPUSD/AUDUSD; no holiday filter. My window mapping and broker-clock offset are assumptions. |
| S035 | Baltas & Kosowski, EFMA draft (Jun 2012) - **full text read** | Sign of past J-period return, hold K, inverse-vol weighted over 71 futures, 1978-2012 | **Correction:** the paper has no regression-t-stat trend filter (my plan wrongly implied it; dropped). Results exclude transaction costs; daily strategies weaken after 1995; best (J,K) chosen in-sample. Moskowitz et al (2012) full text NOT retrieved. |
| S036 | Moreira & Muir, JF 2017 - **full text read** | Scale monthly factor returns by inverse of previous-month realised variance (equity factors and the currency carry factor); costs of 1-4bp considered | Continuous scaling of factor portfolios, monthly; my binary weekly gate on spot trend signals is an unsupported adaptation; carry factor is not spot trend. |
| S037 | Verdelhan (NBER/JF version, Oct 2013) - **full text read** | Dollar factor = average change vs USD; explains 20-90% of exchange-rate variation **contemporaneously** | Paper explicitly warns this is not forecastability -> no evidence for a trend strategy; analogy only. |
| S039 | Menkhoff, Sarno, Schmeling & Schrimpf, JFE 2012 - full text retrieved but two-column PDF only partially parsed | Up to 48 currencies, Jan 1976-Jan 2010, monthly end-of-month spot/forward, formation/holding 1-12 months, bid-ask adjusted | Profits partly explained by transaction costs; strongest in high-idiosyncratic-volatility / hard-to-arbitrage currencies, i.e. weakest for four liquid majors. |

## 2. S034 home-hours (daily event study; traded-direction gross pips per trade)

Leg A = open 09:00 to open 15:00 broker (EUR session), traded SELL for EUR/GBP; AUD/NZD use 02:00-08:00 SELL. Leg B = open 15:00 to open 23:00, traded BUY. 10-day blocks.

| Pair | Leg | n | mean | sd | naive t | 95% CI | 90% CI | 2023 | 2024 | break-even | Pre-registered verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| AUDUSD | legA_local-session SELL | 509 | -0.483 | 19.966 | -0.55 | [-1.964, 1.291] | [-1.734, 1.012] | -1.362 (n=254) | 0.392 (n=255) | 1.7 | secondary (no decision) |
| AUDUSD | legB_US-session BUY | 509 | -0.38 | 29.451 | -0.29 | [-2.749, 1.797] | [-2.381, 1.371] | 0.746 (n=254) | -1.502 (n=255) | 1.7 | secondary (no decision) |
| NZDUSD | legA_local-session SELL | 509 | 0.356 | 18.037 | 0.45 | [-0.953, 1.828] | [-0.715, 1.618] | -0.898 (n=254) | 1.605 (n=255) | 2.1 | secondary (no decision) |
| NZDUSD | legB_US-session BUY | 509 | 0.058 | 27.266 | 0.05 | [-2.26, 2.215] | [-1.932, 1.873] | 1.074 (n=254) | -0.955 (n=255) | 2.1 | secondary (no decision) |
| EURUSD | legA_local-session SELL | 510 | 1.886 | 24.932 | 1.71 | [0.005, 3.564] | [0.302, 3.242] | 1.775 (n=255) | 1.998 (n=255) | 1.4 | **SUPPORTED** |
| EURUSD | legB_US-session BUY | 510 | 0.034 | 35.756 | 0.02 | [-2.945, 2.903] | [-2.447, 2.478] | 0.923 (n=255) | -0.855 (n=255) | 1.4 | NOT SUPPORTED |
| GBPUSD | legA_local-session SELL | 510 | 1.686 | 32.921 | 1.16 | [-1.104, 4.142] | [-0.717, 3.615] | 2.562 (n=255) | 0.809 (n=255) | 1.7 | secondary (no decision) |
| GBPUSD | legB_US-session BUY | 510 | 1.711 | 44.179 | 0.87 | [-2.058, 5.188] | [-1.454, 4.669] | 3.443 (n=255) | -0.022 (n=255) | 1.7 | secondary (no decision) |

EURUSD leg A passed all four pre-registered criteria, but only barely: gross mean 1.886 pips vs 1.4 pip break-even, 95% CI lower bound 0.005 pip (seed-dependent), naive t 1.71, effect size 0.076 sd per trade. It fails any multiplicity correction. Leg B (US-session BUY) is null, consistent with the paper's finding that the effect is concentrated in the European morning for EUR/USD. GBPUSD points the same way but is not significant; AUD/NZD show nothing (paper also found no profitability there).

Exploratory hour-of-day open-to-open means (pips) per pair and year are stored in `data_checks/diagnostics_next.json` (`hourly_profile_pips_open_to_open`); not used for any decision.

## 3. S035 weekly time-series momentum (continuation-signed next-week pips, pooled over 4 pairs)

Primary (pre-registered) J = 8 weeks; J = 1, 4, 12 are non-decisive sensitivities. Weeks resampled jointly across pairs, 4-week blocks.

| Lookback | n weeks | mean | sd | naive t | 95% CI | 90% CI | 2023 | 2024 | break-even | verdict |
|---|---|---|---|---|---|---|---|---|---|---|
| J=8w | 98 | -3.651 | 68.662 | -0.53 | [-19.483, 7.484] | [-17.514, 5.439] | -9.064 (n=48) | 1.545 (n=50) | 1.73 | NOT SUPPORTED (primary) |
| J=1w | 99 | 1.873 | 65.855 | 0.28 | [-11.607, 12.864] | [-9.609, 10.805] | -2.826 (n=49) | 6.477 (n=50) | 1.73 | sensitivity |
| J=4w | 98 | 6.061 | 67.292 | 0.89 | [-7.339, 16.962] | [-5.054, 15.084] | 2.407 (n=48) | 9.569 (n=50) | 1.73 | sensitivity |
| J=12w | 97 | -3.656 | 70.22 | -0.51 | [-18.593, 6.865] | [-16.384, 4.937] | -9.105 (n=47) | 1.466 (n=50) | 1.73 | sensitivity |

Primary J=8: negative pooled mean and negative in 2023. The four lookbacks disagree in sign (J=4 and J=1 positive, J=8 and J=12 negative) and all intervals include 0: no evidence of weekly trend persistence in these four pairs over 2023-24. S035 not implemented.

## 4. S036 volatility-gate diagnostic (overlay on S035, never a standalone strategy)

`{"low": {"n": 241, "mean": -13.988, "sd": 92.198, "2023": {"n": 89, "mean": -33.652}, "2024": {"n": 152, "mean": -2.474}}, "mid": {"n": 83, "mean": 18.006, "sd": 91.776, "2023": {"n": 45, "mean": 15.951}, "2024": {"n": 38, "mean": 20.439}}, "high": {"n": 10, "mean": 4.85, "sd": 86.652, "2023": {"n": 1, "mean": 90.8}, "2024": {"n": 9, "mean": -4.7}}, "diff_lowmid_minus_high": {"point": -10.642, "ci90": [-95.358, 27.387], "warmup": "min 20 prior weeks per pair -> 2023 coverage partial", "n_pairweeks": 334}, "diff_2023": -107.794, "diff_2024": 6.809}`

Pre-registered criteria failed (wrong sign pooled; CI includes 0). The expanding-window tercile rule was nearly uninformative: with 2022 high-volatility history in the cutoffs, 241 of 334 pair-weeks fell in 'low' and only 10 in 'high'. I did not re-define the terciles after seeing this (that would be post-hoc tuning); a better design would need more history. Not implemented, not counted as a discovery.

## 5. S037 dollar-factor weekly trend (J=4w)

| n weeks | mean | sd | naive t | 95% CI | 90% CI | 2023 | 2024 | break-even | verdict |
|---|---|---|---|---|---|---|---|---|---|
| 96 | 5.652 | 81.127 | 0.68 | [-6.618, 17.774] | [-4.72, 15.951] | 8.643 (n=47) | 2.783 (n=49) | 1.73 | NOT SUPPORTED (90% CI lower bound below 0) |

Positive point estimate in both years but indistinguishable from zero (only ~96 weeks, highly autocorrelated factor), consistent with the source's own statement that the factor evidence is contemporaneous. Not implemented.

## 6. S039 cross-sectional momentum (J=4w; top-minus-bottom pair, gross pips per week)

| n weeks | mean | sd | naive t | 95% CI | 90% CI | 2023 | 2024 | break-even | verdict |
|---|---|---|---|---|---|---|---|---|---|
| 96 | -13.801 | 76.088 | -1.78 | [-31.931, 3.826] | [-28.99, 0.982] | -1.747 (n=47) | -25.363 (n=49) | 3.47 | NOT SUPPORTED |

Negative in both years (2024 naive t about -2.7): among these four pairs the past 4-week winner **underperformed** the loser (reversal, not momentum). Not traded in reverse - that would be a new, post-hoc hypothesis requiring its own registration. Not implemented.

## 7. Strategy trial that followed (only the one supported leg)

S034 EURUSD leg A, one pre-registered configuration (SELL at 09:00 broker, stop 50, target 100, hold 24 bars, 0.01 lot), engine v2: signals `signals/S034.csv` (sha256 `fc80930e62047080...`).

| Scenario | trades | net 2023 | net 2024 | total net | PF | max daily-equity DD | exits |
|---|---|---|---|---|---|---|---|
| base | 519 | $3.9 | $2.57 | $6.47 | 1.014/1.012 | $38.31 | {'stop': 22, 'gap_flat': 1, 'time': 492, 'target': 4} |
| stress | 519 | $-19.47 | $-21.67 | $-41.14 | 0.932/0.905 | $70.72 | {'stop': 22, 'gap_flat': 1, 'time': 492, 'target': 4} |

Gross (zero-cost) mean per trade = 1.559 pips (engine v2, includes stop/target effects). Net per-trade expectancy for cost assumptions (spread pips, commission $/lot round trip) - **hypothetical cost grid, not broker terms**:

| spread (pips) \ commission ($/lot RT) | $0 | $3 | $5 | $7 |
|---|---|---|---|---|
| 0.3 | 1.259 | 0.959 | 0.759 | 0.559 |
| 0.5 | 1.059 | 0.759 | 0.559 | 0.359 |
| 0.7 | 0.859 | 0.559 | 0.359 | 0.159 |
| 1.0 | 0.559 | 0.259 | 0.059 | -0.141 |
| 1.5 | 0.059 | -0.241 | -0.441 | -0.641 |

The traded version's gross mean (1.56 pips) is below the event-study mean (1.89 pips) because the 50-pip stop was hit in 22 of 519 trades and the traded exit is the 14:45 bar close rather than the 15:00 bar open. Reading: base-cost net is +$6.47 over 519 trades (about 1 US cent per trade; naive t ~0.5), i.e. economically nil and statistically indistinguishable from zero; with the stress costs it loses $41.14. At 0.01 lot the whole two-year profit at base cost is under 0.2% of the $5,000 balance. **No profitability claim is made.** Whether leg A is real depends on actual spread/commission at 09:00-15:00 broker time and on out-of-sample data I do not have.

## 8. Limitations and unsupported assumptions (consolidated)
- Broker clock = New York + 7h year-round and DST mismatch weeks uncorrected (S034).
- Paper samples (1997-2007 EBS; 1976-2012 futures/forwards) are decades older and structurally different from 2023-24 retail M15 bid data.
- No swap/carry in P&L; spreads constant; stops filled per v2 rules; 4 USD pairs only; 2 years.
- Menkhoff et al parsed partially; Moskowitz et al not retrieved; Verdelhan used the NBER 2013 draft rather than the JF print.
- Hypotheses and thresholds were fixed before the tests (register hash), but both years had been seen earlier.
