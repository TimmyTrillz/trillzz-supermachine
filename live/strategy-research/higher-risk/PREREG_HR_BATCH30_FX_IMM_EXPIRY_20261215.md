# Search B batch 30: CME FX futures quarterly final settlement (IMM) flow (pre-registered 2026-12-15, before running)
Overlap: London 4pm fix (B16, B20, C13), Tokyo fix (B17, X15/C24), NY 10:00 liquidity (S18) are different fixes; CME
quarterly expiry has never been tested. Rationale: expiring futures positions are closed or rolled into the 9:16 a.m.
Chicago final settlement on the last trading day, which can push price into the settlement and release afterwards.
Events (point-in-time, CME rule): last trading day = 2 business days (Mon-Fri, US holidays ignored) before the third
Wednesday of Mar, Jun, Sep, Dec; 2010-2024 = 60 events. Settlement time 09:16 America/Chicago -> UTC.
Pairs: EURUSD, GBPUSD, USDJPY, AUDUSD, USDCAD, USDCHF (the 6 large CME contracts).
Signal m = pair price at the 09:15 Chicago M15 bar open minus price 60 min earlier. Trade only if |m| >= 0.10 x daily ATR14.
Two variants, both reported: (R) fade m, (F) follow m. Entry at the first M15 bar open at or after 09:30 Chicago;
exit 2 h later (capped 19:45 UTC); stop 0.5 x ATR14. One position per pair. Pooled over 6 pairs.
Gates (small-sample confirmatory form): pooled 2010-2024 mean net R > 0 at fx_costs v3 base AND stress, t >= 2.0, the
other direction is not also positive at base (mirror check), >= 60% of years positive; D 2010-17 and V 2018-24 both > 0.
Expect ~0-360 trades. Abandon the mechanism if it fails; no parameter changes.
