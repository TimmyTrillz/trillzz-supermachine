# $400 Phase 1 research results

**26 November 2026 — none of the three tested rules reached +$400.** The two fixed rules produced enough trades for the development screen and lost money in both chronological blocks. The adaptive rule traded less often and also lost money. The prospective holdout remained sealed.

| Direction rule | Trades per execution model | Baseline net | Stressed net | Baseline net before commission |
|---|---:|---:|---:|---:|
| Continue the strongest relative move | 267 | −$390.32 | −$520.52 | −$240.80 |
| Fade the strongest relative move | 267 | −$214.88 | −$339.20 | −$65.36 |
| Choose direction using prior-window outcomes | 10 | −$54.60 | −$58.76 | −$49.00 |

The three-pair replay processed 53,599,020 raw quote records from 33 HistData archives (EURUSD, GBPUSD and NZDUSD). In 476 scheduled windows, 95 were excluded by the calendar proxy, six lacked fresh anchors, and 108 had residuals below 4 bps. The remaining 267 windows were executable in both cost models. The selector had enough training history to score 207 of those windows and entered on ten. Removing commission leaves spread and modeled slippage in the baseline comparison.

The fixed continuation rule lost $367.64 and $152.88 under stress in the two blocks. Reversal lost $128.08 and $211.12. The switch between which side was less lossy illustrates why choosing a rule after looking at the block results would be misleading. The adaptive rule used only labels from earlier London dates. Re-scoring with the later rows deleted yielded exactly the same earlier scores and trade choices at three cutoffs.

## Phase 1

Each rule and execution model produced zero passes in 81 overlapping 180-weekday challenge starts. The result holds with 30-day and 60-day modeled inactivity limits. January 2026 is absent from the common feed. Restricting the replay to the 16 starts that occur once coverage resumes in February still produced zero passes for every rule. The least-negative ending P&L in that fully covered subset was −$11.40 for the adaptive baseline, which was also stopped by inactivity. Among the two fixed strategies, the best scheduled ending P&L in the fully covered subset was −$132.56 for reversal at baseline.

Use one qualifying trade per day as a rough capacity benchmark. At 180 trades, reaching +$400 requires an average of about +$2.22 net per trade before allowing for the challenge loss limits. The reversal averaged −$0.80 at baseline and −$1.27 under stress. These simulations point to negative expectancy as the obstacle even after increasing the number of viable entry windows.

## Evidence

Run `python -B phase400/run.py` and `python -B phase400/adaptive.py` from the workspace. These run offline from existing bid/ask archives with modeled spread, commission, latency, slippage and risk. GBP- and NZD-specific news adjustments and FundedNext venue behavior are unverified. The analysis evaluates quote continuity retrospectively as a data-coverage filter. Results are simulations.

[Fixed protocol](PROTOCOL.md) · [Adaptive protocol](ADAPTIVE-PROTOCOL.md) · [Fixed results](RESULTS.json) · [Adaptive results](ADAPTIVE-RESULTS.json) · [Trade ledger](TRADE-LEDGER.json)
