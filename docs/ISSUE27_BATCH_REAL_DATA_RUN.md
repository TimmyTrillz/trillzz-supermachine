# Issue #27 — batch screen THREE frozen FX ideas NOW, not another infrastructure cycle

## User priority and completed work

Previous H1 failed auction was killed by **5,393 H1 hypothetical settled events over 1,018 days**, all six expected returns negative even at 0 added slippage, and all funded-rule virtual accounts stopped in 2017. That model and USD-lead V2 are PERMANENTLY retired. **Do not tweak these ideas or re-open held-out data.**

The new **implemented** file `research/multi_mechanism_screen_v1.py` evaluates THREE different pre-defined signal drivers in ONE run, with frozen spec `research/issue27_screen_preregistration_20261124.json`: (1) 12h vs prior 36h range **compression then breakout**, (2) completed unusually large H1 bar closing near its extreme, **impulse continuation**, and (3) opposing 6h USDJPY/USDCHF moves scaled by preceding 24h hourly ranges, **cross-USD relative dispersion fade**. Trend and volatility ideas share exposure and previous family failure history; they are three explicit candidate rules, NOT three independent alpha discoveries. Neither the mechanism thresholds nor the holding/stop rules may be tuned after seeing this development dataset.

Each event uses only completed H1 historical Bid/Ask, enters at the next exact H1 observable open with side-specific Bid/Ask, one 0.01-lot position as a stand-alone hypothetical event, 0/1/2 pips additional adverse slippage EACH side, $0.14 roundtrip commission, H1 conservative observed high/low extremes for 40pip stop (not real broker path), 3h next-H1-open exit, and DST-aware Friday/weekend and provisional NY17 risk-reset avoidance. Original and opposite directions on the same source signal times are reported: **18 scenarios**, all in one JSON. This diagnostic does NOT represent a portfolio because events can overlap or occur after a hypothetical account would halt. No FundedNext returns, no account qualification, no live orders.

## Exact execution, LOCAL Windows Codex

1. Use **the existing LOCAL Codex instance on LAPTOP-LRE6PSA8**. Do not use cloud Codex for local private files.
2. Checkout branch `research/issue27-multi-mechanism-screen-20261124`; read the frozen registration, program, and these instructions. Preserve V3 and all existing original account simulations.
3. Find the exact already-approved local EV 2017–2020 three-pair (AUDUSD/USDCHF/USDJPY) **12-member** ZIP used in Issue #25/#26. Verify the SHA256 of the actual adapted file (do not supply the original container's SHA if the ZIP was repacked). Verify all decompressed original JSON/member hashes against the previous local Issue #26 provenance. If hash mismatch or source unavailable, report STOP.
4. Run the existing **30 deterministic tests**:

```powershell
python -B -m unittest tests.test_multi_mechanism_screen_v1 tests.test_fx_weekly_admission -v
```

5. Then **execute the NEW 18-scenario real-data DEVELOPMENT signal screen exactly once**:

```powershell
python -B -m research.multi_mechanism_screen_v1 --ev-bundle 'C:\REAL\VERIFIED\ev-h1-adapted.zip' --bundle-sha256 '<ACTUAL_ADAPTED_ZIP_SHA256>' --confirm-ev-utc-schema > 'C:\REAL\OUTPUT\issue27-multi-mechanism-screen.json'
```

Replace path and hash with the actual private file and real digest, not guessed names. The loader expects exactly 12 H1 JSON gzip members plus the EV manifest, validates the ZIP SHA and original bars, timestamps and quoted sides. DO NOT upload provider data to public GitHub without license permission.

6. Return a **compact 18-row comparison** with: mechanism, original/opposite direction, 0/1/2 pips/side, total signals, hypothetical settled events, events per 2017/18/19/20 year, 4-year average net $/event, profit factor, win rate, events/day, weekend/spread/missing-hour exclusions, modeled H1 stop counts, reservation and $12.50 hard-risk-overrun counts. Preserve all scenarios, not just best. Report original source SHA/member proof and independent-sample count = 0.

7. **Hard verdict in this same local run:** If all lose after 1pip per side or have tiny sample/weak 2pip stress, reject all three rules. If a rule appears promising, classify it **DEVELOPMENT LEAD ONLY**, with specific prospective unseen-day data collection, not a funding GO. Do not change stop rules after results or convert shadow-summed hypothetical event P/L into portfolio gains. Real shared-account risk/overnight session and actual intrahour fill remain a separate gate for any potential survivor.

8. In PARALLEL keep original `Issue #17` AUDUSD/AUDJPY/USDJPY future tick triangulation open. Native V1.01 exporter compiled and safety tested; once a **fresh** `TimeCurrent() >=1795568400`, collect original frozen three-pair first-hour data with exact server-epoch interval and SHA, run immutable first-hour integrity screen. This is an independent research mechanism, not a 4th variation of volatility.

## Status

New batch IMPLEMENTED, 30/30 synthetic CI checks passed; *no* actual 2017–20 performance yet evaluated for these new rules; no profit claimed. All frozen previous risk caps ($12.50/trade, $50/day pause, $4850 floor, $1000 notional, 0.01lot) remain requirements **before any future portfolio simulation**. Funded account: NO-GO. Do not spend more time on tooling until numerical screen arrives.