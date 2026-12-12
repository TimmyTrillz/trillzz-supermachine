# C18: FX interest-rate-change momentum, multi-day (pre-registered 2026-12-12, before any return was computed)
Owner card 13:41: "Stay FX, move to multi-day ideas". Registry check: lane A batch 10/11 (carry = rate LEVEL differential,
monthly) and batch 17 (weekly XS carry, 12-1 momentum, value; all gross ~0) are the nearest. Not tested anywhere: the
CHANGE in short rates. Logic: central banks move in persistent cycles; markets under-react to the direction of policy
(gradual repricing of the expected path), so currencies whose short rates have been rising appreciate over the next
weeks regardless of the rate level (monetary-policy momentum).

Data: FRED/OECD monthly 3-month interbank (IR3TIB01) and call/overnight (IRSTCI01) rates for USD EUR GBP JPY AUD NZD CAD
CHF (data/fred_rates, 2009-2024), used with a 2-month publication lag (month m uses data through m-2). FX: 17 pairs M15 BID.
Signal for currency c in month m: dr = rate[m-2] - rate[m-2-W], W = 3 or 6 months. Rank 8 currencies.
Portfolio: long the top n, short the bottom n (n 1 or 2); legs = every available pair among the 17 that has one long
and one short currency, traded in the matching direction. Entry Monday 07:00 UTC; exit Friday 19:45 UTC of the same week
(H1) or the next week (H2, rebalanced every 2 weeks). Stop 1.5 x daily ATR20 per leg. Holiday-missing bars: skip that leg.
Variants: 2 series x 2 W x 2 n x 2 H = 16, plus the reversal arm of each as a control = 32. Holm over 32.
Costs as C10 plus 0.5 pip per night (3 on Wednesday rolls); stress x1.5. $37.50 risk per leg, skip unsizable.
D 2010-2017 (signals need 2009 data), V 2018-2024, 2025+ sealed. Gates as C10. A survivor must also beat the same
portfolio built on rate LEVELS (carry) by month-clustered t >= 2.
