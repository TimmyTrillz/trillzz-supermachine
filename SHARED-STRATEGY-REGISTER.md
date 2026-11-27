# Shared Stellar Lite strategy register

For **Define EA challenge requirements** and **Define funded EA strategy requirements**. This is the index for both chats. The linked catalogs enumerate individual rules and variants. Replays of the same rule are listed together. Before starting a candidate, check its signal, traded instrument and timing against the register. Add any missing prior attempt with its artifact and decision.

### Internal risk limits (owner-set)

**Owner decision, 2026-11-27.** These values replace every earlier internal limit. Earlier results remain recorded under the limits used when they ran. Replays of N2, S2, CVM, or the Nasdaq router on previously seen data are exploratory only. A pass requires unseen data. Recalculate the $400-in-180-weekday hurdle under these limits before any new test. Only the owner may change these values in writing with a new date.

| Limit | Value | Type |
| --- | --- | --- |
| Internal equity floor | **$4,700** (max $300 drawdown from $5,000) | Equity floor, measured on floating equity |
| Internal daily loss | **$100**, including floating losses, reset at broker server midnight | Daily loss limit |
| Risk per trade | **$25** (0.5%), including stressed costs to the stop | Per-trade risk |
| Aggregate open risk | **$50**, summed across all open positions | Portfolio risk |
| Gross notional cap | **$10,000**, summed across all open positions | Notional cap |
| Margin cap | **$1,250** (unchanged) | Margin cap |
| Lot minimum/step | 0.01 / 0.01, **assumption** until verified on the actual account | Sizing assumption |

FundedNext limits apply on top: $4,600 floor, $200 daily loss, and 3% risk at any time when funded. Earlier results retain their original settings and do not pass retroactively.

### LEADS-AUDIT usage and reconciled closures

**Development periods used (LEADS-AUDIT usage):** 2023–2024; May 2025–January 2026; February–October 2026; and the archived 2022 diagnostic period where explicitly identified in saved Nasdaq/N2 studies. These periods are prior-seen data for any cited rules. **Sealed periods (LEADS-AUDIT usage):** the designated holdout and all untouched holdout intervals remain sealed; November 2026 onward is preserved as prospective/forward evidence where specified by each study. No holdout results are incorporated here.

| Mechanism | Saved evidence and disposition |
|---|---|
| Nasdaq USD/JPY signal (USTEC-YEN-V1) | Closed. Both frozen development blocks missed the midpoint Phase 1 hurdle. No retest; holdout unopened; live trading off. Results under pre-2026-11-27 limits. [Closure](artifacts/ustec-yen-v1-closure.json) |
| N2 and S2 cap attribution | User-provided attribution is 2/142 N2 fills and 4/111 S2 fills fitting the stated cap, contributing +$11.22 and +$21.17 stressed net. These quantities are not independently traceable in the located saved ledgers, so mark UNVERIFIED pending reconciliation. Results under pre-2026-11-27 limits. [N2 repeat audit](multiasset400/N2-REPEAT-AUDIT.json) · [multi-asset ledger](multiasset400/TRADE-LEDGER.jsonl.gz) |
| CVM | CVM source ledger and long-history report not found in the bot archive during the 2026-11-27 content audit. Any CVM performance claim remains UNVERIFIED and is not a lead until its source ledger is recovered. Results under pre-2026-11-27 limits, if any. |
| European relative strength, DE40 versus Euro STOXX (USTEC-EURO-RELATIVE-V1) | Run and closed. The saved result records two stressed nets of +$30.09 and +$32.94, both failed the five-largest-wins robustness gate, the second block lagged its benchmark, and aggregate-risk breaches occurred in both blocks. Results under pre-2026-11-27 limits. [Closure](artifacts/ustec-europe-relative-v1-closure.json) · [Results](artifacts/ustec-europe-relative-v1-result.json) |

**NDX100 commission:** $0 explicit commission was modeled in the original study and its fresh-data report. The saved report supplies no Stellar Lite source establishing zero commission for NDX100, so $0 is an assumption, not a verified account term. [Fresh N2 report](multiasset400/fresh/REPORT.md)

**Search paused pending cross-chat reconciliation.** Resume with one bounded preflight and a documented candidate after both chats have checked this register. Preserve the original Stellar Lite gates, holdout boundaries and live-system isolation. Historical experiments are diagnostics under their own settings.

### Frozen candidate: NDX-TREND-VOL-V1

**Freeze record:** supplied by Claude on 2026-11-27 before return data were viewed. Standalone long-only Nasdaq CFD candidate. It uses a separately recorded Dukascopy source and does not combine with the drive/fade rule. The original $20 risk and $4,900 floor below are preserved as freeze-history only; future sizing and preflight use the owner-set limits above.

