# TRILLZZ SUPERMACHINE — owner-side engineering takeover / 2026-11-20

## Verified baseline
- Starting point: `codex/shy-usdjpy-development`, `7a48882bab3e60e4e6485227a346d02c719ff5d4`. SPY→AUDUSD and SHY→USDJPY remain permanently rejected on their frozen, inspected development periods. No strategy has cleared independent OOS, funded lot grid, realistic broker costs, and forward demo gates.
- Research-only. No real trade, EA compile, evaluation account, purchase or merge is authorized.
- Approved research protections unchanged: $5,000 nominal starting equity; $12.50 or 0.25% equity maximum proposed trade risk, $1,000 total gross notional, $50 internal daily loss, $4,850 internal equity floor, one position, and fail-closed quote/position accounting.
- Source contamination boundaries: 2017–2020 previously inspected development; 2014–2016 R21 holdout and 2021+ protected data not accessed.

## Concrete new deliverable
`research/fxcm_h1_intake.py`: a standalone Python standard-library data acquisition + integrity stage for **independent FXCM historical USDJPY and USDCHF H1 Bid/Ask**, with cited public source structure https://github.com/fxcm/MarketData/blob/master/CandleData/README.md .

It:
1. Uses FXCM's `https://candledata.fxcorporate.com/H1/SYMBOL/ISO_YEAR/WEEK.csv.gz` documented pattern.
2. Restricts symbols and years to an explicitly reviewed development partition, validates ISO-week bounds, filters boundary rows from other calendar years, verifies gzip size, CSV header, UTC H1 opening clock, strictly increasing timestamps, positive OHLC and quote-side integrity, and refuses zero/crossed Bid/Ask opens/closes.
3. Hashes original compressed files, writes private normalized JSONL and a provenance/coverage manifest locally; outputs source claims as **indicative research**, never authenticated funded broker fills. No archive or dataset is committed to Git.
4. Stops on provider HTTP errors or inaccessible network without synthesizing quotes or silently reporting success. A dry-run requires no network.
5. Does not issue any trade or calculate strategy profitability.

**Local executed verification**: `python -m unittest discover -s tests -p test_fxcm_h1_intake.py -v` => **10 passed, 0 failures** on synthetic inputs; `python -m research.fxcm_h1_intake --symbols USDJPY --years 2017 --dry-run --max-weeks 2` enumerated the correct source paths without network. Remote script blob must match locally tested Git SHA-1 `7e588928d67e9337d11d8d711ec54dda9fda8a54` and tests blob `40d0c77559e250b9426953b6974137bd2ca7bc62`.

**Important limits**: the current isolated execution container has DNS/network access blocked, so this run **did not download or analyze any live FXCM historical candles** and does not prove the provider endpoint is currently responding or that headers match for all weeks. Before accepting the intake as a verified live source, run it from a network-enabled environment and inspect manifest, first/last day, missing weekends/holidays and real sample headers. FXCM's own documentation states that their data are indicative, UTC-stamped and based on Active Trader spreads; this is not the FundedNext broker feed. The provider terms restrict reuse; raw files must remain private.

## Reproduce / next executable steps
```bash
python -m unittest discover -s tests -p test_fxcm_h1_intake.py -v
python -m research.fxcm_h1_intake --symbols USDJPY USDCHF --years 2017 2018 2019 2020 --out PRIVATE_DATA/fxcm
```
A successful data stage is **not a successful backtest**. Next, select and pre-register one genuinely new, capacity-plausible mechanism *before calculating returns*, implement source-specific conversion into the existing execution/risk simulator (do not rewrite risk controls or reuse sealed years), run adverse and stressed costs plus same-clock placebo controls, and issue a binary REJECT / INCONCLUSIVE / GO-FOR-BLIND-VALIDATION decision with complete trade and rejection ledgers. No data, no performance claim.

## Rules check (public, not account authorization)
- Stellar Lite $5k phase one $400, phase two $200, 4% daily and 8% total firm limits. 2 trading days applies to accounts purchased/reset on or after 2026-10-12; older requires 5. Dashboard/account overrides must be inspected before trading.
- EAs are permitted only on eligible MT4/MT5 accounts **under $50k**, with approved paid add-on. $50k+ manual-only; no automated scaled $100k bot under present published rules. Confirm broker account stage and add-ons before future EA work.
- FundedNext forbids challenge-passing EA gimmicks, automated mimicry, and other prohibited tactics. Stricter research caps stay unchanged.
Sources: https://help.fundednext.com/en/articles/17253939-stellar-lite-account ; https://help.fundednext.com/en/articles/8019803-what-are-the-minimum-trading-days-in-fundednext-challenges ; https://help.fundednext.com/en/articles/8020763-is-ea-allowed-in-fundednext

### Gate
**PRODUCTION: NO-GO.** **DATA ACQUISITION: CODED + SYNTHETIC VERIFIED; LIVE DOWNLOAD BLOCKED IN CURRENT RUNTIME.** **ALPHA: 0 new empirical tests / 0 newly profitable strategies claimed.**
