# Search B batch 18: FX on thin-liquidity holidays (pre-registered 2026-12-12, before any result). FX only.
Registry check: no prior FX holiday-liquidity test (Search A/B/C registers, prior >140-idea register searched for
"holiday"). Distinct from Search C's liquidity-shock and Asia-session work: the trigger is a calendar liquidity gap
(US or UK banks closed while FX trades), not a price shock.
Logic: with one of the two biggest FX centres shut, order flow is thin; London-morning moves should overshoot and revert.
Days: US federal holidays (python `holidays` US), UK (England) bank holidays, either; weekdays with FX data only.
Rule: at 12:00 UTC, if the move since 07:00 UTC is >= k x daily ATR14 (k 0.25, 0.5), fade it; stop 0.5 ATR; exit at
16:00 UTC or 19:45 UTC. Unit FX8 pooled. 3 day-sets x 2 x 2 = 12 variants. Control (reported, not selectable): the
same rule on all other weekdays. D 2010-2017, V 2018-2024 (>= 4 of 7). FX costs and $37.50 sizing as batch 16.