- Build New York cash-session daily bid/ask bars closing at 16:00. Completed bars only.
- At the 16:00 signal close require both close above its 100-day simple average and 20-day realized volatility, defined as standard deviation of daily log returns, below the trailing 252-day median of that same 20-day measure.
- Enter at the first executable ask at or after 09:35 New York next session. One position at a time.
- Fixed stop at entry less 2.0 times Wilder ATR(20) measured on signal day. Check against bid. A gap through fills at the first available bid. Never widen.
- Exit at the stop, or when the filter is false at a 16:00 close using the next session's first bid at or after 09:35, or at the 09:35 bid 20 trading days after entry, whichever comes first. Re-entry may occur the following session only if the filter remains true.
- Original freeze risk: at most $20 including stressed costs to stop. For future preflight, use at most the owner-set $25 per trade including stressed costs to stop, subject to the $50 aggregate open risk, $10,000 gross notional, $1,250 margin, $100 daily loss and $4,700 floating-equity floor. Round volume down to the applicable lot step; the account-level 0.01/0.01 remains an assumption until verified. Skip and log any minimum lot that breaches a limit. The earlier 0.10/0.10 case remains a sensitivity only.
- Stress spread, slippage, both commission models (0.0018% per side and 0.0016% opening notional), long swap on every charge night, Friday triple swap for indices, and weekend gaps.
- Compare with matched-day always-long Nasdaq at the candidate lot size and full-block always-long Nasdaq.
- Original freeze floor: $4,900 with $100 drawdown allowance; this is superseded for new work by the owner-set $4,700 floating-equity floor, allowing $300 drawdown. It is not a notional cap. Future blocks must also track daily loss, aggregate open risk, gross notional and margin against the owner-set limits. Do not requalify historical results.
- Preflight only. No signed or directional candidate return scoring. Required report: minimum-lot $/point, stop distance, size-infeasible share, trade frequency projected from eligible fills, per-hold swap, the registered preflight-ceiling net per trade, buy-and-hold feasibility and whether $400 is reachable within the floor.
- Account lot minimum/step, current symbol-specific swap and the exact frozen preflight-ceiling computation must be sourced or marked assumptions. Do not infer target-server specifications from MetaQuotes-Demo.

The candidate is recorded with the user-supplied Claude freeze. Its preflight has not yet been run. Do not open directional results until all declared gates and the hold benchmark have been frozen and the user asks to move from preflight to scoring.

## EUR/USD and multi-pair FX

| Attempt or family | Evidence and disposition |
|---|---|
| v1 London opening-range breakout | Negative after costs, zero joint passes. [Results](RESULTS.md) |
| v2 trend pullback and failed-breakout reversal, v3 H1 trend with M15 pullback, v4 overlap compression/expansion | All failed economic gates. [v2](v2/RESULTS.md) · [v3](v3/RESULTS.md) · [v4](v4/RESULTS.md) |
| Breakout exhaustion, US payroll continuation, 09:30 cash-open continuation | Edge or sample failed. [Breakout](event-study/RESULTS.md) · [Payrolls](macro-study/RESULTS.md) · [Cash open](cash-open-study/RESULTS.md) |
| US equity-index cash-open move as EUR/USD predictor | Coverage/provenance gate stopped the versions tested. [Cross-market preflight](cross-market-study/RESULTS.md) · [S&P 500 source audit](sp500-source-study/RESULTS.md) · [Alternative sample](sp500-source-study/FREE-SOURCE-PREFLIGHT.md) |
| London fix event, London morning midpoint-update imbalance, pre-fix fixed short | Rejected at frozen gates. The separate execution audit measured unsigned movement and costs. [Fix](london-fix-study/RESULTS.md) · [Imbalance](midpoint-imbalance-study/RESULTS.md) · [Fixed short](pre-fix-drift-study/RESULTS.md) · [Execution feasibility](execution-feasibility-audit/RESULTS.md) |
| GBP/USD pre-fix lead and US/euro-area two-year rate differential | GBP lead lacked adequate matching. Rates lacked verified synchronized data. [GBP lead](gbp-lead-study/RESULTS.md) · [Rates](EURUSD-NEXT-CANDIDATE-PREFLIGHT.md) |
| 20 exploratory FX rules, 200 intraday configurations, 200 distinct rules across 760 rule/market combinations | None advanced. These are separate catalogs with some related mechanisms and reused dates. [20 rules](research20/PROTOCOL.md) · [20 results](research20/RESULTS.md) · [200 configurations](research200/PROTOCOL.md) · [Configuration results](research200/RESULTS.md) · [Distinct rules](distinct200/CATALOG.txt) · [Distinct results](distinct200/RESULTS.md) |
| Three-pair relative-move continuation, reversal and adaptive chooser | All failed the $400 screen. [Results and protocols](phase400/RESULTS.md) |
| M80 four-leg cross-market basket, direct AUD/JPY after the CFD close, direct AUD/JPY after the SPX cash close | M80 lost after costs. The two single-pair ideas stopped at distinct clock and coverage gates. [M80 evidence summary](FX-NEXT-PHASE.md) · [CFD preflight](fx-audjpy-preflight/RESULTS.md) · [Cash preflight](fx-audjpy-preflight/FEED-ACCESS-RESULTS.md) |

