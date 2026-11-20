# Independent macro consensus source acquisition — 2026-11-20

**Starting Codex version:** `codex/external-signal-intake` at `ae652136abfb26797827faa33c4d90b6db18ffd5` (verified remote). Next claimed Codex `0d6c096adf64cc6ddcc0410d9b76ee83c8e900d2` was local-only at time of review.

## Provenance improvement achieved — source bytes were inspectable, forecasts were NOT verified as point-in-time

Unlike Codex's proxy, the owner's connected GitHub tool was able to fetch the **exact public Git blob**, parse its entire JSON and identify its repository revision:

- Public source repo: https://github.com/superpilot69/fred-us-macro-open-data
- Exact repository main commit inspected: `c3e2d4c79868ee516dc0ed111e1e4a28608a3a8b`
- Exact `data/investing-us-macro-consensus.json` Git blob SHA-1: `7d517f569a1f8eca64ab052499c4a22e61bbb64f`
- File claims snapshot generation `2026-04-25T03:54:14.015Z`; data nested under 14 `series[]` and `occurrences[]`.
- Source JSON was read and parsed **in memory through the GitHub connector**, not downloaded into Codex's filesystem or committed here. Underlying rights remain those of original providers, not conferred by a third-party GitHub repo.
- The repo's original `LICENSE.md` says underlying source owner restrictions apply; it is not a licence grant from Investing.com or FRED.
- No original pre-release forecast scrape timestamps, no archived 2017–2020 daily forecast snapshots, no issuer-first-print authentication, no broker fees/ticks, and no historical feed publication latency were established.

## Directly measured retrospective event counts (NO FX return analysis)

Count an occurrence only if `actual != null` and `forecast != null`. Simultaneous CPI/core CPI and NFP/unemployment/hourly earnings are **one release clock**, not multiple independent trades. The timestamp values are labels in the 2026-retrospective file; they are **not authenticated timestamp-of-first-availability**.

| Development year | Calendar records | Both actual and forecast | Distinct timestamp labels with both | Distinct calendar dates |
|---|---:|---:|---:|---:|
| 2017 | 192 | 191 | **133** | 122 |
| 2018 | 192 | 192 | **137** | 126 |
| 2019 | 196 | 192 | **135** | 124 |
| 2020 | 206 | 189 | **133** | 124 |

Of these, the `ICSA` / initial jobless claims series alone includes 52, 52, 52 and 53 paired rows in 2017–20. There is **sufficient nominal date frequency** to avoid the simplistic VIX-frequency failure, but 133 timestamps per year is an **upper-bound calendar observation count**, *not* 133 non-overlapping risk-eligible FX trades or valid surprise measurements. The series includes preliminary/updated fields without proof of pre-event forecast history. Examples of entries with same-time release relationships must be de-duplicated at an actionable USD event clock. Before calculating returns, perform legal-access, vintage, first-print, calendar, news-rule, and Bid/Ask checks.

One publisher's FRED series may not be semantically identical to the calendar indicator; **verify exact indicator definitions and units** before creating surprises. Do not treat numerical agreement as proof of vintage accuracy.

## Separate HF dataset source revision also located, but failed PIT gate

[HF Forex Factory calendar upload history](https://huggingface.co/datasets/Ehsanrs2/Forex_Factory_Calendar/commits/main) documents original `forex_factory_cache.csv` upload **2025-04-14, commit `15b1491`**; the file is about 68.2 MB. This pins when an historical snapshot was uploaded, **not** when any 2017 forecast was available. A 2026 README/update doesn't change that. The upstream Forex Factory usage rights still require separate assessment. The snapshot itself was **not fetched and verified in this review**.

## More suitable authoritative revision routes (not acquired)

[ALFRED real-time vintage API](https://fred.stlouisfed.org/docs/api/fred/realtime_period.html) can reconstruct official published data vintages. This solves *actual-value revision* risk to its archival granularity, but **FRED does not supply analyst consensus forecasts**, and some public vintage dates do not prove original intraday release time.

[Trading Economics Point-in-Time calendar](https://docs.tradingeconomics.com/economic_calendar/point-in-time/) documents snapshots including `Actual`, `Forecast`, `LastUpdate`, and revisions. The API example requires an API key; entitlement, permissible redistribution and full 2017–20 historical availability are **NOT established**. Do not pay, scrape behind protections, or assume free access.

## Decision and next action

**Retrospective row-count/source-revision gate: PASS. Point-in-time forecast authenticity: FAIL/UNVERIFIED. FX strategy gate: BLOCKED.** This materially narrows the acquisition blocker, but creates **no tradeable signal**. No historical FX returns or held-out years examined; no rule preregistered.

The sibling `audit/inspect_macro_consensus.py` is a self-contained, zero-dependency **read-only** verifier that asserts the Git blob identity before outputting yearly counts and later source SHA256. Run it with an authorized private copy of that exact JSON. The source must stay out of the project Git history.

Practical next step: Obtain explicit vendor-supported 2017–20 *point-in-time* consensus snapshots or independently archived pre-release forecast evidence for a small predefined high-impact subset. Confirm 2017–20 event timezone/forecast units and compare first reported actuals against ALFRED/official release PDFs. If no verified snapshots are available under free lawful access, close macro-surprise as blocked rather than trade on reconstructed values. H1 quotes are coarse; post-news fills and broker news windows need actual ticks before promotion.

Do not tune older hypotheses or relax **$1000 total gross, $12.50/trade, $50/day, $4850 floor**. Preserve R21 2014–16 and 2021+ held-out periods; no trades, purchases, merges or deployment.
