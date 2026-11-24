# Issue #24 — fix weekend-exposure admission, then get complete 2017–2020 USD-lead DEVELOPMENT results

## Exact owner-reported issue #23 evidence

Owner's local Windows Codex inspected a 12-member EV Trading Labs-attributed H1 AUDUSD/USDJPY/USDCHF bundle for 2017–2020: 24,918 common valid hours, each local file equal to its corresponding ZIP member. Original provider compressed-file hashes **not authenticated** by the ZIP-local match.

Original pre-registered two-leg same-direction USD repricing lead -> lagged AUDUSD: **560 signals**. 0/1/2pip adverse slippage PER SIDE, 0.01 lot, observed H1 Bid/Ask open, $0.14 roundtrip commission, 40pip adverse-side stop, one shared $5000 virtual account per scenario, 6 original/reverse runs. **All six stopped after 8 settled trades** on absence of an hourly bar at `2017-01-20 22:00` in numeric source clock, next quote bar 48h later. Original direction realized $+5.31/+3.71/+2.11 for 0/1/2-pip slippage, opposite $−8.97/−10.57/−12.17. **548 later signals were blocked** per scenario after permanent unresolved-exposure halt. Nothing is claimed as positive expectancy or verified source completeness.

**Current original version verdict: NO-GO** (not enough settled observations; unresolved exposure and 40-settled/year gate fail). **NOT evidence that underlying USD-lead mechanism is negative across four years.**

## New versioned policy — not a retroactive repair of the original ledger

For an independently named **V2 DEVELOPMENT HYPOTHESIS**, freeze this risk/admission rule NOW, before its results are inspected:

1. **Source-clock precondition:** require independent evidence that historical numeric H1 source timestamps represent UTC, including provider schema/calendar source and DST spot checks. Label `UNVERIFIED_CLOCK` and STOP if not authenticated. A 2017 calendar gap aligned with expected market closure is supporting evidence, not independent proof. Windows NTP status does NOT authenticate historical source timestamps.
2. On a new hypothetical entry, before looking ahead at future bars, call `research.fx_weekly_admission.entry_admission(entry_utc, planned_exit_utc, source_to_utc_verified=True)`. This is a conservative **Friday 16:00 New York through Sunday 17:00 New York no-exposure window**, accounting for DST via `zoneinfo`. This is ONE HOUR EARLIER than the typical Friday 17:00 NY market close to maintain a margin. Broker historical trading session permissions are not established.
3. If entry or planned exit occurs in a blackout, or exposure would cross the cutoff, record **`pre_entry_weekend_blackout`** and SKIP the entry **before a position is opened**; count it as rejected, never an executed losing/winning trade. Keep original directional signal and thresholds EXACTLY unchanged.
4. For admitted positions, the bar stream **must** contain actual contiguous H1 source bars during the holding period. Missing IN-SESSION bars/holidays/unexpected outages still lead to **unresolved exposure, permanent fail-closed halt and no fabricated settlement**. If a quote is absent at a scheduled exit, NEVER fill at a previous bar close or conveniently at the next observed price. Preserve all source records and all rejects.
5. At each adverse stop in an observed H1 bar, use the existing conservative adverse-side fill, charge actual spread and provisional fees, enforce $12.50/0.25% per-trade, $50/day internal pause, $4850 equity floor, $1000 gross notional cap, one position. All original input, account and strategy thresholds unchanged. No after-the-fact skipping based on whether an upcoming missing bar *would have happened*.
6. Run again on the SAME fully exposed EV 2017–2020 DEVELOPMENT bars (all 24,918 original common timestamps) for 0/1/2-pip costs, both original and opposite direction. Keep all 560 original signal IDs before eligibility checks. Record, per year and total: pre-entry weekend blackouts, signal collisions, valid settled trades, unresolved, missing hourly bars, P/L, profit factor, win rate, expectancy, realized **and floating/intrabar** drawdown, stop-hit counts, risk halts, USDJPY/USDCHF/AUDUSD source coverage, and net pips relative to $400 target.
7. **Decisive throughput**: 560 raw signals/4 years = 140/year BEFORE time and spread filters; even if every signal settled, $400 phase-one target requires $400/140 = **$2.857 per trade**, ≈ **28.6 net AUDUSD pips** at 0.01 lot. With fewer trades, target-per-trade increases. Compare observed *stressed* return capacity with requirement, not just positivity of an 8-trade sample.
8. Decision after ONE run: if V2 still leaves unexpected unresolved exposure or has fewer than 40 settled trades/year or net expectancy <=0 at 1pip adverse slip OR fails 2pip robustness, **REJECT V2 development promotion**. If all pass, call it `DEVELOPMENT_LEAD_ONLY`; never promote on the same 2017–20 data. Next step is newly registered future **unseen** daily samples. No parameter grid search on this historic development tape.

## Existing actual working asset

- New `research/fx_weekly_admission.py` is a pure, no-market-data, no-order pre-entry calendar filter. Its output does not depend on the future quote tape.
- `tests/test_fx_weekly_admission.py`: 15 passed GitHub Actions synthetic tests for late-Friday 2017 EST, summer EDT, Sunday reopen, invalid/unknown clock and strictly pre-entry decisions.
- Verification: [CI run](https://github.com/TimmyTrillz/trillzz-supermachine/actions/runs/45462627830).
- **Important limitation:** user's original EV USD-lead registration and executable replay script are stored in local Windows `outputs`; they are NOT available from this repo / current assistant. **No real EV V2 replay has been run here**. Integration must be carried out in the existing local Codex session against those *exact* frozen local files, as a new `v2` file/version; never edit the original.

## Copy-ready local action

On `LAPTOP-LRE6PSA8`, use same local Codex instance to:
1. Retrieve `research/issue24-weekend-admission-20261124`; inspect `docs/ISSUE24_WEEKEND_GAP_RERUN.md`, `research/fx_weekly_admission.py`, 15 tests.
2. Preserve `outputs/issue23-usd-lead-registration.md`, `outputs/issue23-ev-screen.py` and `outputs/issue23-ev-development.json` byte-for-byte, along with each of the 12 member hashes. Commit reviewable script/registration metadata to GitHub if permitted; keep licensed private raw data local.
3. First verify the historical source's UTC semantics. Without this, **do not import NY-time weekend assumptions** or run/relabel results.
4. Make `outputs/issue24-usd-lead-gap-safe-v2.py` as NEW file integrating the exact pre-entry blackout. Do not change existing returns model or strategy signal, and fail-closed for unexpected non-weekend missing quotes.
5. Execute 15 tests and real development 2017–2020 once, retaining the original baseline as independent comparison. Report full 6-scenario metrics and why no data got silently imputed.
6. Afterward prioritize truly new mechanisms on authorized existing EV development data, **without sampling or optimising sealed holdouts**. Keep prospective Issue21 triangulation pipeline independent and unchanged.

Status: V1 original NO-GO; V2 calendar pre-entry component TESTED; original EV local replay integration/real historical V2 P/L **NOT RUN**; profitable after-cost expectancy **NOT VALIDATED**; funded deployment **NO-GO**.