Additional archived input and payoff work includes [AUD/USD quote breadth](artifacts/audusd-quote-breadth-v1-coverage.json), [AUD/USD silver vs gold](artifacts/audusd-silver-gold-v1-closure.json), [GBP/USD dollar confirmation](artifacts/gbpusd-dollar-confirmation-v1-preflight.json), [GBP/USD SOFR dispersion](artifacts/gbpusd-sofr-dispersion-v1-results.json), [GBP/USD SOFR turnover](artifacts/gbpusd-sofr-turnover-v1-preflight.json), [GBP/USD triangle dislocation](artifacts/gbpusd-triangle-dislocation-v1-result.json), and [EUR/USD overlap payoff](artifacts/eurusd-1500-1630-payoff-audit.json). Check these artifacts before proposing related inputs.

## Index, gold and oil

| Attempt or family | Evidence and disposition |
|---|---|
| Initial 18 Gold, Nasdaq and S&P intraday setups and risk/horizon sensitivities | The protocol lists all setups. S&P S2 positive in development and below target pace. N2 opening drive had retrospective hits at $50, with no repeat under the stricter inactivity check. [Catalog](multiasset400/PROTOCOL.md) · [Results](multiasset400/RESULTS.md) · [Sensitivity](multiasset400/SENSITIVITY.md) · [N2 stricter replay](multiasset400/fresh/REPORT.md) |
| Nasdaq one-entry opening drive, confirmed drive, failed-breakout fade and added five-minute reversal | Drive variant passed one of two independent trials. Confirmed drive went zero for two. Fade posted two separate $400 hits in earlier historical windows, with later failures in both recent trials. [Drive](multiasset400/opening-range/REPORT.md) · [Confirmed](multiasset400/opening-range/CONFIRMED-REPORT.md) · [Fade](multiasset400/opening-range/FADE-REPORT.md) · [Reversal rules](multiasset400/opening-range/FADE-EXTENSION.md) · [Recent retest](multiasset400/opening-range/RECENT-FADE-REPORT.md) · [Exit-path repair](multiasset400/exit-path-audit/REPORT.md) |
| Nasdaq volatility-regime drive/fade router and turn-of-month gap filler | Router remains frozen. Six-quarter audit goes from +$253.87 to −$213.36 after pooled top five, with gaps over 30 days. Turn-of-month filler lost under stress. [Router record](multiasset400/nasdaq-regime/FROZEN-RECORD.md) · [Gap filler](multiasset400/quiet-gap/REPORT.md) |
| Nasdaq router full quarter detail | Four quarters were fresh to the frozen router (2015–2018), then 2019–2020 were diagnostics. Fresh total +$101.37 on 37 fills, but −$364.28 removing the fresh pooled top five. Only 2018 was both positive and below 30 days. No matched hold comparison or valid two-block minimum $/trade hurdle exists for this sequence of quarter diagnostics. The separate $400 per projected-fill rule below must be applied to a future frozen two-block candidate. [Quarter-by-quarter audit and frequency](multiasset400/nasdaq-regime/FROZEN-RECORD.md) · [Exact pooled and per-quarter ledger](multiasset400/nasdaq-regime/FROZEN-QUARTERS.json) |
| S&P afternoon continuation and two follow-up rules, S&P lunch-range rejection | Fixed-start continuation expired twice. Follow-ups and lunch variant did not advance. [Continuation and follow-up rules](multiasset400/SP500-RETEST-REPORT.md) · [Lunch-range](multiasset400/spx-midday-rejection/REPORT.md) |
| Gold London pullback, S&P continuation and Nasdaq fade attempted account combination | Separate screening selected only Nasdaq fade. No account passed either untouched trial. [Portfolio report](multiasset400/PORTFOLIO-REPORT.md) |
| Gold prior-day rejection, New York afternoon pullback, London breakout and London overnight-range breakout | Each failed the economic or gap screen. The London breakout filled the 2016 quiet gap once for −$38.99, and the 2020 partial route gap once for +$80.55. Neither fresh gold screen was positive and covered: 2019 lost about $299 combined, while the 2020 quote-route diagnostic ended at +$376 with 21 unscorable Nasdaq route days. Fees were tested at both 0.0018% per side and 0.0016% opening formula. No holding benchmark was recorded for these intraday legs. [Prior-day rejection](multiasset400/gold-ny-rejection/REPORT.md) · [Afternoon pullback](multiasset400/gold-afternoon-pullback/REPORT.md) · [London breakout](multiasset400/gold-london-breakout/REPORT.md) · [London range breakout](multiasset400/gold-london-breakout/REPORT.md) |
| XAU-DONCHIAN-V1, frozen and **closed 2026-11-27** | **Structurally infeasible at 0.01 lot on a $5k account.** At the owner-set $25 cap, 2015–2017 sized 8 trades (1.84/180 weekdays; 95.56% of 180 entry-qualified signals size-infeasible); 2018–2020 sized 52 (11.94/180; 71.11% of 180 entry-qualified signals size-infeasible, plus one missing entry quote). The slower-block $400 hurdle is $217.22 per projected fill. Closure condition is met because block A is below 10 sized trades per 180 weekdays. No stop change, variant, return scoring or benchmark. [Sizing-only rerun](multiasset400/xau-donchian-v1/SIZING-25.json) · [Full preflight record](multiasset400/xau-donchian-v1/RESULTS.md) · [Frozen rules](multiasset400/xau-donchian-v1/PROTOCOL.md) |
| EIA WTI inventory release | Matched edge, costs and signal frequency failed. [WTI report](wti-eia-study/REPORT.md) · [Data fallback](wti-eia-study/DATA-FALLBACK.md) |

