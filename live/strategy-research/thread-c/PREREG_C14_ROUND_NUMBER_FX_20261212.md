# C14: FX round-number order clustering (pre-registered 2026-12-12, before any return was computed)
Directive TB-EXEC-002 Search C item "higher-frequency mechanisms supported by an economic explanation". FX only.
Registry check: no lane or prior registry entry (MECHANISMS.csv, all preregs) has tested round-number effects.
Mechanism (Osler 2000, 2003, 2005): take-profit orders cluster AT round numbers, so trends tend to stall/reverse at
them; stop-loss orders cluster just BEYOND round numbers, so a clean cross triggers a cascade that continues.

Levels: big figure (multiples of 100 pips; 1.00 yen for JPY pairs) and half figure (multiples of 50 pips).
Events (15-min BID bars, bar UTC hour 07-18, weekday, not in the first 4 h of the week):
- fade-touch: previous bar close is below level L and this bar's high >= L but close < L (touched, not crossed):
  short at next bar open; mirror image from above (long). Previous 4 bars must not have touched L (first touch).
- follow-cross: previous bar close < L and this bar's close >= L + 3 pips (5 pips for crosses): long at next bar open;
  mirror for downside.
Exit after H = 1 h or 4 h (cap 19:45 UTC). Stop 0.5 x daily ATR20. One position per pair.
Variants: 2 level sets x 2 rules x 2 H x 2 units (FX7, X10) = 16. Holm over 16.
Costs, sizing, D/V split (D 2010-17, V 2018-24), gates and robustness as C10. Also report a cost-sensitivity line
at ~48% of model costs (not a gate).
