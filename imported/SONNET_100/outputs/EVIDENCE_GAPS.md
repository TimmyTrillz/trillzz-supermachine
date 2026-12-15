# Evidence gaps

## Data that is missing (ideas S090-S100 BLOCKED)
- Historical policy rates / funding / swap points -> carry (S090, S097) blocked.
- Point-in-time economic calendar with consensus -> NFP/CPI/central-bank reaction (S091-S093) blocked; only a crude clock-based "10:00 NY hour" proxy (S050) is possible and is labelled as a proxy.
- Order flow, options, COT positioning, commodity prices, news text (S094-S096, S098, S100) blocked.
- Bid+Ask ticks (S099) blocked. Data are M15 BID only; spread_points are 17-56% zero and unreliable, so spreads are modelled.
- No JPY/CHF/CAD pairs, so cross-sectional work uses only 4 USD pairs (EUR, GBP, AUD, NZD vs USD): a tiny cross-section.
- Only ~2.2 years of history, so long-horizon momentum cannot be tested with credible sample size.

## Source gaps
- R02 (Moskowitz et al.), R04 (Bailey et al.), R12 (BIS) were NOT re-read: publisher/SSRN returned 403/redirect. Claims are from the seed list only.
- Strategies S006 (AUD/NZD lead-lag), S009 (range exhaustion), S010 (Monday gap) have NO peer-reviewed source found; they are labelled hypotheses.
- No source was found that supports edge in retail-cost M15 spot FX specifically; literature is largely institutional / futures / equities.

## Timezone gap
Broker timezone is unverified. Evidence: no Sunday bars; Friday last bar 23:45; weekend gap = 193 bars; peak tick-volume hours are 15-17 in BOTH winter and summer. Constant peak hour across seasons implies the server clock shifts with US DST (NY-close-aligned, e.g. GMT+2/+3). Under that assumption London open ~ broker 09:00 and London 4pm fix ~ broker 18:00 (except the few weeks where US and UK DST differ, when the offset is 1h off). Strategies that depend on these hours are flagged as timestamp-sensitive.
