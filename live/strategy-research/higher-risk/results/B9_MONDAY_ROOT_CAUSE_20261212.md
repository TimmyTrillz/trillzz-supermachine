# Root cause: stock Mondays and post-holiday opens were dropped (Search B, 2026-12-12)

## What happened
- `families2.Ctx.ok_week()` implements the FX rule "no entries in the first 4 h of the trading week". It finds the week open
  as any bar that comes more than 24 h after the previous bar.
- `families3.ICtx` (cash-session contexts) inherits it and filters every session's open bar with it
  (`self.f = self.f[self.ok_week(self.f.io.values)]`).
- FX trades from Sunday evening, so only Sunday bars were affected there. Stock data has no weekend session, so every
  Monday cash open comes more than 24 h after Friday's close, and so does every open after an exchange holiday. All of
  those days were removed from the stock day frame before any rule ran.
- Index contexts (US500/US30/DE40) were not affected: their Monday cash opens are more than 4 h after the Sunday open.
- How it was found: Thread C re-implemented the batch-9 rule from the prereg text alone. It had 103 extra trades, all on
  Mondays or post-holiday days. On the 364 trades the two versions share, results matched (R correlation 0.92).
- Fix: `gc9.SCtx.ok_week` returns True for stocks (prereg 9 Amendment 3, hashed 12:50 UTC, before any V1 data).

## Size (US13, 2015-2024)
- Session days: 28,645 with the fix, 22,462 before it.
- Dropped: 6,183 days (21.6%). Of those, 5,311 were Mondays and 872 were other post-holiday days.
- Per-symbol counts: B9_MONDAY_RCA_DAYS.csv.

## Effect on the gap-continuation rule (US13, base costs; per variant in B9_MONDAY_RCA_US13.csv)
| Variant | n before / after | Mean R before -> after | Monday trades: n, mean R | Cost per trade, Mon / rest (R) |
|---|---|---|---|---|
| g1.0 R30 close | 365 -> 435 | +0.094 -> +0.078 | 70, -0.007 | 0.042 / 0.033 |
| g1.0 R15 2-day | 409 -> 504 | +0.186 -> +0.030 | 89, -0.537 | 0.045 / 0.038 |
| g0.75 R15 close | 800 -> 991 | +0.036 -> +0.018 | 191, -0.057 | 0.045 / 0.045 |

- Monday 2-day holds lose -0.34 to -0.73 R; 70% of them are stopped, often at Tuesday's open gap.
- By weekday, the same-day version runs negative on Monday and Tuesday and positive Wednesday to Friday. This was
  observed, not selected; it is not used as a filter.
- After the fix (US13, g1.0 R30 close): stress costs +0.02 R, realistic open costs +0.006 R, one bar late +0.054 R,
  dropping the top 5% of trades negative.

## Every experiment affected
All Search B runs that used ICtx on stocks:
- B6 (US13 I2-I5), B8 (US13 J1-J4), B10 (K1/K2 US13), B11 K3, B13 (US13 E1-E3), B15 (US13 calendar), and the batch-9
  selection set and ML features (batch 14, refit after the fix).
- B12 stock pairs, through its own week-open term in pairs12.build().
Thread C reran all of them with the fix (thread-c/results/B_RERUN_MONDAY_FIX_RESULT_20261212.md). Nothing validates,
and no verdict changes. The best is B8 J3 g1.0 R30 2R: D +0.104 R, V +0.112 R, which fails BH.
Not affected: FX, metals and index batches (B1-B5, B7, B16, B17), and Search A's daily engine (separate code). Search A
has its own audit task for this.
