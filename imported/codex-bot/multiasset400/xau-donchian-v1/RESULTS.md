# XAU-DONCHIAN-V1 — preflight result

**Decision: fails the $20 risk gate before any directional return scoring.** Across both three-year blocks, every signal with an entry candle would require more than $20 risk at the assumed 0.01-lot minimum, even after the spread screen and both fee models. There were zero sized positions. The preflight ceiling is therefore $0 per executable trade; this cannot reach $8.89 per trade or $400 within the $100 drawdown allowance. No challenge replay or directional-return analysis was run.

## Owner-limit sizing-only rerun — 2026-11-27

The register's later owner decision supersedes the original $20 sizing cap for new work. I reran only minimum-lot sizing on the same frozen signals at $25, with the assumed 0.01 lot minimum/step. No returns, benchmarks, stops, signals or variants were changed or scored.

| Block | Raw signals | `size_infeasible` | Share of signals with an entry quote and spread pass | Sized fills / 180 weekdays | $400 ÷ projected sized fills |
|---|---:|---:|---:|---:|---:|
| 2015–2017 | 180 | 172 | 95.56% | 1.84 | $217.22 |
| 2018–2020 | 181 | 128 (plus one missing entry quote) | 71.11% of 180 quote-qualified signals | 11.94 | $33.50 |

At the assumed 1:25 leverage, the largest 0.01-lot gross notional among sized signals was $1,303.43 in the first block and $1,342.03 in the second; corresponding modeled margin was $52.14 and $53.68. These are below the $10,000 notional and $1,250 margin caps. With one position at a time, the $25 per-trade risk is also below the $50 aggregate open-risk cap. This is sizing-only; equity-floor and daily-loss outcomes were not recomputed because they require returns.

The slower block projects 1.84 sized fills per 180 weekdays, so the shared hurdle is **$217.22 per projected fill**. Since one block is below 10 sized fills per 180 weekdays, the user-specified closure condition is met. The register now closes XAU-DONCHIAN-V1 as **“structurally infeasible at 0.01 lot on a $5k account.”** The stop and candidate were not altered.

Exact sizing counts and the constraint assumptions are in [SIZING-25.json](SIZING-25.json). The original $20 preflight below remains as historical record.

## Frozen rule and data

The strategy remains symmetric long/short with completed 16:00 New York midpoint daily bars, prior 20-day close breakout, fixed 2 × Wilder ATR(20) stop, 10-day opposite close breakout exit, one position at a time, and a $20 risk cap including costs. Nothing was tuned after seeing the signal count or sizing result. Sizing assumes 0.01 minimum and 0.01 lot step from the prior research profile; this is not verified for the user's FundedNext account.

I downloaded 144 fresh monthly Dukascopy XAUUSD hourly BID/ASK candle files for 2015-01-01 through 2020-12-31. All 52,608 hourly timestamps on each side paired, with no absent timestamps, no missing bid or ask records, and no missing hour on the expected hourly lattice. There were 17,037 paired records with zero volume on at least one side; these are retained in the coverage ledger as nontrading hours and excluded from bar construction. I did not forward-fill them. Of 1,566 calendar weekdays, 1,503 had a valid New York 16:00 close; the 63 without one are listed by date in `signal-preflight.json` and were omitted without interpolation. They are exchange/market closures or shortened sessions in this source, not silently fabricated bars.

The downloader received three HTTP 503 responses for September 2017 BID and retried after 3, 6, and 12 seconds. The request then succeeded. No 429 occurred; all 144 files decoded and the downloader recorded no terminal errors. SHA256 for every raw file is in `coverage-and-hashes.json`, along with URL, size and bar count. The per-hour zero-volume/missing ledger is `hourly-nontrading-or-missing.csv`; constructed bars are `daily-16ny.csv`. The 63 missing weekday close dates align with holiday or early-close dates in this sample; they were treated as missing daily bars rather than filled.

## Preflight metrics

