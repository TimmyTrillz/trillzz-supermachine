# AUDUSD strategy research milestone

## Outcome

All three frozen hypotheses failed their October development screen. Each lost pips even with observed bid/ask spread as the only transaction cost. None advances to a demo or an untouched evaluation window.

[Trade ledger](../evidence/audusd-strategy-study/trades.csv) · [Equity curves](../evidence/audusd-strategy-study/equity.svg) · [Full metrics and controls](../evidence/audusd-strategy-study/summary.json)

These are simulated closes from the original AUDUSD quote events. P/L and equity are cumulative pips per unit across equal-weight hypothetical trades. The ledger carries the source event indices, source-clock times, direction, exit reason, observed spreads and modeled net P/L. It contains no price feed or account data.

## What was frozen

The [manifest](../research/audusd_preregistration.json) was committed as `e944b4c` before any strategy outcomes were calculated. October had already been inspected for source quality and is a development sample with no out-of-sample status. Early and late October are fixed stability slices. Parameters stayed fixed across both slices and all frictions. The test used the single October 2026 archive; the sealed R21 holdout stayed closed.

- **Trend continuity.** Take the direction of three consecutive same-direction bar moves with at least two pips of net movement.
- **Liquidity-shock reversal.** Fade a move of at least three pips after the preceding two bars moved by at most one pip in total.
- **Repricing pressure.** Go long when upward Bid changes exceed downward Ask changes by 20 in a completed bar. Go short for the inverse imbalance.

The runner groups 256 eligible quote states per event bar, resets bar history on a source date change or a gap beyond 60 seconds, and submits signals after bar close. Entry needs a later eligible event after 250 milliseconds and expires after two seconds. Quotes need two positive, uncrossed sides, a positive spread and update ages of at most two seconds. Stops, a time/event limit, and gaps trigger closes using the next observed executable side under the model. The modeled stop threshold is five pips, before fees. Stop-through gaps can exceed that loss. An open trade at end of input would remain unresolved; none remained unresolved in this run. Opposite-direction controls use the same rules with the entry direction reversed.

## Results

The replay consumed 3,373,787 rows. It used 2,322,213 states, excluded 529,569 incomplete or nonpositive-spread states, and excluded another 522,005 states for stale quote sides. Counts are mutually exclusive. The ledger contains 12,974 modeled trades across the three hypotheses, three cost scenarios and their controls. Simulations overlap in time and must be assessed separately.

### Friction scenario

| Rule | Trades | Net pips | Win rate | Profit factor | Expectancy per trade | Max drawdown, closed | Max drawdown, marked |
|---|---:|---:|---:|---:|---:|---:|---:|
| Trend continuity | 913 | −1,096.40 | 22.45% | 0.184 | −1.201 | 1,096.40 | 1,096.80 |
| Liquidity-shock reversal | 96 | −150.40 | 21.88% | 0.150 | −1.567 | 150.40 | 158.80 |
| Repricing pressure | 1,135 | −1,596.10 | 18.50% | 0.136 | −1.406 | 1,596.10 | 1,596.40 |

Drawdowns are in pips. Closed drawdown uses realized P/L after each close. Marked drawdown samples liquidation value on eligible events, with modeled exit friction, and leaves gaps unmarked. Win rate, factor and expectancy use net results. Profit factor is gross positive P/L divided by the magnitude of gross negative P/L.

### Cost sensitivity and controls

| Rule | Observed spread only, net pips | Friction, net pips | Stress, net pips | Friction early / late expectancy | Opposite control friction expectancy |
|---|---:|---:|---:|---:|---:|
| Trend continuity | −95.10 | −1,096.40 | −2,349.50 | −1.092 / −1.306 | −1.594 |
| Liquidity-shock reversal | −46.30 | −150.40 | −286.00 | −1.157 / −1.913 | −1.395 |
| Repricing pressure | −349.20 | −1,596.10 | −3,122.55 | −1.246 / −1.578 | −1.449 |

Friction adds 0.20 pip adverse slippage and 0.35 pip fee equivalent per side to observed spreads. Stress doubles the spread around the observed midpoint and uses 0.50 pip slippage and 0.50 pip fee equivalent per side. The scenarios can produce different stop outcomes and trade counts. Early and late friction expectancy was negative for every rule. The reversal rule also underperformed its opposite control. The preregistered advancement rule rejects all three.

## P0 safeguards and execution evidence

I used Claude's PR #4 probe to identify the two partly satisfied safeguards that concern source evidence. The reservation APIs now require an explicit reset time and its evidence reference, including callers outside the SQLite store. Contract construction now hashes the supplied normalized archive bytes and checks the numerical fields against those same bytes. A hash verifies identity and consistency. The caller must independently verify where the evidence came from. Existing account caps and thresholds were preserved. Separate diagnostic fills have no account, leverage, lot size, margin or trading permissions.

No MetaQuotes-Demo export was available in the workspace for this run. The friction inputs are sensitivity assumptions. The runner uses source-wall-time intervals and assumes a quote is actionable at its event for the diagnostic. UTC, broker sessions, liquidity depth, queuing, partial fills, commission, financing, volume grid, slippage and provider accounting remain unverified. A sourced MetaQuotes-Demo contract could support a later provisional demo-spec run. FundedNext conditions require their own evidence.

## Reproduce and review

Use the original private ZIP as `ORIGINAL`. Its SHA-256 is recorded in the manifest and checked before replay. Python 3.12.14 ran the complete suite with the supplied original. [Test transcript](../evidence/audusd-strategy-tests.txt) · [Reproducibility check](../evidence/audusd-strategy-reproducibility.txt) · [Artifact hashes](../evidence/audusd-strategy-sha256.txt)

```bash
TRILLZZ_AUDUSD_ORIGINAL="$ORIGINAL" python -B -m unittest discover -s tests -v
python -B -m research.audusd_backtest "$ORIGINAL" --output /tmp/audusd-study
sha256sum -c evidence/audusd-strategy-sha256.txt
```

The next engineering priority is to bind independently verified exporter clock and session evidence to the replay, then validate a provisional MetaQuotes-Demo contract against archived inputs and a new chronological dataset. The three October rules are rejected as specified. No live or demo order was placed.
