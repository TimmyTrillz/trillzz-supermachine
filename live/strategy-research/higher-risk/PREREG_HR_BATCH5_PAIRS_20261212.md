# Pre-registration: higher-risk branch, batch 5 — pairs / relative value — 2026-12-12 (before any batch-5 result)
Inherits costs per leg, B = $50 sizing, fill bans (no entries/exits in the first 4 h of the week or 20:00-01:00 UTC;
holding through rollover allowed, swaps charged per leg) and selection rules from earlier HR preregs.

Pairs (leg A long when the spread is low): AUDUSD/NZDUSD, EURUSD/GBPUSD, EURUSD/USDCHF (B leg inverted: spread uses
-log USDCHF), AUDUSD/USDCAD (inverted), XAUUSD/XAGUSD, US500/US30, US500/DE40.
Spread s = log(A) - beta x log(B'), beta = rolling OLS over the lookback, both estimated on hourly closes known at
the decision time. z = (s - rolling mean)/rolling sd over the lookback L in {5, 20} trading days (120 / 480 hourly
bars). Decisions at full hours 02:00-18:00 UTC, Mon-Fri. Entry when |z| >= z0, z0 in {2.0, 2.5, 3.0}: short the
spread if z > 0 (short A, long B'), long if z < 0. Exit when z crosses back through {0, 0.5 x sign}, checked hourly
during allowed hours, or after max hold {1, 5} trading days (exit at the first allowed hour), or stop when |z| >=
z0 + 1.5 (checked hourly). One open position per pair-variant.
Legs are dollar-neutral at entry: leg B units = round(notional A per 0.01 lot / notional B per 0.01 lot x beta) per
leg-A unit (min 1). Costs: each leg's full round-trip cost and swaps under the existing per-symbol model. Risk per
pair-unit = (stop z - entry z) x spread sd in $ + both legs' costs; units = floor($50 / risk).
Periods: FX and metals D = 2015-2017, V = 2018-2024; index pairs D = 2018-2020, V = 2021-2024.
Variants: 7 pairs x 2 x 3 x 2 x 2 = 168. Selection as parent (BH q 0.10 over batch-5 D-passers). Branch total 4,420.
