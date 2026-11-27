# CROSS-SESSION REVIEW (all TRILLZZ Claude sessions on this machine)

Written 2026-11-26 at the owner's explicit request ("go through every single chat"), after the owner chose "All my Claude sessions" when warned this breaks CHALLENGE.md isolation.
**Isolation breach, recorded:** this workspace has now read the opponent's (SONNET_100) transcript and two other TRILLZZ projects. Any later work here is no longer independent of them. Read-only: no files in other workspaces were opened or changed, only session transcripts.

Model note: phases 1-5 of this session ran as **Sonnet 5.5** (`claude-sonnet-5-5`, as logged in MODEL_ID.md) despite the folder name OPUS_100; this review is written by **Opus 5.5** (`claude-opus-5-5`) after a model switch.

## 1. The four sessions

| Session | Folder | Model | Scope | Bottom line |
|---|---|---|---|---|
| **This one** (OPUS_100 duel) | TRILLZZ_CLAUDE_DUEL_PRO_STARTER/OPUS_100 | Sonnet 5.5, now Opus 5.5 | 2023-24 M15, 4 USD pairs; S001-S030, quality gate, engine v2, S034-S043 | 32 strategies, 92 configs, 0 validated; S034 rejected; S040 fails economics; S042 vol-transmission supported (non-directional) |
| **Duel opponent** (SONNET_100) | .../SONNET_100 | Sonnet 5.5 | Same challenge; S001-S020, quality gate, H1-H5, power screen, M03 round numbers | 20 strategies, 89 variants, 0 validated; power screen found no Class A idea; M03 not supported |
| **TRUE OPUS** (still running) | TRILLZZ_TRUE_OPUS_CLEAN_START/TRILLZZ_TRUE_OPUS_100 | Opus 5.5 | Engines v1-v12, S001-S019, carry, rates, value, weekend, S004, MT5 demo export 2010-2024 | ~25 ideas, 0 passed; S011 FOMC RESEARCH ONLY; S019 carry RESEARCH ONLY; currently about to run USDJPY Tokyo-fix gate X1 |
| **Arena / reconciliation** | workspace-01a1fae7 | (not stated) | Registry v13-v18, cost reconciliation, execution baseline, X1 Stage 0, X3 (S009 replication on HistData 2010-17) | 41 tests, 29 mechanisms, 17 families, 0 validated; X1 FAIL on cost; X3 REJECTED |

**Across all four sessions: zero strategies have a validated after-cost edge.** The two consistent positive-before-cost signals are the London/ECB fixing effects (gross ~0.4-2 pips) and S011 FOMC (16 events, p = 0.052 after the clock fix), and neither survives costs, power or the approved risk limits.

## 2. Same mechanism, tested in several sessions

