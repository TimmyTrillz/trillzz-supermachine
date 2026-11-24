# Issue #25 — one actual new market-structure strategy, 2017–2020 EV development data

**Priority:** execute actual six-scenario P/L immediately on available permitted raw EV H1 Bid/Ask OHLC. One account per scenario, three pairs share account. **No data access in ChatGPT cloud to original private local EV ZIP**, so the real-market 2017–20 result must run on existing LOCAL Windows Codex. This artifact is an actual implemented Python backtester, not a proposed idea. No live/funded orders.

## Completed predecessor (do not waste time rerunning)
Issue #24 USD-lead cross-market strategy finally completed all 560 H1 signals after a preregistered pre-entry Friday blackout. All six P/L simulations were negative; original at 0/1/2pip per side net -$64.54 / -$139.68 / -$144.00, and 2019/2020 stressed trade frequency failed. All six settled+rejected = 560 signals and zero unresolved exposures. **PERMANENT REJECT the USD-lead V2.** The local 2017–20 EV files and results are already exposed development data.

## New economic mechanism
A prior 12-hour **range auction fails**: the just-completed H1 Bid high sweeps the previous consecutive 12 H1 highs by >=1 pip but its Bid close returns >=1 pip below that range high => sell next H1 open; symmetric below-low sweep / close back above => buy. If both extremes swept within the same finished hour, abstain (sequence unknown). If any prior H1 bars are missing, no signal. **This is not a tuned copy of the two-leg USD-lead**; it tests rejected auction acceptance. It is nevertheless a reversal hypothesis and may share failure mechanisms with earlier shock-fade candidates—declare correlation, not an independent alpha family.

One signal is frozen for all three eligible **AUDUSD/USDCHF/USDJPY** on already-inspected 2017–20 EV source. When several pairs signal in the same hour, the frozen shared-account tie break is AUDUSD, USDCHF, USDJPY. Opposite-direction control on exactly the same signal list. No learning or optimization.

Entry at first next H1 **Ask open** (long) or **Bid open** (short), plus adverse 0/1/2-pip slippage per side, and <=2.0-pip entry spread. 40-pip stop checked on every occupied H1 bar's adverse Bid low/Ask high; conservatively fill at that **worse observed extreme**, not a conveniently exact stop. If no stop, time exit at Bid/Ask open exactly 3 hours after entry, with no gap filling. Before entry, forbid Friday 16:00 New York through Sunday 17:00 New York exposure and any 3-hour hold that straddles provisional New York 17:00 internal risk reset.

One separate $5,000 virtual account per scenario across all three symbols; 0.01 lot (1,000 base units); $1,000 gross USD notional max; $12.50 or 0.25% equity per trade; $50 internal daily loss pause; $4,850 absolute equity floor; provisional $0.14 FX roundtrip commission; adverse 20-pip gap reserve. For USDJPY and USDCHF profit conversion uses actual source quote and conservative adverse denomination. The account marks intrabar risk by observed H1 extremes. **H1 extrema are not executable timestamped tick fills**; actual broker fill path remains unverified. Even a passing result remains DEVELOPMENT ONLY.

## ACTUAL local run now — don't wait on Issue #21 future data

Use the same LOCAL Windows Codex on `LAPTOP-LRE6PSA8`:
1. Checkout branch `research/issue25-h1-failed-auction-20261124` and read frozen spec `research/h1_failed_auction_registration_20261124.json`. Preserve frozen native V3, Issue23/24 source ZIPs, source member hashes and completed rejected USD-lead report.
2. Identify the original **existing** EV 12-member H1 ZIP used by prior studies. Require its exact byte SHA-256. Do not substitute a new market-data vendor. Independently verify original local bundle SHA against the original private file. Provider's upstream compressed-file hash remains unverified even if internal members match.
3. Run all **32** deterministic tests first:

```powershell
python -B -m unittest tests.test_fx_weekly_admission tests.test_h1_failed_auction_v1 -v
```

4. Run 2017–2020 **six scenarios only, once**, using the actual local ZIP path and actual SHA256:

```powershell
python -B -m research.h1_failed_auction_v1 --ev-bundle "C:\\REAL\\EXISTING\\12-member-H1-bundle.zip" --bundle-sha256 "<EXACT_ZIP_SHA256>" --confirm-ev-utc-schema > "C:\\REAL\\EXISTING\\issue25-failed-auction-development.json"
```

Replace placeholders; never claim a placeholder was executed. The loader validates archive SHA, 12 exact files, EV source manifest, 2017–20 UTC timestamps, monotonic H1 bars, bid/ask OHLC consistency. It records all original member SHA256; do not upload licensed raw bars without permission.

5. Return **all six runs**, including candidate count by symbol, signed and inverse controls at 0/1/2 pip slippage per side, 2017/2018/2019/2020 trade counts, rejected reasons (weekend, overlap, missing entry, stop, notional, reserve, risk-day), mean $ P/L per trade, PF, win%, net USD, all stop/gap outcomes, min marked equity, realized/intrabar DD, halt reason and **any unresolved quote**. Recheck source member hashes against Issue23/24 manifest.
6. **Fail quickly and definitively** if any year has fewer than 40 settled trades, if any normal/stressed after-cost expectancy <=0, if opposite is as good/better, if unexplained/unresolved held gaps, or if the risk reserve/floor is breached. NO parameter search or extra clock variants on that same EV tape. If development passes, register truly future untouched data prior to OOS checks; no promotion on 2017–20 alone.
7. Keep independent Issue #17 future 3-pair tick triangulation separate and continue it when eligible. This new H1 market-structure study is another **single development candidate** under the already heavily tested 2017–20 archive, not a replacement for independent future verification.

**Status:** Module implemented; 32/32 synthetic tests passed CI; actual 2017–20 EV market P/L **NOT YET MEASURED** in the ChatGPT session. Original Issue24 USD-lead permanently rejected. V3 and approved funded account not touched. Funded deployment NO-GO.
