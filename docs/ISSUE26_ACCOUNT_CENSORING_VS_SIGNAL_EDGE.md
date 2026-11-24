# Issue 26 — what the 6,204-event failed-auction scan actually proves

## Frozen original account verdict: PERMANENT NO-GO

On 2026-11-24 the owner reported six loss-making full-source scans using the approved EV-attributed AUDUSD/USDCHF/USDJPY 2017–2020 H1 Bid/Ask files. Each account scenario PERMANENTLY HALTED IN 2017 due to a stop loss greater than the PRE-ENTRY STRESSED LOSS RESERVATION. Original-direction net USD at 0/1/2pip slippage/side was -15.98 / -34.35 / -47.23. Opposite direction was -28.53 / -37.08 / -47.86. Every row had zero 2018–2020 **settled account positions**. Minimum equity remained above $4,850, and zero unresolved positions were reported. **No improvement, relabeling, or relaxation of the original account risk gates is authorized.**

The 2pip original run reported a -$9.53 settled H1-extreme loss against $5.80 reserved risk, causing permanent halt; the separate absolute $12.50 maximum-per-trade rule was not itself demonstrably exceeded. This is an actual reserve OVERRUN in the conservative model, not independently verified broker stop slippage. Do not claim an actual prop-account loss. The model assumes worst adverse H1 extreme as fill rather than observing a real stop crossing or historical queue execution.

The owner-reported six complete result rows are pinned at `evidence/issue25-owner-report-six-scenario-rejection.json`, including original ZIP SHA256 1d39ef32ccc3b88bbe3b5a35fbe6f21e1fecfebd45068949ac967fdc4ef3f5e2. The raw ZIP, repacking manifest, private local replay JSON, compiler logs and original trade records were NOT accessible in this chat. The evidence file is a copy of owner-provided summaries, not an independent full-tape re-derivation. Each original row balances **6,204 source signals = settled + rejected**, and almost all 2018–2020 candidates are counted as rejected AFTER first 2017 permanent halt. Rejection is therefore sound for the funded-account policy, but full four-year raw-signal expectancy is not measured.

## Why a separate shadow diagnostic exists

The prior strategy registry and development data are already heavily exposed, so more arbitrary threshold tuning on the same 2017–20 data would be data snooping. We are NOT changing the frozen mechanism: previous 12 contiguous H1 high/low sweep >=1 pip and close >=1 pip back inside, 3h next-hour-open exit, 40pip stop checked on adverse H1 extremes, 0/1/2pip per side, $0.14 0.01-lot commission, weekend and risk-day blackout.

New file `research/h1_failed_auction_uncensored_shadow.py` computes EACH hypothetical eligible signal outcome independently of the funded-account permanent halt, explicitly permitting hypothetical EVENT overlaps, so it can diagnose market-direction expectancy across ALL four development years. It returns all 6 original/opposite slippage variants; per-year settled event count, day count, missed quote outcome, original adverse H1 stop, reserve-overrun frequency and hard $12.50 loss frequency. **This is NOT an executable account: no shared notional reserve, no overlap restriction, no 0.25% dynamic equity, no daily loss limit, no funded-equity curve/drawdown; summing P/L across overlapping hypothetical event positions has no fundable financial meaning.**

If shadow is negative after 1pip/side, discard the signal family. If hypothetically positive, retain the original funded NO-GO, mark any observed uplift `IN_SAMPLE_DIAGNOSTIC_ONLY`, and require a new preregistered forward unseen tick/M1 study with actual broker-fill evidence and independent-day inference before proposing a *different* safely modeled strategy. **Do not use the shadow result to reoptimize on 2017–20, alter reserve or trade permissions, or unlock protected holdouts.**

## Same local Windows Codex: run exactly once, no earlier gate repeats

Repo branch: `research/issue26-uncensored-signal-diagnostic-20261124`.

Use the original 12-member 2017–20 EV H1 archive (repacked copy only if original member SHA bytes re-verified), actual private file path and true ZIP SHA256. Keep the 6 original shared-account results and original native V3 EA untouched.

```powershell
python -B -m unittest tests.test_fx_weekly_admission tests.test_h1_failed_auction_v1 tests.test_h1_failed_auction_uncensored_shadow -v
python -B -m research.h1_failed_auction_uncensored_shadow --ev-bundle 'C:\REAL\VERIFIED\EV-2017-2020.zip' --bundle-sha256 '<ACTUAL_ZIP_SHA256>' --confirm-ev-utc-schema > 'C:\REAL\OUTPUT\issue26-shadow-development.json'
```

Replace example paths/hash with genuine originals. If source ZIP/manifest differs from the pinned parser, fail. Return all six hypothetical signal scenarios with 2017/2018/2019/2020 trade counts, mean $ after costs, PF, win%, reversed control, count of >reserved and >$12.50 modeled losses, missing held quote exposures, unique days and stop counts. Explicitly state `SHADOW_NO_ACCOUNT_COMPLIANCE` in the report.

Parallel HIGHER-PRIORITY source track (already ready): prospective AUDUSD/AUDJPY/USDJPY true three-symbol quote records from same MetaQuotes-Demo server, after the registered future numeric broker-server epoch. Do not delay capture while analyzing this previously failed H1 rule. The cross-market lead test on new untouched tick records and executable Bid/Ask with one-second delayed entry is economically different from the failed hourly auction strategy.

**Status:** 44/44 SYNTHETIC tests passed in GitHub Actions: https://github.com/TimmyTrillz/trillzz-supermachine/actions/runs/45468168952 . Real 2017–20 shadow P/L **NOT YET RUN**. Historical hard funded-account NO-GO unchanged. Independent alpha=NONE. Funded deployment=NO_GO.