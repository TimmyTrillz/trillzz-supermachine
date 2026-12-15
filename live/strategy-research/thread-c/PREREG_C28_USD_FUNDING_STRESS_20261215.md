# PREREG C28: USD funding-stress shocks -> USD (old registry M31, BLOCKED for missing data; thread C, 2026-12-15, written BEFORE download)
## Mechanism
When short-term USD funding gets scarce (banks pay more for unsecured term USD), non-US banks and corporates scramble for
dollars (FX swaps / spot), pushing the USD up; the pressure persists for days while stress lasts (2011 euro crisis, 2020 March,
2022-23). Readings: follow (USD up after a funding-stress jump) or fade (relief reversal once central-bank swap lines act).
Distinct from rate levels/changes (X03/X18): this is a credit/liquidity SPREAD, not a policy-rate path.
## Data (free, official, daily)
FRED via the laptop: DCPF3M (3-month AA financial commercial paper), DTB3 (3-month T-bill), DFF (effective fed funds).
Saved to data/usd_funding_20261215 (SOURCES.txt, SHA256) -> thread-c/data/usdfund. Values to 2024-12-31.
Spread S_t = DCPF3M_t - DTB3_t (primary). If DCPF3M is missing on a day, the day is skipped (no fill).
Point-in-time: the value dated t is treated as known only at the 07:00 UTC open of business day t+2 (CP and H.15 publish
the next business day).
## Signal
dS_t = S_t - S_{t-5 obs}; z_t = dS_t / sd(dS over the previous 250 obs, min 120), mean not removed. Trade when z >= k
(stress rising) or z <= -k (stress easing), on the entry day t+2 at 07:00 UTC.
## Trades
Unit EURUSD (one pair) or USD6 = EURUSD GBPUSD AUDUSD NZDUSD USDCAD USDCHF (USDJPY excluded: yen is itself a funding/haven
currency). follow: z >= k -> long USD in every pair of the unit; z <= -k -> short USD. fade: opposite.
Exit at the 19:45 UTC bar open after H business days (H1: same day 19:45; H3: 19:45 two business days later). Stop 1.5 x
ATR20; c18.leg costs + swap; $37.50 cap; one position per pair (signals while open are skipped).
## Variants (16, Holm over 16)
unit {EURUSD, USD6} x k {1.5, 2.5} x H {1, 3} x direction {follow, fade}.
## Split and gates
c10.stats: D < 2018-01-01 (2010-2017), V 2018-2024; G1-G4 as C25. Frequency check: k1.5 expected ~20-40 signal days/yr.
No changes after the data is seen.
