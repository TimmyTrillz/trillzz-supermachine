# Strategy hunt H1: 12 flow/event strategies, gold + FX, one batch (M68-M79)

Date 2026-11-27 · model claude-opus-5-5 · sealed in `HUNT_H1_SEAL_SHA256.txt` before any number is computed.

**Owner, in chat (verbatim):** "Yes, start the hunt ... Design 20-40 strategies from first principles (each with a
named reason someone is forced to trade or a known premium) for XAUUSD and the 7 USD FX pairs, aiming for ~15-30
trades/month, using FundedNext costs from trillzz-costs (gold $0.35/oz decides; FX ~2.15 pips). Skip anything closed
in the registry or in OPUS 1's lane. Write all rules into ONE preregistration with a Bonferroni bar across the whole
batch, seal it, train on 2010-2017, run survivors ONCE on 2018-2024 with random twins, and score each survivor on $5k
Stellar Lite pass odds at 1% risk vs luck. Don't ask me anything until it's done. Only show me strategies that pass
every rule; log the rest."

## Why 12, not 20-40
- After removing the following, 12 distinct flow/event mechanisms remain in True Opus's lane on data we own:
  - every DO_NOT_RETEST mechanism in FX: M02 intraday momentum, M04/M05 fixes, M07, M08, M10, M25, M26, M27-M28,
    M41, M44 and others;
  - closed gold tests: M63 PM-fix reversal, M64 Asian drift, M66 breakout;
  - OPUS 1's lane: carry, value, momentum and trend at weekly-to-monthly horizons;
  - ideas that fail counting outright: rare events, last-hour windows, holds under about 2 hours.
- Padding with parameter variants would only raise the Bonferroni bar for the real ones, so it is not done.

## Data and samples
- **Prices:** MT5 MetaQuotes-Demo M15 bid bars, `external_data/mt5_demo/hist/`: XAUUSD, EURUSD, GBPUSD, AUDUSD,
  NZDUSD, USDJPY, USDCHF, USDCAD (2010-2024), US500 (from 2012-08). Any 2025+ row makes the script refuse.
- **Samples:** training 2010-01-01 to 2017-12-31 (US500-based strategies from 2012-09); validation 2018-01-01 to
  2024-12-31, run once, survivors only.
- **Clock disclosure:**
  - Server time is verified as London + 2h only from 2015.
  - The owner asked for 2010-2017 training, so time-of-day rules use the same server times in 2010-2014. A wrong
    pre-2015 clock would blur intraday strategies in training. It cannot create a false edge, only hide one.
  - Validation 2018-2024 is entirely on the verified clock.
- **Prices used:**
  - "price at T" = open of the M15 bar stamped T (server time);
  - "close of day d" = close of the last M15 bar of server date d;
  - `ret_d` = close(d) / close(previous available day) - 1.
  - A trade is skipped if any required bar is missing.

## Costs (decide), from trillzz-costs FundedNext view
- **Gold:** $0.35 per oz round trip.
- **FX, 0.01 lot:**
  - (0.35 pip raw spread + 0.40 pip slippage) x pip value + $0.14 commission;
  - pip value $0.10 for XXXUSD, 10/USDJPY, 0.1/USDCHF, 0.1/USDCAD in USD.
- **Swaps:** none. Every trade opens and closes on the same server day.
- **Information only:** gold $0.69/oz; FX C14 (E-table spread + 0.6 + 1.4 pips).

## Units
- **Size:** gold 1 oz per trade; FX 0.01 lot per leg.
- **P&L (USD):**
  - XXXUSD: 1000 x dir x (exit - entry);
  - USDXXX: 1000 x dir x (exit - entry) / exit;
  - gold: dir x (exit - entry).
- One "trade" = one strategy on one day (its legs summed).

## The 12 strategies (direction fixed from the stated reason)

