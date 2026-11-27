# Independent audit of imported TRILLZZ research — 2026-11-27

**Reviewer:** Claude Code cloud session "Bot direction and progress review" (independent of every workstream audited).
**Status:** RESEARCH ONLY. No strategy is promoted. No trading, broker access or account change was made or recommended.

## Scope and inputs

| Branch | Commit audited | Contents |
|---|---|---|
| `import/true-opus-100` | b8c4ce6 (cleanup since: 4d12673) | True Opus workspace, Claude shared registry (Sonnet / True Opus / Arena), 9 `trillzz-*` skills incl. `LANES.md` |
| `import/codex-bot` | 286aec2 (cleanup since: 64f8280) | Codex `bot` workspace (Codex Chats 1–4), `SHARED-STRATEGY-REGISTER.md` |
| GitHub research branches | up to `research/issue29-oil-cad-lagged-macro-20261125` | Codex Nov 19–25 work, `research/strategy_registry.json` |

| `import/opus-100` | b2a4e0d | OPUS 1 workspace `OPUS_100` (duel starter): CVM, forward-test EA sources and logs, GOLDTREND, portfolio backtest, its own `TRIAL_LEDGER.csv` |

**Not yet audited:** Codex Chat 4's STRUCT-FX list has not been supplied.

Raw market data and broker account files are excluded from every branch, so **no backtest was re-run from prices**. Everything below is verified from saved ledgers, code and hashes.

## 1. Integrity — PASS

- Every included file matches its branch `imported/MANIFEST.md` SHA-256: true-opus-100 956/956, codex-bot 612/612, opus-100 1,105/1,105, 0 mismatches, 0 unlisted files.
- CVM seals: long-history prereg `99d60a5a` and forward-test prereg `31f796ed` both match.
- 25 preregistration seals checked (`*_SEAL_SHA256.txt` vs the sealed document): all match, including the M63 and M30-LONG RA1 amendments. The v10 carry multi-file seal matches on every non-data file; its four `DATA/*_M15_BID_DEV_ONLY.csv` entries could not be checked because raw data is excluded.
- **Limitation:** a seal file sitting beside its document proves the document is unchanged since the hash was written, **not when** it was written. The exports carry no git history from before 2026-11-27, so seal timing rests on the sessions' own logs.

## 2. Costs — the cost model is right; costs did not wrongly kill the strategies

| Asset | Commission (Stellar Lite) | Spread / slippage used | Status |
|---|---|---|---|
| FX | **$7 per 1.00 lot per side** = $0.14 per 0.01-lot round trip (1.4 pips on USD-quote pairs) | "Decide" view: 0.35 raw + 0.40 slippage ≈ **2.15 pips RT all-in**. Conservative C14 view ≈ 3.1 pips base / 4.8 stress | Commission: official FundedNext rate table (help article 10701368) + "per side" Symbols & Conditions page. Lot basis = strong inference. Raw 0.35-pip spread **unverified** |
| Gold | 0.0016% of notional per side (rate table) **or** 0.0018% (Symbols & Conditions / pasted summary) | Sealed view ≈ $4.52/oz RT (pessimistic); FundedNext view ≈ $0.20–0.35/oz | The two official pages disagree; difference < $1 per test window (Codex Chat 2) |
| Indices (NDX100, SPX500) | **Not listed** in the rate table (columns: FX & oil, metals, crypto, stock) → Codex's $0 is plausible | Bid/ask from Dukascopy, stressed | Unverified; confirm on the account's MT5 symbol spec |
| Swaps | Triple on Wednesday (FX, metals), Friday (indices) | Demo-broker swaps or stressed % assumptions | FundedNext publishes no swap history; all multi-day results use assumptions |

**Key finding for the owner's cost concern:** M80 (`src/hunt_h1.py` line 81–82, view `decide`) was already scored at the **cheapest** plausible FundedNext FX cost (0.35 + 0.40 pips + $0.14), and still lost (gross +$822, net −$702 on 1,788 four-leg trades). True Opus's `outputs/shortlist/KILLED_BY_COST_AUDIT_20261127.md` re-checked 68 executed tests: FundedNext FX is only ≈0.35 pip cheaper than the old C07 model because the fixed commission is two-thirds of the cost. **In FX, nothing killed by cost comes back.** Metals got large relief, and both gold re-tests (M63-RA1, M66) still failed.

## 3. Strategy verdicts

