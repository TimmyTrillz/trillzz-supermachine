# M60-PANIC: buy yen against risky currencies after a stock-market panic (gate + replay rules, power-first)

Date: 2026-11-27. Model: claude-opus-5-5. Sealed in `M60_PANIC_SEAL_SHA256.txt` before any number is computed from
these data.

**Owner, in chat (verbatim):** "I approve downloading the free FRED series VIXCLS (daily VIX, 1990-2024 only; do not
open 2025+). Use the trillzz-gate skill on registry mechanism M60 ... train 1990-2009 and validate once on
2010-2024 ... ASK before running any backtest."

## Registry
- **M60**, "Safe-haven (JPY/CHF) appreciation vs commodity currencies (AUD/NZD/CAD) after equity stress", family F12.
  Status BLOCKED_DATA (TOP-X3E): never executed. The missing data was a long equity-stress series. VIXCLS supplies it.
- Same family, different mechanisms:
  - **M23** (risk-off shock, USD up vs AUD): OPEN, inconclusive, small samples. This test does not reuse its rules
    or its USD leg.
  - **M24** (variance-risk-premium carry signal): CLOSED. M60 is a discrete stress *event*, not a continuous premium.
- Counted as project test **#38**.

## Mechanism (plain English)
- Many investors borrow in low-rate yen to buy higher-rate Australian, New Zealand and Canadian dollars: the carry
  trade.
- When stocks crash and the fear gauge (VIX) jumps, banks' and funds' risk limits force them to cut positions.
  Cutting means buying back yen and selling the risky currencies.
- That unwinding is spread over days, not minutes: risk committees meet, margin calls come in waves, and slow
  money follows fast money. So the yen should keep rising for some days after the panic is visible.
- References, **not read this session**:
  - Brunnermeier, Nagel and Pedersen (2008), "Carry trades and currency crashes";
  - Ranaldo and Söderlind (2010), "Safe haven currencies".
- **No literature effect size is claimed.** The gate rests on the power rules below only.

## Choices fixed from first principles (before any data is seen)
- **Yen only, not franc.** From 2011-09 to 2015-01 the Swiss central bank capped the franc (EURCHF floor 1.20). That
  switched off its safe-haven behaviour for a third of the validation period.
- **Three crosses: sell AUDJPY, sell NZDJPY, sell CADJPY.** These are the risky currencies named in M60, against yen.
  All three are tradable on the MetaQuotes-Demo account (symbol list 2026-11-26). This is exactly 3 positions, the
  Sleeve C maximum.
- **Trigger, "panic day" t. Both must hold:**
  - the VIX close on day t is at least **1.30x** the average VIX close of the previous 20 trading days (a sudden
    jump relative to recent normal, which is what risk limits react to);
  - the VIX close on day t is at least **20** (real stress, not a jump from a very calm level).
- **No overlap.** A new trigger is only allowed after the previous trade has closed.
- **Entry:** the Federal Reserve noon rate on the first business day after t. The VIX closes at 16:15 New York time,
  after that day's noon rate, so the earliest honest fill is the next day's noon rate.
- **Exit:** the noon rate **10 business days** after entry (about two weeks, long enough for the unwinding).
- **Stop:** the Sleeve C $50 stop per position, checked on daily noon rates only. Intraday stops cannot be filled
  honestly with daily data. The take-profit (4R = $200) will almost never be reached at this size. That is disclosed;
  the exit is effectively time-based.

## Data
- **VIX:** FRED VIXCLS, `cosd=1990-01-01&coed=2024-12-31`, hashed in `external_data/raw/fred_VIXCLS/MANIFEST.csv`.
- **FX:** H.10 daily noon rates already on disk (`external_data/raw/fred_h10_long`):
  - DEXUSAL (AUDUSD), DEXUSNZ (NZDUSD), DEXCAUS (USDCAD), DEXJPUS (USDJPY);
  - crosses: AUDJPY = AUDUSD x USDJPY, NZDJPY = NZDUSD x USDJPY, CADJPY = USDJPY / USDCAD.
- **Hard cutoff:** any row after 2024-12-31 makes the scripts refuse.
- **Samples:**
  - training 1990-02-01 to 2009-12-31 (the first 20 VIX days are warm-up);
  - validation 2010-01-01 to 2024-12-31.