Additional archived input and payoff work includes [Nasdaq versus European equity relative move](artifacts/ustec-europe-relative-v1-closure.json), [Nasdaq yen input](artifacts/ustec-yen-v1-closure.json), [Nasdaq stop payoff](artifacts/ustec-1030-1430-stop-payoff-audit.json), [gold equity-open input](artifacts/xauusd-us500-open-input-preflight.json), [gold dollar repricing](artifacts/xauusd-dollar-repricing-v1-preflight.json), [gold dollar repricing stop payoff](artifacts/xauusd-dollar-repricing-v1-stop-payoff-audit.json), and [gold session payoff](artifacts/xauusd-1000-1400-payoff-audit.json).

Engineering track: [native execution audit](execution-tester-audit/RESULTS.md) and [recovery tests](execution-recovery-test/RESULTS.md) verified specific order and sizing behavior. [Project audit](STELLAR-LITE-PROJECT-STATUS-AUDIT.md) covers the remaining validation and deployment gates.

## Keep the preflight

1. Verify causal data, synchronized quote coverage, stop sizing and minimum lot using development data before looking at outcomes. Apply all current owner-set limits, including floating equity, daily loss, per-trade risk, aggregate open risk, gross notional, margin and lot-size assumptions/verification. Freeze one rule, two chronological blocks and a benchmark. Record eligible dates, executable booked fills per block and projected fills over 180 weekdays using the slower block. Recalculate the minimum net dollars per trade as $400 divided by that projected fill count before every new test. Use actual fills for payout pace and state whether frequency meets the separate inactivity requirement.
2. Compute the minimum net dollars per filled trade as $400 divided by the projected booked fills. Use the [existing midpoint gate and stressed pace helper](artifacts/phase1_target_gate.py). Zero projected fills stop the screen. The initial midpoint stage tests whether payoff is large enough even before costs.
3. If the midpoint gate passes, report net expectancy and projected dollars per block under stressed execution with all trades, and with the five largest positive trades set to zero per block. Preserve the original fill denominator and frozen sizes. The helper supports `largest_wins=5`. Retain any original top-three gate required for comparability and show top five alongside it. For pooled concentration, separately show the pooled top-five result where relevant.
4. Compare against just holding. Freeze the instrument, direction, common evaluation dates, size or exposure basis, entry and exit, and applicable spread, commissions and financing before outcome access. Report the return and drawdown of the hold and the candidate on that basis, plus the increment. If the hold has different exposure or missing financing, show the difference and treat the comparison as incomplete until reconciled. Keep any already-frozen randomized or matched control too.
5. The archive check found no matched buy-and-hold comparison for the Nasdaq regime router or the new gold gap-fill legs. Their saved quarterly fill counts are diagnostics and do not establish a project-wide $/trade hurdle. Keep the holding result and hurdle explicitly marked unavailable until comparable, fixed exposure and valid two-block booked frequency are available. The London breakout register row above links its report and both commission arms.
6. Record the verdict and one concrete reopening condition. Historical edge and the full sequential and forward-demo gates still determine promotion. Run no more release, flow or positioning searches while this register is being reconciled.