| Strategy | Claim | Verified? | Verdict |
|---|---|---|---|
| **Nasdaq drive/fade router** (Codex Chat 1) | 57 fills, +$253.87; fresh quarters +$101.37 | **Reproduced exactly** from `Q4-2015…2020.json` ledgers (source hashes match) | **NO-GO.** t-stat 0.57 (all six quarters), **0.28** (4 fresh). −$213 without the top five fills, −$364 for the fresh set. It failed its own preregistered gate (2016 Q4 gap 31 days). It was run at **$50 risk per trade, double the owner's new $25 limit**, and worst marked drawdowns reached $252 against the $300 floor at that size |
| **M80** risk-FX reversal (True Opus) | Real gross edge, net −$702 | Seal matches; cost code reviewed | **CLOSED correctly.** Real before costs (twin z 2.31, p 0.01) but $0.46 gross per four-leg trade vs ≈$0.85 cost. The idea was a disclosed mirror of a failed 2012–17 result. 2018–24 for those four pairs is now used |
| **N2** Nasdaq opening drive (Codex) | +$702.32 stressed | Ledger **exists** (142 base + 142 stress rows, 2023-01 → 2026-10, `TRADE-LEDGER.jsonl.gz`); `N2-REPEAT-AUDIT.json` marks it `retrospectively_selected: true` | **Not a lead.** A fixed-$50-risk approximation from the ledger gives ≈ +$214 stressed over ~3.8 years, not $702. The $702 depended on sizes above the cap (LEADS-AUDIT: 98.4%). Codex's "UNVERIFIED" label should change to "ledger found; headline not reproducible at capped size" |
| **S2** S&P setup (Codex) | +$280.62 | Ledger exists (180 + 180 rows, 2023-01 → 2026-10) | **Not a lead.** ≈ +$778 at fixed $50 risk, ≈ +$389 at $25: about **0.17%/month**. Uses 2025–26 data, so no clean exam data is left for it |
| **CVM** (OPUS 1) | Only sealed PASS, ≈1–2%/year | **Yes.** Seal `99d60a5a` matches; result file `cvm_long/CVM_LONG_RESULT.md` reviewed; disclosed bug fix RA1 (missing rates treated as 0%) moved the result −$94, verdict unchanged | **Genuine but slow.** 1976–2009 +$3,483 (CI +$1,740 to +$5,577); **2010–2024 +$917 = $61/yr on $5k, CI −$150 to +$1,787 (includes zero)**; random-twin p_RC 0.0051 after 102 configs; positive under stress (+$606 post-2010). Since 2010 only the value leg worked (carry −$50, momentum −$724). Big 1980s GBP concentration. FundedNext challenge pass 2010–2024: **0%**. Historical swaps unknown. **Demo forward test started 2026-11-27** (3 positions, 0 replay mismatches, deviation D1 disclosed): no completed month yet, so no forward evidence. **Conflict:** its ~430–520-pip stops risk ≈ $40–50 per 0.01-lot position, three at once, so it **does not fit the owner's 2026-11-27 limits** ($25 per trade, $50 aggregate). It runs under OPUS 1's own ACCOUNT_C v5 ($40/trade, $120 danger total) |
| **GOLDTREND / portfolio** (OPUS 1) | CVM + gold 2.17%/yr (1976–2024) | Backtest docs reviewed (`PORTFOLIO_CVM_GOLD_V6.md`, `forward/GOLDTREND/BOT2_BACKTEST_RESULT.md`) | **Not validated.** Descriptive backtest, not a sealed test. Gold leg: $340/yr on $100k 2005–24, $113/yr 2010–24, **loses under stress**. Needs ≈$50k+ per 1 oz at 0.8% risk, so it can't run on $5–25k. EA built, not attached |
| XAU-DONCHIAN-V1, NDX-TREND-VOL-V1 (Codex) | Preflight | XAU closed by Codex as structurally infeasible at 0.01 lot (95.6% / 71.1% of signals un-sizable at $25) | XAU **closed correctly**. NDX still blocked on data |

All N2/S2 figures marked ≈ are this reviewer's approximation (continuous lots, no lot rounding or caps); a chronological replay is needed for exact capped P&L.

## 4. How much has been tried (multiple-testing count)

`research/combined_attempt_register.csv` (115 rows) merges:
- Claude shared registry: **59 mechanisms** (Sonnet, True Opus, Arena), 68 executed tests, 40 on `DO_NOT_RETEST.csv`; True Opus `TRIAL_LEDGER.csv` alone has **714 rows / 249 trial IDs**.
- Codex: 32 registry entries (Nov 19–25) + 22 register families (Nov 27), which themselves include catalogs of **20, 200 and 200 rules** (760 rule/market combinations).
- OPUS 1: `TRIAL_LEDGER.csv` **276 trials / 50 strategy IDs** (Duel S-series plus CVM), plus gates M64, M65, M67, M81 and GOLDTREND.
- Pending: Codex Chat 4 STRUCT-FX (80+).

**Well over 1,000 rule configurations across roughly 70–80 distinct mechanisms.** Exactly one (CVM) passed a sealed test, and it is slow. At this scale, an isolated "positive" result is expected by chance, so any future candidate needs either a large unseen sample or a demo forward test before it counts.

## 5. Gap to the owner's target

