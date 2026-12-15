# PREREG C27: Fed vs ECB weekly balance-sheet growth -> EURUSD (thread C, 2026-12-15; written BEFORE the data was downloaded)
## Mechanism (register: new X31, central-bank balance-sheet quantity; distinct from rate levels/changes X03/X18)
Portfolio-balance channel: the currency of the central bank expanding its balance sheet faster weakens (more of its money
and fewer of its bonds held privately). Counter-reading: programmes are pre-announced, so weekly balance-sheet prints are
priced and any effect reverses. Prior is weak; tested because the data is official, free and point-in-time.
## Data
- Fed H.4.1 total assets (FRED WALCL, Wednesday level, released Thursday 16:30 ET) and ECB weekly financial statement total
  assets (ECB data portal ILM, Friday level, released the following Tuesday 15:00 CET). Downloaded via the laptop to
  data/cb_balance_20261215 (SOURCES.txt with SHA256), copied to thread-c/data/cbbs. Values to 2024-12-31 only.
- Prices: EURUSD M15 via c10.prep (2010-2024). Single pair only (BoJ/other weekly series not used).
## Signal (weekly, built on the Monday after both prints are public)
For Monday m: F = latest Fed print with Thursday release <= m - 4 days; E = latest ECB print with Tuesday release <= m - 6 days.
g_X(N) = log change of total assets over N weeks (Fed 52-week history, ECB same). D_N = g_ECB(N) - g_FED(N).
z = (D_N - mean)/sd over the previous 104 weeks (min 52). Positive z = ECB expanding faster = euro expected weaker.
## Timing and engine
Entry 07:00 UTC Monday m; exit 19:45 UTC Friday of the same week (H1) or the next week (H2); stop 1.5 x ATR20; c18.leg costs
and swap; $37.50 cap. One position at a time.
## Variants (16, Holm over 16)
N {4, 13 weeks} x k {0, 1} x H {1, 2} x direction {portfolio-balance: z>0 -> short EURUSD; reverse: opposite}.
## Split and gates
c10.stats: D < 2018-01-01, V 2018-2024; G1-G4 as C25. No changes after the data is seen.
