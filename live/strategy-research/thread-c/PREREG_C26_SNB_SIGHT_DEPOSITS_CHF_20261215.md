# PREREG C26: SNB weekly sight deposits (intervention proxy) -> CHF (thread C, 2026-12-15; written BEFORE the data was downloaded or seen)
## Mechanism (register: new X30, central-bank intervention data; not in the old registry)
A rise in total sight deposits at the SNB mostly reflects the SNB buying foreign currency (creating francs). Readings:
(follow) the SNB keeps leaning against franc strength once it starts, so a big rise predicts a weaker franc next week(s);
(fade) intervention reveals strong safe-haven inflows that persist beyond the SNB's lean, so the franc keeps strengthening.
Free, official and point-in-time: the SNB publishes the weekly figures on Mondays for the previous week.
## Data
- SNB data portal weekly sight deposits (total), downloaded via the laptop to data/flows_20261215 (SOURCES.txt, SHA256),
  copied to thread-c/data/flows. Use only weeks to 2024-12-31. If only a domestic-banks series exists, use it and say so.
- Prices: MT5 M15 via c10.prep (USDCHF 2012-2024, EURCHF 2010-2024).
## Signal
dSD_w = total sight deposits week w minus week w-1 (CHF m). z_w = (dSD_w - mean)/sd over the previous 52 weeks (min 26).
Excluded: signal weeks between 2011-09-06 and 2015-01-23 (EURCHF 1.20 floor and its removal).
## Timing
Publication Monday; entry at the 07:00 UTC bar open of the Tuesday after publication. Exit 19:45 UTC Friday of the same week
(H1) or of the following week (H2). Stop 1.5 x ATR20, c18.leg engine (same costs and swap as C18/C25), $37.50 cap.
## Variants (16, Holm over all 16)
unit {EURCHF, CHF2 = EURCHF + USDCHF} x k {0, 1} x H {1, 2 weeks} x direction {follow: z>0 -> long XXXCHF; fade: opposite}.
## Split and gates
Same as C25 (D < 2018, V 2018-2024, G1-G4 then G5). If D has < 20 trades because the series starts late, the variant is
reported as UNDERPOWERED in D and cannot pass. No changes after the data is seen.
