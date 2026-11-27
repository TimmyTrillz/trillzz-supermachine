# S&P whole-session quote coverage recovery

Preserve every fixed start and the original results. For each held-out cash date, use the full HistData session if it cleared the coverage check. Use the full alternate MetaQuotes-Demo session only where the HistData session failed coverage and the alternate clears it. No cross-source bars within a session. Where neither source clears coverage, leave the date unverified and retain only the primary feed's modeled fill, if present, for a diagnostic. Source choice depends solely on the coverage census. The two single-source results remain visible. The recovered tape cannot verify FundedNext's own quote history.

The first recovery left 10 and 15 June 2021 unverified. Use the publicly mirrored Dukascopy US500 June 2021 bid/ask archive as a third source only for those two entire sessions. Those dates are after the baseline fixed account's expiry. Apply the same quality checks and unchanged execution model. [Dataset and UTC specification](https://huggingface.co/datasets/CarlosSilva1/us500-ticks)

Apply the same two-source coverage priority to the 2025 and 2026 fixed recent diagnostic windows. Their prior price history overlap still applies.