## Costs (conservative; today's demo values, as in every previous test)
- **The cross spreads and swaps are not in the project's cost table.** Each cross is therefore costed as its two USD
  legs, which is an upper bound:
  - AUDJPY = AUDUSD + USDJPY
  - NZDJPY = NZDUSD + USDJPY
  - CADJPY = USDCAD + USDJPY
- **Each leg is charged:**
  - spread from the E table: AUDUSD 1.2, NZDUSD 1.6, USDCAD 1.5, USDJPY 1.0 pips;
  - slippage 0.3 pip per side;
  - C14 commission ($0.14 per 0.01-lot round trip).
- **Swaps (debits only, credits counted as 0):**
  - **Direction:** selling a cross means selling the risky leg (short AUDUSD -14.8, short NZDUSD -6.7, long USDCAD
    -0.8 points) and buying yen (short USDJPY -0.6 points).
  - **Timing:** charged per weeknight with Wednesday x3, over the actual entry-to-exit dates.
- **Before any demo trade,** the real cross specs must be exported with `trillzz-mt5` SpecExport. If they are cheaper,
  results here are pessimistic; they are never re-scored in our favour.

## Gate (unconditional only: no signal is combined with a future return)
**Computed:**
- `n_events`: trigger count from VIX alone, applying the no-overlap rule with the fixed 10-day hold. This is a
  calendar rule, independent of FX direction.
- **Per cross, RMS** of the 10-business-day USD P&L at 0.01 lot, over all start days 1990-2024 (both directions
  pooled, so it is direction-free). Also the cost per trade in USD, and `cost/RMS`.
- `rho_bar`: mean |pairwise correlation| of the three crosses' 10-day returns over all start days.
- `N_eff = n_events x 3 / (1 + 2 x rho_bar)`.
- `K = z(1 - 0.05/38) + 0.8416`.
- `S_req = K / sqrt(N_eff) + mean(cost/RMS)`.
- `P(stop)`: share of all 10-day windows (both directions) where any daily close shows a loss of at least $50 at
  0.01 lot.

**PASS requires all of these:**
- **P1:** `S_req <= 0.150`.
- **P2:** `N_eff >= 300`.
- **P3:** median `P(stop) <= 25%`.

**Also reported (information, not pass rules):**
- events per year;
- the dollars-per-week table below.

**Deliberately NOT computed:**
- any mean return;
- any return on trigger days;
- any P&L.

## Dollars-per-week translation (information only)
This is the smallest edge the test could prove, converted to money:
- `required edge per event (% of notional) = S_req x RMS% (average over the three crosses)`;
- `$/week = required edge x basket notional x events per year / 52`.
- **Shown for $25k, $100k and $200k accounts,** with basket notional = 1x and 3x the account.
- **This is not a forecast.** It shows how much an edge at the detection limit would be worth.

## Combining with CVM (design statement; nothing is computed)
- CVM (OPUS 1) holds carry, value and momentum positions monthly.
- Carry typically loses in panics, and this rule only trades in panics, in the opposite direction (long yen). If both
  were real, they would tend to win at different times.
- **No correlation is estimated here.** That would need returns. It is measured only if M60 passes and its replay is
  approved.

## Decision
- **FAIL** closes M60 at this horizon for good. No variants (other thresholds, other holds, franc, USD legs).
- **PASS** allows the replay below **only after the owner says so in chat**.

## Replay rules (frozen now; run only on owner approval after a PASS)
**Trades:**
- Every trigger in the sample: sell 0.01 lot each of AUDJPY, NZDJPY and CADJPY at entry.
- Exit at the 10-day exit, or at the first daily noon rate showing a loss of at least $50 on that position (the stop).
- Costs as in the gate.

**P&L:**
- USD per position = 1000 units x (entry cross - exit cross) / USDJPY at exit.
- 1000 units = 1000 AUD, NZD or CAD.

**Random twin:**
- 1,000 replays with the same dates, same crosses and same trade count, but random directions per event.
- Seed 20261127.

**Win criteria, all must hold:**
- **W1:** training 1990-2009 net after costs > $0.
- **W2:** training beats the random twin (one-sided p <= 0.05).
- **W3:** validation 2010-2024, run once, net after costs > $0.
- **W4:** validation is still > $0 after removing its single best event (not one lucky crash).

**A WIN means:**
- Candidate only. Next comes a demo forward test or the one-time 2025+ exam, chosen by the owner beforehand.

Thresholds are not changed after any number is seen.
