# Search B batch 16: FX month-end London 4pm fix flows (pre-registered 2026-12-12, before any result). FX only.
Economic logic: foreign investors rebalance currency hedges at the month-end WM/Reuters 16:00 London fix; when US
equities rose during the month, hedge rebalancing tends to sell USD into the fix, and the move partly reverses after it.
Unit FX7 pooled: EURUSD GBPUSD AUDUSD NZDUSD USDJPY USDCAD USDCHF. Event = last weekday of each month. Fix time =
16:00 Europe/London converted to UTC. Signal known at entry: US500 return from the prior month's last close to the
entry bar (MT5 US500 M15/daily closes). Direction "rebalance" = sell USD if signal > 0, buy USD if < 0; "momentum" =
the opposite. Phase pre: enter w (1 h, 2 h) before the fix, exit at the fix bar open. Phase post: enter 15 min after
the fix, exit w later, direction reversed (fade the pre-fix flow). Filter: none, or |signal| >= 2%. 2 x 2 x 2 x 2 = 16.
Stop 0.5 x daily ATR14. Costs: FX cost model (table spread floor, $7/lot/side, 0.3 pip slip; stress 1.5x spread,
0.5 slip). Sizing $37.50. D = 2012-09..2017, V = 2018-2024 (>= 4 of 7 V years). Selection as batch 8.
