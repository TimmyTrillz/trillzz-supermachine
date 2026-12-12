# Search B batch 20: daily USD pattern around the London 4pm fix (pre-registered 2026-12-12, before any result). FX only.
Source: Krohn, Mueller & Whelan (2024, Journal of Finance), "Foreign exchange fixings and returns around the clock": the USD
tends to appreciate in the hours before major fixes and depreciate after them. Registry check: batch 16 tested only
month-end days with an equity-return signal; batch 17 tested only after the Tokyo fix. The every-day London-fix pattern is
untested. Unit FX7 pooled (USD pairs; EURGBP excluded). Every weekday (no-trade windows respected).
- D1 pre-fix: buy USD w hours before the 16:00 London fix (w 1, 2, 3), exit at the fix.
- D2 post-fix: sell USD at fix + 15 min, exit w hours later (w 1, 2, 3).
- D3 both legs on the same day as one round trip each.
Stops: 0.5 or 1.0 x daily ATR14. 3 legs x 3 x 2 = 18 variants. D 2010-2017, V 2018-2024 (>= 4 of 7).
FX costs and $37.50 sizing as batch 16. A stress run and a one-bar-late run for any survivor.
Expected: academic effect is a few basis points, close to retail round-trip cost (~2.5 bp), so a pass is unlikely; the test
measures the gross edge directly.
