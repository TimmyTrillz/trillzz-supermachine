# NDX-TREND-VOL-V1 — daily-bar research approximation and preflight

**Verdict: KILLED at the $400 pace / feasibility preflight.** No directional strategy returns were scored, no 2021+ market prices were loaded, and no EA deployment claim is made. The development-only price ceiling described below uses favorable excursion solely as the already-frozen impossibility screen; it is not realized strategy P&L or evidence of an edge.

## What data was used

Selected route: Dukascopy daily BID/ASK candles for `USATECHIDXUSD`, 2014 warmup and 2015–2020 development. Label: **daily-bar research approximation: daily candles, not 16:00 New York bars**. Daily candle timing cannot reproduce the frozen 16:00 New York signal close or 09:35 entry, so these numbers are diagnostic only. The correct scored test still needs hourly or finer BID/ASK data aggregated in New York time.

Both sides were obtained for every calendar date in 2014–2020 (365/366 records/year, zero missing calendar dates). Calendar dates with zero-volume/flat bars and weekends were excluded from active sessions. The year/month counts and the incomplete hourly archive are in [`DATA-COVERAGE.csv`](DATA-COVERAGE.csv); source hashes, URLs, retry counts and byte counts are in `data/daily_approximation/coverage.jsonl`. Year-level SHA256 hashes are also in [`PREFLIGHT-DAILY.json`](PREFLIGHT-DAILY.json).

The hourly path is incomplete: Jan–Jun 2015 have full expected counts on both sides (744, 672, 744, 720, 744, 720); July has 744 BID and 0 ASK; Aug 2015–Dec 2020 were not attempted. The daily path recovered both sides for all 72 months, with expected 28–31 calendar records per month; see CSV for each month. No missing calendar dates were found in the daily files.

No MT5 index specification export was available in the supplied history folder. A read-only local-history inventory found no NAS100/US100/Nasdaq bars; it had only DE40, US30 and US500 files. The requested demo-spread field is therefore unavailable and the fallback assumption was used.

## Frozen rules and assumptions applied

The candidate remains the exact long-only rule frozen in the shared register: completed daily close above SMA(100), 20-day standard deviation of log returns below its trailing 252-observation median; next session ask entry; fixed stop 2× Wilder ATR(20); exit at stop, next open after filter failure, or after 20 trading days. Daily OHLC is a proxy for the required New York bars.

Owner limits used: $4,700 equity floor, $100 daily loss, $25 per-trade stressed stop risk, $50 aggregate risk, $10,000 gross notional, $1,250 margin; 0.01 minimum/step; contract multiplier 10 (owner-provided verified input). A 1:25 challenge leverage was used for the margin check. Costs are assumptions as instructed: 2 index points spread per side, 1 point slippage per side, 0.004% notional commission per side, 8% annual financing / 16% stress with triple charge Friday. The 20-session financing sizing stress uses 28 charge-days. Spread, lot step, leverage and financing were not verified on a FundedNext account.

## Preflight results

| Block | Signal days | Size-infeasible | Infeasible share | Scheduled fills (upper bound) | Fills / 180 weekdays | $400 hurdle per projected fill | $16.50/month strategy hurdle per fill | Median stop points / $ at 0.01 | Median scheduled hold | Swap / max 20-day hold at 0.01 (8% / 16%) | Mean optimistic net ceiling / trade | Ceiling clears both bars? |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| A: 2015–2017 | 341 | 0 | 0.0% | 37 | 8.52 | $50 (floor of 8.52 projected fills) | $16.50 ÷ 1.03 = **$16.05** | 110.91 / $11.09 | 5 days | $2.85 / $5.69 | $6.90 | No |
| B: 2018–2020 | 281 | 275 | 97.9% | 5 | 1.15 | $400 (floor of 1.15 projected fills) | $16.50 ÷ 0.139 = **$118.80** | 117.10 / $11.71 | 1 day | $4.15 / $8.29 | $16.56 | No |

The ceiling selects the best favorable high within the 20-session window, assumes it was captured, ignores adverse path and stop ordering, then subtracts stressed spread/slippage, commission and maximum-hold financing. It is intentionally generous and is not a strategy return. Even under that ceiling, the mean is far below the block-specific required dollars. At 0.10 minimum/step, the $25 risk cap makes all signals size-infeasible. A 0.01 lot represents $0.10 per index point under the 10-unit contract assumption.

The slower block implies only about **1 booked fill per 180 weekdays**, so the common $400 hurdle is $400 per fill. Under the reviewer’s per-strategy hurdle of $16.50/month, the slower block needs $118.80 net per fill. For context, the full account's 1%/2% targets ($50/$100 per month) would need about $360/$720 per fill at block B's 0.139 fills/month. The size-infeasible rate also rises to 97.9% in block B because higher Nasdaq notional incurs materially larger stressed financing and commission costs when sizing the max 20-day exposure.

The $300 equity drawdown allowance equals twelve $25 initial-risk units in arithmetic, but actual path drawdown and daily loss were not simulated because this was a no-outcome preflight. The optimistic ceiling and fill rate already fail the $400 hurdle, so no sequential challenge simulation, hold benchmark, account combination or return test was run.

Detailed machine-readable outputs: [`PREFLIGHT-DAILY.json`](PREFLIGHT-DAILY.json), [`PREFLIGHT-TRADES-CEILING.csv`](PREFLIGHT-TRADES-CEILING.csv). Reproduce with:

```powershell
python multiasset400/ndx-trend-vol-v1/ndx_daily_preflight.py
python multiasset400/ndx-trend-vol-v1/summarize_coverage.py
```

## Prior exposure, differentiation and confirmation proposal

True Opus S-MT1/S-MT2 used weekly multi-market trend on US500, US30 and DE40 during 2011–2024 and failed. Those markets and years are already seen for trend concepts. NDX-TREND-VOL-V1 changes instrument to Nasdaq and adds a low-volatility regime filter before taking long exposure. It is structurally distinct, but the shared register also records Nasdaq router/drive/fade history in 2015–2020 and Nasdaq N2/opening-drive research in 2023–2024. A project-wide M01 multi-week momentum family has three attempts, but the combined register does not identify its exact dates/symbols; that must be reconciled before claiming a period fully unseen.

If this candidate had cleared preflight, a possible confirmation block would be **2021–2022 Nasdaq only**, subject to the reviewer confirming M01 did not use it. It is not opened here. Other earlier use of those dates in the available register: S-MT1/S-MT2 used US500/US30/DE40 (2011–2024), not Nasdaq; identified Nasdaq router (2015–2020) and N2 (2023–2024) do not overlap. Because M01 dates are unspecified, 2021–2022 is proposed, not certified, as unseen.

## Decision and reopening condition

**KILLED:** the optimistic preflight ceiling cannot reach $400 at the projected fill rate in either block, and block B sizes only 5 of 281 entry-qualified signal dates under the $25 cap. Do not seal a preregistration for this exact candidate. Reopen only with a materially different, predeclared index hypothesis that passes the same cost and frequency screen, or with verifiable account contract/cost terms that change the sizing feasibility; do not loosen owner limits. Preserve this candidate as closed and all earlier work unchanged.