Target: **1–2% a month** ($50–100/month on $5k; $400 phase 1 in ~4–8 months), later 2–3%. At the owner's $25 risk per trade, 1%/month needs ≈ **$2.50 net per trade at 20 trades/month** (or $5 at 10/month).

| Best evidence | Monthly return at owner limits |
|---|---|
| Nasdaq router (fresh) | ≈ 0.1%/month, not significant |
| S2 | ≈ 0.17%/month, data exhausted |
| CVM (verified backtest, 2010–24) | ≈ 0.1%/month ($61/yr on $5k), CI includes zero |
| M80 | negative after costs |

**No strategy in any workstream is within reach of 1%/month.** The binding constraints, in order:
1. **Edge per trade.** Every intraday FX/index/gold edge found is smaller than FundedNext's cost, and that cost is now verified as roughly right.
2. **Frequency.** The few positive ideas trade a handful of times a month.
3. **Data.** Most untouched history is used up; 2025+ is partly used (Codex Chat 3 used 2025–26).

## 6. Recommendations (ranked)

1. **Stop generating new intraday FX ideas** in all six workstreams. The registry shows this family is exhausted at FundedNext cost. Pause Codex Chat 4's autonomous generator.
2. **Keep CVM's demo forward test running untouched** (first real check: the 1 Dec 2026 rebalance). It is the only sealed pass and defines the realistic base rate, about 1%/year. **Decide which limits apply to it:** it cannot run under the $25/trade owner table. Also correct OPUS 1's `CURRENT_STATUS.md`, which records the target as "1–2% a year"; the owner's target is 1–2% a **month**.
3. **Use the one paid-data route the registry still shows as open**: M37 dealer order flow (CLS quote) or M36 consensus news surprise (≈$69 data check). Both are owner spending decisions; neither is pre-approved here.
4. **Hold the 2025+ "final exam"** for a candidate that has already passed on data it was never fitted to. Do not open it for the AUDJPY M80 variant: M80 failed on cost, and a one-leg version does not change the edge per unit of risk enough.
5. **One register.** Make `research/combined_attempt_register.csv` the single list. Every workstream appends to it before testing, and checks `DO_NOT_RETEST.csv`.
6. **Reset expectations in writing.** A 1–2%/month target is not supported by anything found so far. Realistic options: (a) accept a slow, steady base (CVM-like) and a much longer phase-1 timeline; (b) fund the order-flow or news data and test properly; (c) stop.

## Verification performed

- Manifest SHA-256 check script (`verify_manifest.py`, session scratchpad): 0 mismatches.
- Seal check: 25/25 match.
- Router recomputation from ledgers: matches reported per-quarter fills and net exactly; t-stats computed from per-fill P&L.
- N2/S2 approximation from `TRADE-LEDGER.jsonl.gz` (pnl × 50 / risk per row).
- `python -m unittest discover -s tests` on repo root: 20 tests OK.

## 7. Addendum after `import/bot-organization` (35cab46): closest candidate and organisation

**Closest candidate: CVM.** It is the only strategy across all workstreams that passed its own sealed test. Its FundedNext replay under v6 on 2010–2024 shows ~25% of attempts reaching phase 1, with a median of ~12 years. True Opus's S-MT2 (`outputs/multi_trend/fn25_result.json`, $25k account, 2011–2024) shows phase-1 passes from 59 of 156 start months (median 26 months), but it **failed its own sealed rule** (8 of 14 years positive vs 9 needed; 0.55%/yr vs 4%), its $3,324 worst drawdown is 13% of $25k (above the 8% firm limit), and USDJPY alone made more than the whole net ($2,815 of $1,908).

**Next step that can prove or kill CVM quickly:** a frozen, preregistered out-of-sample replication on currencies CVM has never traded (for example SEK and NOK; free official sources to be confirmed), 2010–2024, same rules and stress costs, with the pass/kill line written before running. The demo forward test proves mechanics only (≈6 rebalances in 6 months).

**Organisation problems found:**
- Six parallel workstreams (OPUS 1, True Opus, Codex Chats 1–4) with overlapping lanes; three M-ID clashes in one day (`LANES.md`).
- Several live risk policies at once (P0, Sleeve C $50/trade, ACCOUNT_C v1–v6, the owner's $25 table).
- The owner's target is recorded six different ways in the chats' memory notes (1–2%/yr, 2%/month, "lower", 1–2%/month, $400/week, pass in 1–6 months).
- `TRILLZZ_SHARED_REGISTRY/build_shared_registry.py` excludes OPUS_100 by design and rewrites `DO_NOT_RETEST.csv` (line 193), so a rebuild drops the rows OPUS 1 appended.
- The "always end with a next prompt" rule (`CLAUDE_TRUE_OPUS.md` lines 61–64, OPUS 1 memory) makes every chat propose its own next experiment each turn, which drives the volume of trials.
- Cross-project reading was authorised on 2026-11-26, so later "independent" replications are not independent.
