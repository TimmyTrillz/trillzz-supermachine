# PREREG C25: Japan MOF weekly portfolio flows -> JPY (thread C, 2026-12-15; written BEFORE the flow data was downloaded or seen)
## Mechanism (register: new X29, official cross-border portfolio flow data; not in the old registry)
Japanese residents' net purchases of foreign securities are yen sales (partly hedged); non-residents' purchases of Japanese
securities are yen purchases. Two economic readings: (follow) flow pressure is persistent (pension/lifer allocation programmes,
toshin), so a large net outflow week predicts more yen selling; (fade) the price impact of the flow is temporary and reverses.
The data is official, free and point-in-time (MOF publishes every Thursday 08:50 JST for the week ending the previous Saturday).
## Data
- MOF "International Transactions in Securities (weekly, designated major investors)", downloaded via the laptop to
  data/flows_20261215 (SOURCES.txt with SHA256), copied to thread-c/data/flows. Use only weeks ending 2010-01-02..2024-12-28.
- Prices: MT5 M15 BID + spread via c10.prep (USDJPY 2012-2024, EURJPY/GBPJPY/AUDJPY 2010-2024).
## Signal
S_w = (residents' net purchases of foreign equity + foreign long-term debt) - (non-residents' net purchases of Japanese
equity + Japanese long-term debt), JPY bn, week w. Short-term debt excluded (money-market noise). If the file only reports
some of these lines, use those present and state it in the result. z_w = (S_w - mean) / sd over the previous 52 weeks
(min 26). Positive z = net yen-selling flow.
## Timing (point-in-time, conservative)
Week w ends Saturday d. Release Thursday d+5 (holiday delays possible), so entry at the 07:00 UTC bar open of Monday d+9.
Exit at 19:45 UTC Friday of the same week (H1) or of the following week (H2). Stop 1.5 x ATR20 (daily, known at entry),
c18.leg engine: base/stress spread, commission $7/side, slippage, 0.5 pip/night swap (x3 Wed). $37.50 risk cap.
One position per pair; a week is skipped for a pair still holding an H2 trade.
## Variants (16, Holm over all 16)
unit {USDJPY, JPY4 = USDJPY EURJPY GBPJPY AUDJPY (all long XXXJPY = short yen)} x k {0 (trade sign of z every week), 1 (|z|>=1)}
x H {1 week, 2 weeks} x direction {follow: z>0 -> long XXXJPY; fade: opposite}.
## Split and gates (C10 template, c10.stats)
D = entries < 2018-01-01, V = 2018-2024. Pass needs G1 V mean > 0 base and stress with Holm p <= 0.05 (month-clustered t),
G2 random-sign twin p <= 0.05, G3 >= 5/7 V years positive, G4 D mean > 0. Then G5 challenge sim (A's V4).
Expected frequency: k0 ~50/yr (USDJPY) or ~200 legs/yr (JPY4). No parameter changes after the data is seen; data defects
found later are fixed only by amendment, with the original run kept.
