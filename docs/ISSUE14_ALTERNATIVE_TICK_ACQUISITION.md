# Issue #13 continuation — external AUDUSD tick acquisition fallback (2026-11-24)

## Current decision
The five 2018 \`quote_halt\` events in the previous 96-callback **Open prices only** run are explained by the model's absent Bid or Ask update flags. They do NOT prove real-feed invalidity; do not relax the 2,000 ms freshness rule. The previously requested Dukascopy tick downloader failed with HTTP 403; a separate feed attempt returned 429. Neither yielded an actual original 2018 CSV, so original-source/native tick parity remains blocked.

## Candidate A — FXCM's historical weekly tick archive, **2019** development day

**Provider's tick archive specification:** https://github.com/fxcm/MarketData/blob/master/TickData/README.md

The official FXCM TickData README states that tick archives start January 2019 and include AUDUSD, indexed as \`https://tickdata.fxcorporate.com/{instrument}/{year}/{ISO-week}.csv.gz\`. Its root README alternatively directs tick-data inquiries to premiumdata@fxcm.com; therefore **the current availability of a particular weekly archive is unverified**, not guaranteed. Timestamps are described as UTC, quotes as indicative Active Trader prices, subject to EULA. QuantConnect's FXCM tick decoder uses \`yyyyMMdd HH:mm:ss.ffff\` with Bid/Ask, which our converter treats as a *strict provisional source schema*; verify against the actual downloaded file instead of assuming.

### Windows local Codex action — one source connectivity attempt
On local \`LAPTOP-LRE6PSA8\` (not cloud), with NO broker login or funded account, try to download exactly **one** developer-period weekly archive for Jan 8, 2019 (ISO week 2). Keep the downloaded archive private and unmodified. Do not run a brute-force downloader or repeatedly retry 403/429; a single ordinary attempt plus the HTTP status and useful response headers is enough.

~~~powershell
$uri = 'https://tickdata.fxcorporate.com/AUDUSD/2019/2.csv.gz'
$folder = Join-Path $env:USERPROFILE 'Documents\TRILLZZ-private\fxcm'
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$archive = Join-Path $folder 'AUDUSD-2019-week02.csv.gz'
try {
    Invoke-WebRequest -Uri $uri -OutFile $archive -ErrorAction Stop
    Get-Item $archive | Select-Object FullName,Length
    Get-FileHash -Algorithm SHA256 $archive
} catch {
    Write-Host "FXCM_ACQUISITION_BLOCKED: $($_.Exception.Message)"
    if (Test-Path $archive) { Remove-Item $archive }
}
~~~

If successfully downloaded, inspect GZIP magic, archive integrity, exact CSV header, timestamp precision and UTC ordering. Do NOT claim that a 200/redirect HTML body is market data. Then, from the GitHub repository root:

~~~powershell
python -B -m unittest tests.test_fxcm_tick_week_adapter -v
python -B -m research.fxcm_tick_week_adapter --week-gz "$archive" --day 2019-01-08 --source-uri "$uri" --out "$folder\parsed-20190108"
python -B -m research.dukascopy_mt5_bridge --input "$folder\parsed-20190108\dukascopy_schema_AUDUSD.csv" --out "$folder\mt5-20190108"
~~~

The first script stages a **source-verified, one-day, strict .csv.gz to canonical tick CSV** with hashes and original recorded provider URI; the existing second script produces MT5 custom-symbol import and separate reference tape. It rejects fractional seconds requiring lossy millisecond rounding; do not silently change those timestamps. If actual source layout differs, capture only a REDACTED header/sample of a few rows and modify parser after verifying schema. Do not write a fake input file.

Native GUI MT5 next: use an isolated custom symbol \`AUDUSD_TRZDEV\`, imported external 2019 ticks, matching currency/contract terms; no trading API. Preserve previous unchanged V2Parity EA. Verify custom symbol import was successful and whether a GUI local-only real-tick tester run actually processes those imported records. Record the genuine tester journal, callback tape, imported tick export, virtual ledger and clock mapping. An \`OnTick\` event may coalesce ticks, so compare complete input source vs import export before comparing generated callback events; don't assert every input tick must produce a callback. Report explicit provenance limitations.

## Candidate B — TrueFX free historical archive (requires personal registration)

Official: https://www.truefx.com/truefx-historical-downloads-2/ . TrueFX describes institutional top-of-book tick data for free, but directs users to **log in/register** at https://www.truefx.com/truefx-registration-2/ . If FXCM archive unavailable or unsupported, use this path without buying a feed or asking for passwords; download only AUDUSD January 2018 or January 2019 if offered, preserve original ZIP/CSV and hash. **Its original layout is not identical to the converter above**; inspect data schema and build a verified isolated TrueFX parser if needed. Do NOT label an account registration as completed, or claim the file is already available.

## Proven engineering work and remaining risks

\`research/fxcm_tick_week_adapter.py\` plus \`tests/test_fxcm_tick_week_adapter.py\`: 12 synthetic tests executed with Python; 12 passed. Tested malformed headers, missing period, out-of-scope 2018/2021 years, reversed clocks, crossed prices, NaNs, duplicate millisecond events and sub-ms precision. Synthetic test passes are NOT actual FXCM downloads, MT5 tick imports or parity. The branch preserves all original 2017-2020 assumptions; NO 2021+ protected data opened. No extra risk, broker order, funded connection, or live strategy testing.

Hard stop: if neither true original archival download is obtainable, status remains **DATA_ACQUISITION_BLOCKED**. Do NOT pay for data, infer missing prices from bars, invent fills or claim broker-equivalent execution. The positive-expectancy strategy gate remains untouched and **FUNDED_DEPLOYMENT=NO_GO**.
