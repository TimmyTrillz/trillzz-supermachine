# Independent alpha-evidence gate review (2026-11-20)

**Base:** `codex/alpha-evidence-gate` at `b64bde00d8dc5cd7568c0b9561df2fcb7e668c0a`; research-only audit branch. No changes to historical strategies or approved risk limits.

## Validated registry, but incomplete history

Read the 19 entries in `research/strategy_registry.json` (9 reproduced development/risk screens and 10 historical reports) and `research/alpha_evidence_gate.py`. Mechanism and data-overlap group labels are prudent. However this is **not** the exhaustive historical trial universe: project-reported R04, R05, D08, Phase 49 and S011 also need provenance review; add as historical-report-only when primary bytes/ledgers unavailable. Unknown historical attempts must remain unknown, not silently excluded from false-discovery accounting.

**Gate concern:** `alpha_evidence_gate.py` promotes a candidate to `ready_for_candidate_review` solely when a hand-edited `missing` array is empty. It does NOT independently authenticate the source, signed input hashes, available timestamps or broker terms. Treat it as a **descriptive intake report**, not a certified promotion gate.

Use **tiered gates**:
1. Mechanistic hypothesis with credible independent source; no claimed alpha.
2. **Clearly provisional development test** with source hashes, available-time semantics, Bid/Ask execution proxies, assumed broker costs/stop slippage/swap stress, $1000 gross/$12.50 per-trade/$50 daily/$4850 floor and an explicitly frozen rule. Source price clocks and past fees may still be provisional here.
3. Candidate promotion requires verified venue terms/clock/calendar/financing, contamination audit, prospective holdout authorization and independently checked risk-adjusted after-cost edge.
4. Live execution requires broker fills, restart/position reconciliation, forward demo and explicit owner permission.

Do NOT insist on authenticated historical funded-broker fees simply to run a development-only falsification; equally do NOT label a provisional backtest broker-certified.

## A verified external information source, but a weak weekly cash-capacity screen

Official CFTC financial futures (TFF Futures Only) historical annual compressed archives:
- 2017 https://www.cftc.gov/files/dea/history/fut_fin_txt_2017.zip
- 2018 https://www.cftc.gov/files/dea/history/fut_fin_txt_2018.zip
- 2019 https://www.cftc.gov/files/dea/history/fut_fin_txt_2019.zip
- 2020 https://www.cftc.gov/files/dea/history/fut_fin_txt_2020.zip

The official CFTC Historical Compressed page contains these direct annual URLs: https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalCompressed/index.htm . CFTC usually publishes **Tuesday-position** reports on **Friday 15:30 America/New_York**; holiday/delayed releases must use the REAL publicly available release timestamp. Never align an as-of Tuesday report as if it was known Tuesday. No CFTC ZIP could be downloaded by this audit environment, and **no COT signal was tested**.

Independent test with owner's original EV 2017–20 H1 archive (SHA `89b51e8aaaeefa4155a718834fc254fb1ff48db4518d6c2b8b278fd07e84820e`): quote-complete 96h Monday 12:00 UTC to Friday 12:00 UTC windows, one 1,000-base-unit position, correct-side Bid/Ask, hypothetical 1 pip slippage each way + $0.10 round-trip, 40pip stop with *hourly adverse extreme price* (20pip gap entry reserve), USD conversion, **impossible** ex-post best long/short of AUDUSD, USDJPY, USDCHF or flat. No actual COT, no financing/swap, no broker session, no risk-halt equity path.

| Year | Complete weeks | Impossible hindsight total ($) with stop | No-stop hindsight total ($) |
|---|---:|---:|---:|
| 2017 | 51 | 505.33 | 589.98 |
| 2018 | 50 | 497.02 | 526.49 |
| 2019 | 49 | **337.29** | **382.56** |
| 2020 | 49 | 497.19 | 616.26 |

At a one-trade-per-week, one-year horizon, the full $400 target would require capturing 79–81% of the impossible best-of-six in 2017/2018/2020, and is beyond this fixed-window oracle in 2019 even without stops. It is not credible to spend a long cycle engineering a COT-only weekly position strategy under this schedule. This is **not** a universal performance limit across different trading schedules, instruments, horizons, or more than one trade per week. The random equal-side mean per week was negative, as costs imply.

The Reserve Bank of New Zealand 2018 study found COT weekly positioning to have limited predictive usefulness: https://ideas.repec.org/p/nzb/nzbans/2018-03.html . This external input can be re-evaluated only when an economically credible *distinct* application emerges.

**Reproducible owner-side artifact:** `TRZ_ALPHA_GATE_CFTC_WEEKLY_SCREEN_20261120.zip` in the ChatGPT owner conversation (private price ZIP excluded). Script SHA `14ae6681195b41d225687c33ce417d0411bbe6e426a1dbe6496ae2ed0b36cfcd`. CFTC annual ZIPs were not parsed; they are acquisition candidates, not completed data.

## Next decision

**No candidate selected.** Before another price-only H1/H4 rule, require an actually obtainable *information source* with adequate independent trade frequency and conservatively estimated dollar capacity under $1000 gross / strict risk stops. Verify actual funded account currency (project provisional USD, historical screenshot reported GBP) and broker contract, commission, reset, financing details for any promotion claim. Preserve the 2014–16 R21 and 2021+ sealed periods. No live trades, merges, spending, re-tuning or invented returns.
