# C11: intraday equity-to-FX transmission (pre-registered 2026-12-12, before any return was computed)
Directive TB-EXEC-002 Search C item "cross-market information transmission". FX trades only (indices are signals, not traded).
Registry check: C9 (daily VIX -> next-day FX) and C6/M80 (prior US500 day -> AUDJPY) were daily and found the link
contemporaneous at daily scale. No lane has tested a 15-60 minute lag. B ML batch 4 used a USD basket, not equity indices.

Logic: equity index futures/CFDs are the deepest risk-sentiment market and are documented to lead FX by minutes
(price discovery in the more liquid market; slow-moving FX hedgers and risk-parity flows). If the lag extends past one
15-minute bar, risk-sensitive pairs should follow a sharp equity move, especially when they have not yet moved.

Data: MetaQuotes-Demo M15 BID. Leaders US500, DE40 (true M15 only from 2018: data warning). Followers RISK6 = AUDUSD,
NZDUSD, USDJPY, AUDJPY, CADJPY, EURJPY, each traded long on a risk-on (equity up) signal and short on risk-off. UTC by
EU DST rule. D = 2018-2020, V = 2021-2024. 2025+ sealed.

Signal: leader return over window W (W = 15 min = 1 bar, or 60 min = 4 bars) ending at bar s, divided by the rolling
std of W-returns over the prior 20 days (z). Event if |z| >= k (k 2, 3) and bar s ends between 07:15 and 19:00 UTC,
weekday, not in the first 4 h of the week. Condition: all; or "lagging" = the follower's own z over the same window,
signed in the equity direction, is < 0.5 (it has not followed yet). Entry: follower's next bar open (time = end of
bar s). Exit after H = 1 h or 4 h, no later than 19:45 UTC. Stop 0.5 x daily ATR20. One open position per pair.
Variants: 2 leaders x 2 W x 2 k x 2 condition x 2 H = 32, pooled over RISK6. Holm over 32.

Costs/sizing/gates exactly as C10 (spread max(bar, table; crosses 2.0), $7/lot/side, 0.3 pip slip, stop slip 1 pip;
stress 1.5x spread, 0.5 slip, 2 pip stop slip; $37.50 risk, skip unsizable). G1-G5 as C10 except G3 = >= 3 of 4 V
years positive. Robustness for any survivor: one-bar-later entry, drop top 5%, drop best pair, drop 2022.
Reporting: TB-EXEC-002 mandatory table, unsupported = unknown.
