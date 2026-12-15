# PREREG C28B: out-of-period check of the C28 near-miss on 1999-2009 daily data (thread C, 2026-12-15; before download)
## Why
C28 USD6_k2.5_H3_follow had V 2018-24 +0.19 R (t 2.2) but Holm 0.20, 4/7 years, and depended on 5 crisis days. The project's FX
data starts in 2010, so 1999-2009 has never been used by any lane: a genuinely separate chronological period (TB-EXEC-006 item 3).
## Frozen rule (no free parameters)
Signal exactly as C28: S = DCPF3M - DTB3 (FRED, already downloaded, sha 565b41ff / 5cadbc73), skip missing days, dS = S - S(5 obs
earlier), z = dS / sd(dS, previous 250 obs, min 120). Signal when z >= 2.5 (long USD) or z <= -2.5 (short USD), dated t,
acted on at business day t+2.
## Prices and execution (daily approximation)
FRED H.10 noon (12:00 ET) buying rates: DEXUSEU, DEXUSUK, DEXUSAL, DEXUSNZ, DEXCAUS, DEXSZUS (download via laptop). Pairs
EURUSD, GBPUSD, AUDUSD, NZDUSD, USDCAD, USDCHF. Entry at the noon rate of t+2, exit at the noon rate 3 business days later
(t+5); time exit only (no intraday data for stops). One position per pair; signals while open are skipped.
R unit = 1.5 x ATR proxy, where ATR proxy = 20-day mean absolute daily change x 1.25 (known at entry). Cost per trade = C10
table spread (TAB) x 1.0 + 2 x 0.3 pip slippage + 1.4 pip commission + 0.5 pip x nights swap; stress x1.5 spread, 0.5 slippage.
Period 1999-01-04..2009-12-31.
## Pass criteria (all needed)
(1) mean net R > 0 base and stress; (2) signal-day-clustered t >= 2.0 (legs summed per signal day); (3) sum after removing
the 5 best signal days > 0; (4) >= 6 of 11 years with positive sum (years with no trades count as not positive).
EURUSD-only is reported as a secondary line (not a separate test). If C28B passes, C28 becomes a crisis-conditional long-term
candidate for the forward shadow tracker, not a challenge strategy (frequency ~6 days/yr).
