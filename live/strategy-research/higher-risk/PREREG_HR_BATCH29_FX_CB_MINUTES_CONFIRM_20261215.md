# Search B batch 29: independent check of lead B-NM8 on central-bank MINUTES releases (pre-registered 2026-12-15, before running)
B28 lead (not validated): following the move over a non-US bank's statement + press-conference window paid in 2010-17
(D t 2.4) and +0.08..0.11 R in 2018-24 for q 0.15. If the mechanism (slow absorption of soft central-bank information) is
real, it should also show after minutes releases, which are separate events never used in B28. Rule FROZEN from B28, no
new parameters: follow, q = 0.15, window 90 min from release, entry at the first M15 bar at window end, exit H hours later
(H 2 and 6, both reported, 2 variants), capped at 19:45 UTC, stop 0.5 x daily ATR14, one position per pair.
Events (dates derived point-in-time from published conventions, no price used):
- RBA minutes: the Tuesday two weeks after each scheduled 2010-2024 meeting in cb_meeting_dates.csv, 11:30 Sydney; AUDUSD.
  (2024 meetings followed by minutes 2 weeks later too.)
- BoE MPC minutes: the Wednesday two weeks after each meeting, 09:30 London, for meetings up to 2015-07-09 (from August 2015
  minutes are released with the decision, so already inside B28); GBPUSD.
Caveat stated in advance: derived dates can be wrong around holidays; a release date that falls on a bank holiday is kept as
derived (no correction after seeing prices).
Pooled over both banks. Pass = mean net R > 0 at fx_costs v3 base AND stress over 2010-2024 pooled, t >= 2.0 (one test,
both H reported; H6 is primary as in B28), and >= 60% of years positive. This is a confirmation of a mechanism, not a
deployment qualification: a pass upgrades B-NM8 to "two independent event sets agree"; it still needs forward evidence.