| ID | Name | Signal | Trade (same day unless "next") | Reason (who is forced) | Nearest registry item |
|---|---|---|---|---|---|
| M68 | G-LDN-OPEN | sign(XAU 10:00 -> 11:00) | XAU 11:00 -> 15:00, same sign | London OTC bullion desks open; large physical orders are worked in slices through the morning | M02/M07 closed for FX; gold untested |
| M69 | G-COMEX-OPEN | sign(XAU 15:30 -> 16:00) | XAU 16:00 -> 18:00, same sign | COMEX open + 8:30 ET US data; slower real-money and ETF desks follow the first move | M02 family; gold untested |
| M70 | G-NY-FOLLOWS-LDN | sign(XAU 10:00 -> 15:30) | XAU 15:30 -> 22:45, same sign | US ETFs and CTAs execute into the European move with a lag | M44 closed for FX; gold untested |
| M71 | G-SETTLE-REV | sign(XAU 19:00 -> 20:30) | XAU 20:30 -> 22:45, **opposite** | Hedgers push price into the COMEX settlement (13:30 ET); the pressure ends after it | none |
| M72 | G-USD-LINK | sign(EURUSD 10:00 -> 15:30) | XAU 15:30 -> 22:45, same sign (weaker USD, gold up) | Metal desks reprice to the dollar's European-session move with a lag | M14-type (contested) |
| M73 | G-AM-TO-PM | sign(XAU 10:00 -> 12:30) | XAU 12:30 -> 17:00, same sign | Bullion banks work fix orders between the 10:30 AM and 15:00 PM London auctions | M63 family (PM-fix reversal closed; this is the inter-fix continuation, a different window and sign) |
| M74 | G-DAILY-REV | sign(XAU ret_d) | next day XAU 01:00 -> 22:45, **opposite** | Price-sensitive physical buyers buy dips and sell rallies | M25/M26 closed for FX; gold untested |
| M75 | G-DOLLAR-LAG | sign(EURUSD ret_d) | next day XAU 01:00 -> 22:45, same sign | Asian physical buyers react to the prior US session's dollar move | M14-type (contested) |
| M76 | G-RISKOFF-LAG | sign(US500 ret_d) | next day XAU 01:00 -> 22:45, **opposite** | Safe-haven allocation decisions are made after the equity close | M23 open; gold untested |
| M77 | F-GOLD-AUDNZD-INTRA | sign(XAU 10:00 -> 15:30) | AUDUSD and NZDUSD 15:30 -> 22:45, same sign | Gold is a major Australian export; FX desks reprice commodity currencies to metals with a lag | M22 terms-of-trade (weekly oil and copper closed); gold to AUD/NZD intraday untested |
| M78 | F-GOLD-AUDNZD-DAILY | sign(XAU ret_d) | next day AUDUSD and NZDUSD 01:00 -> 22:45, same sign | Same, daily lag | same |
| M79 | F-EQUITY-RISKFX | sign(US500 ret_d) | next day AUDUSD +, NZDUSD +, USDJPY +, USDCHF + times that sign, 01:00 -> 22:45 | Risk-on/off reallocation into commodity and safe-haven currencies happens after the US close | M23 open (inconclusive); M60 closed (events only) |

A zero signal means no trade.

## Batch test

**Training (2010-2017), per strategy:**
- gross per trade `g`;
- twin z = sum(g) / sqrt(sum(g^2)): the analytic random-direction test, since same-day trades have symmetric costs;
- net after decision costs.

**SURVIVES training if both hold:**
- z >= **2.638**: Bonferroni, one-sided alpha 0.05/12;
- net after costs > 0.

**Validation, once, 2018-2024, survivors only. WIN only if ALL hold:**
- **V1:** net after decision costs > 0.
- **V2:** twin z >= 1.645 (one-sided p <= 0.05). A 1,000-flip Monte Carlo with seed 20261127 is reported as a check.
- **V3:** at least 4 of 7 calendar years net positive.
- **V4:** $5k Stellar Lite 2-step pass odds within 6 months at **1% risk**, using trillzz-challenge-math (+8%, then
  +4%, 4% daily, 8% max static), must be **>= 2x the luck baseline** at the same trades/month.
  - The strategy's figure uses the validation annual Sharpe: mean/sd of per-trade net x sqrt(trades per year).
  - The luck figure uses Sharpe 0.

**Reported for everything, logged:**
- per-strategy training stats; validation stats for survivors;
- sensitivity at sealed costs;
- trades per month.

**Only WINs are presented to the owner as strategies.** Thresholds are not changed after any number is seen.