| Fixed block | Weekdays | 16:00 bars | Signals | Raw signals / 180 weekdays | `spread_skip` | `size_infeasible` | Minimum-lot stop distance avg. | Minimum-lot total risk avg. (published / alternate fee) | Risk cap for 90% of signals to size (published / alternate) | Sized trades / 180 weekdays |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2015-01-01–2017-12-31 | 782 | 751 | 180 | 41.43 | 0 | 180 (100%) | $31.69 | $33.20 / $33.17 | $42.49 / $42.46 | 0 |
| 2018-01-01–2020-12-31 | 784 | 752 | 181 | 41.56 | 0 | 180 (99.45%); 1 signal had no executable H1 candle inside the downloaded period | $37.90 | $39.42 / $39.39 | $63.62 / $63.58 | 0 |

At 0.01 lot, 100 oz/lot means one ounce per position. Thus average stop-only risk is already $31.69 in block A and $37.90 in block B, before stressed execution costs. Including the actual entry spread, adverse residual slippage of `max($0.05/oz, 0.70 × spread)` on each side, and the commission gives the minimum-lot risks in the table. The published commission is 0.0018% per side; the sensitivity is 0.0016% of opening notional once. The fee choice does not change the sizing decision.

The assumed existing gold spread gate (`spread <= 25% of the 2 × ATR stop`) rejected no observed entry candle. That does not solve the minimum-lot problem: both blocks have 0% actual sized trade frequency, despite about 41 raw signals per 180 weekdays. At the frozen $20 cap, the `size_infeasible` share is effectively 100% and no valid setup can reset the account inactivity clock. With no filled trade, the 30-day rule cannot be satisfied without forcing a trade.

## Approved carry fallback and requested outputs

No local XAUUSD swap specification was available. As authorized, the model uses **6% annualized of notional for both long and short, with triple charge Wednesday**, and runs 1× and 2×. This is an assumption, not a FundedNext or demo-broker specification. It equals $0.1644 per $1,000 notional for an ordinary calendar-day charge and $0.4932 per $1,000 on the triple-charge day at 1×; double those amounts at 2×. There are no sized positions, so average holding duration and swap cost per average hold are **not measurable**. The 1× and 2× carry cases cannot change the pre-entry size failure.

| Requested check | Result |
|---|---|
| Best-case preflight ceiling after stressed costs | $0 per executable trade; zero trades meet frozen sizing eligibility |
| $8.89 net/trade hurdle | Fails; no sized trade and ceiling is $0 |
| $400 within $100 drawdown limit | Not reachable under the ceiling; zero modeled entries |
| Same-days-in-market always-long benchmark | No matched candidate exposure exists because the strategy sizes zero positions |
| Full-block always-long benchmark | Not scored; it would expose directional return information, excluded by the preflight-only instruction |
| Mean holding period / swap per mean hold | Not measurable with zero sized positions |
| 30-day inactivity | Fails operationally if started: no valid sized entry occurs; no trade will be forced |

The entry resolution is hourly: the first hourly candle open timestamp at or after 16:05 New York, normally 17:00 New York. Exact 16:05 quotes, minute-level stops and executable exit timestamps are unavailable from the permitted H1 source. This is explicitly a preflight proxy. The sizing blocker is large enough that finer entry resolution would need to change the risk/margin specification to matter; it is not evidence that the frozen strategy earns or loses money.

## Artifacts

- [Frozen protocol](PROTOCOL.md)
- [Download log and per-file SHA256 manifest](download-manifest.json)
- [Coverage, missing-hour counts, assumptions and SHA256 list](coverage-and-hashes.json)
- [Signal and sizing ledger, including dates without daily bars](signal-preflight.json)
- [16:00 New York daily bars](daily-16ny.csv)
- [Zero-volume/missing hourly records](hourly-nontrading-or-missing.csv)
- [Downloader](download_h1.py) and [preflight calculation](preflight.py)