| Mechanism | Where tested | Results |
|---|---|---|
| Fixing / home-hours windows (Krohn et al.; Breedon & Ranaldo) | This session S034 leg A, S040; Sonnet H1 (both legs); TRUE OPUS S003, S009; Arena D2-06, X3 | Gross sign matches the papers in 2023-24 (+1-2 pips) but is below the 1.4-3.1 pip cost everywhere. X3 over 2010-17 (AUD/NZD home hours) is **negative even before costs** (−1.19 pips, t −2.04) |
| Tokyo fix USDJPY | Arena X1 Stage 0 (**FAIL**: cost 2.3x the paper's 2 pip move); TRUE OPUS X1 (pending, running now) | **TRUE OPUS is about to re-test a mechanism Arena already closed on cost.** Worth telling that session |
| Weekend gap reversal | This session S012; Sonnet S010; TRUE OPUS v12 and 10-year gate | Fails power/cost everywhere |
| Cross-sectional currency momentum | This session S039 (reversed sign); TRUE OPUS S008 (defective, corrected to −$124.59); Arena D2-20 (child of S008) | Not supported |
| Carry / rate differential | TRUE OPUS v9 (rejected), S019 (RESEARCH ONLY); Arena X2 blocked | Blocked on real swap data |
| Currency value | Arena N7 (underpowered); TRUE OPUS Batch 8 (blocked by power) | Not testable with 4 currencies |
| Round numbers (Osler) | This session S019; Sonnet M03 | Not supported |
| Month-end equity hedging (Melvin & Prins) | This session S030 (proxy, watchlist); TRUE OPUS S004 (BLOCKED_DATA) | My S030 proxy is weaker than TRUE OPUS's approach; the paper's equity data isn't free |

## 3. Facts from other sessions that change results in THIS workspace

1. **Commission is probably double what I charged.** Arena v15 and TRUE OPUS read FundedNext's official page as $7 per standard lot **per side** = $0.14 per 0.01-lot round trip (C14). Every engine run here used $0.07 (C07). At C14:
   - S034: base +$6.47 → about **−$29.86** (519 trades × −$0.07);
   - S040 GBPUSD: base +$9.27 → about **−$26.99** (518 trades);
   - every other strategy loses $0.07 more per trade. No decision flips to positive; S030's watchlist total (+$34.81 on 52 trades) would fall to about +$31.17.
   The lot basis is still unconfirmed (no FundedNext account exists); both C07 and C14 should be shown.
2. **The broker clock is probably EU-DST, not New-York-aligned.** TRUE OPUS established (FOMC spikes on 15 of 16 days, NFP spikes in early-November mismatch weeks, and a bar-for-bar match with MetaQuotes-Demo, whose server is UTC+2/+3 on EU dates from 2015) that the DATA files run on **UTC+2 winter / UTC+3 on EU summer-time dates**. My "NY + 7h" assumption agrees with that except in the ~7 US/EU mismatch weeks per two years. My S034 robustness clock test excluded mismatch weeks, so it could not tell the two apart, and its claim of support for a NY-aligned clock is **overstated**. Consequences:
   - **S034:** 07:00 London is broker 09:00 all year under EU-DST, so the original start was correct and my "timezone-aware" T3 schedule (10:00 start in mismatch weeks) was **wrong**. The intended end (08:00 New York) is broker 14:00, not 15:00, in mismatch weeks.
   - **S040:** London 16:00 is broker 18:00 all year, so my 19:00 mismatch-week starts were wrong, and the 23:00 end (16:00 NY) should be 22:00 in mismatch weeks.
   - Both affect ~35 trading days of ~510 (about 7%). Neither result is anywhere near the economic bar, so no verdict changes, but the robustness document needs an erratum.
3. **The owner's real account is a £5,000 GBP MetaQuotes-Demo account; no FundedNext account has been bought.** This workspace modelled $5,000 USD and provisional FundedNext limits from third-party sites. TRUE OPUS later read FundedNext's official pages: 1:100 leverage for Stellar Lite forex, 4% daily and 8% overall loss limits including open positions, no fixed maximum lot. My FUNDED_FEASIBILITY.csv is still labelled provisional, which remains correct.
4. **The owner's other projects use a stricter internal risk policy (P0):** $1,000 gross notional, $12.50 per-trade risk, $25 aggregate, $50 daily pause, $150 shutdown. Under P0 only one AUDUSD or NZDUSD 0.01 position fits; EURUSD and GBPUSD don't fit at all. So S034 and S040 (EURUSD/GBPUSD) **could not trade under P0 even if they had an edge**.
5. **Data is byte-identical to MetaQuotes-Demo bars**, and a clean 2010-2024 M15 export of the same four pairs exists in TRUE OPUS (1.49 million bars, zip sha256 `291a0721…`). That is 7.5x more history than this workspace used, with 2010-2014 clock unverified. Sonnet's phase 5 concluded the fix-window idea (M01) needs about 7 years to be testable; that data now exists in another project.

## 4. Things other sessions did better, or I should adopt
- **Power first.** Sonnet's phase 4 and TRUE OPUS gates compute minimum detectable effect before any return is looked at; that would have saved most of my 90 batch 1-2 trials.
- **Clock-based exits and fail-closed fills** (TRUE OPUS engine v4/v6): my engines still count bars for time exits; a missing bar shifts the exit (the S011 defect). My engine v2 inherits this.
- **Open-trades-at-data-end** are realised in my engines at the last bar; TRUE OPUS v6 reports them as unrealised instead.
- **Multiple-testing control across all trials** (Arena v17: White's Reality Check / Hansen SPA, p = 0.59 / 0.32 for the best of 33): the same test on my 92 configurations would almost certainly show the same.

## 5. Open items across the projects
- TRUE OPUS: USDJPY Tokyo-fix gate X1 is running now; Arena already failed this mechanism on cost (see section 2).
- All projects: commission lot basis, real spreads/swaps, and account currency still need confirmation from a real account.
- This workspace: errata for the C14 commission and the EU-DST clock were applied on 2026-11-26 (`ERRATA_C14_EUDST_20261126.md`); the EU-DST clock was independently confirmed on this workspace's own data.
