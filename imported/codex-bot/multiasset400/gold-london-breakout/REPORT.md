# London gold breakout screen

Both $400 validation windows stayed sealed. The fresh 2019 gold result failed both the cost and inactivity screens. The 2020 result was positive on the available tape. No further filler testing followed this screen.

Gold used the 01:00–07:00 London range and could enter on its first qualified morning breakout, with a hard noon London exit. I joined the two sides of the archive's fixed-EST midnight before scoring and verified every actual gold exit preceded the Nasdaq cash open. Nasdaq fills came from the saved, unchanged router. [Frozen protocol](PROTOCOL.md)

| Gold window | Gold-only fills at per-side fee | Gold net per side / opening fee | Shared net per side / opening fee | Shared gap per side / opening fee |
|---|---:|---:|---:|---:|
| 2016 Q4, original gap audit | 5 | −$11.34 / −$8.72 | +$133.07 / +$135.69 | 27 / 27 days |
| 2019 Q4, fresh | 11 | −$299.35 / −$298.25 | −$299.20 / −$299.64 | 57 / 55 days |
| 2020 Q4, fresh | 9 | +$88.47 / +$89.41 | +$375.78 / +$376.71 | 21 / 21 days |

The December 8, 2016 fill was a genuine breakout and split the original 31-day gap into 27 and 4 days. It lost $38.99 at the per-side fee. The December 14, 2020 fill made $80.55 and split the 38-day reference gap. The archived Nasdaq route was missing for its final 21 sessions, so the 2020 combined result is a partial-tape diagnostic. At the 0.10 minimum, that 0.09-lot gap fill was skipped and the 38-day gap returned.

In 2019 there were 22 reconstructible gold executions, with eleven sized fills on the isolated account at either fee. The combined account repeatedly sized below minimum as it approached its internal floor. Ten sessions had incomplete overnight bars, including October 1. Each of 2016 and 2020 had one incomplete range. All numbers are full-window diagnostics at the primary 0.01 minimum, including any outcomes after the inactivity deadline. Four existing replay regression tests passed. [Per-side fee](https://fundednext.com/general-rules/cfds/symbols-and-conditions) · [Opening fee formula](https://help.fundednext.com/en/articles/10701368-what-are-the-commission-charges-for-stellar-challenges-and-fundednext-accounts)
