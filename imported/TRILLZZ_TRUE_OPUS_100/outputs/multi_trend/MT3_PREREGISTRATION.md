# S-MT3: cost-aware multi-asset trend (owner-directed redesign). Preregistration, NOT YET RUN

Date: 2026-11-26. Model: claude-opus-5-5. Sealed in `MT3_SEAL_SHA256.txt`. **Nothing in this file has been
computed.**

The owner's request in chat, verbatim: "Design S-MT3, a cost-aware version of the S-MT2 trend bot ... Only change
rules using cost facts we knew before testing ... Do NOT pick markets by past results ... seal them ... show me the
plan before running anything."

## Status and honesty block
- **Gate position:** the trend family failed its gates (M01 FX monthly, sealed 72554366; M61 multi-asset, S_req 0.159
  and 0.154). Under `trillzz-gate` step 6 this is a **rescue variant**, which is normally not allowed.
  - It proceeds as an **OWNER_OVERRIDE_VARIANT**, counted as test #33 for multiple-testing purposes.
- **Data already seen:** the 2011-2024 history was used for S-MT1 and S-MT2, so any result there is **development
  evidence only**. A good 2011-2024 result cannot by itself justify a live bot.
- **Allowed inputs for the redesign:**
  - known cost facts: spreads, commission, demo swap rates, and the share of S-MT2 exits that were reshuffles;
  - published literature.
- **Not allowed:** which markets, years or directions made money in S-MT1 or S-MT2. The universe below is the same 12
  markets as S-MT2; none is added or removed.

## What changes from S-MT2, and the cost fact behind each change
| Change | Cost fact it answers |
|---|---|
| **C1 Hold until the trend flips** (no weekly top-N reshuffle) | 330 of 420 S-MT2 exits were reshuffles, each paying a full round trip |
| **C2 Entry hysteresis:** enter only when score >= 0.5; exit only when the 52-week return changes sign | Weak trends flip often, and each flip costs a round trip |
| **C3 Carry filter:** skip a trade if its expected overnight fee over a typical hold exceeds **50%** of the expected trend move | Overnight fees were $3,350 of the $6,131 gross in S-MT2 |

## Rules (frozen)
**Universe:** the same 12 markets as S-MT2:
- AUDUSD, NZDUSD, EURUSD, GBPUSD, USDJPY, USDCHF, USDCAD;
- XAUUSD, XAGUSD;
- US500, US30, DE40.
Data: MetaQuotes-Demo M15, 2010-2024. Indices become eligible after 52 weeks of their own history.

**Weekly check** (first bar at or after Monday 10:00 server time):
- **Per market:**
  - `r52 = ln(C_w / C_{w-52})`;
  - `vol` = sd of the last 52 weekly log returns;
  - `score = |r52| / (vol x sqrt(52))`;
  - the trend direction is sign(r52).
- **Exit (C1/C2):** an open position is closed at that bar's open only if sign(r52) is now opposite to its
  direction. Otherwise it is kept, with its original stop and target.
- **Entry candidates:** markets with no open position, score >= 0.5 (C2), and that pass C3. Candidates are filled in
  order of highest score while there are free slots (max 4 open), total planned risk stays <= $750, and the minimum
  lot fits.
- **Re-entry after a stop or target:** allowed at a later weekly check if the market is still a candidate, with a
  fresh stop.

**C3 carry filter (all inputs known in advance):**
- Typical hold **H = 13 weeks**, fixed. Assumed, not measured from results.
- **Expected trend move** over H = 0.055 x weekly vol x H, in price-return units. Here 0.055 is the literature weekly
  per-trade Sharpe (0.4 / sqrt(52)), the same figure as the S-MT1 gate.
- **Expected carry** over H = the real demo debit for the trade's direction, per night, x 91 nights (with the
  product's triple day), as a fraction of notional.
- **Skip** if expected carry > 0.5 x expected trend move.

**Stop, target and size:**
- Stop = 3 x weekly vol from entry. Target = 4R.
- Size = the largest lot on the grid with planned risk (stop + round-trip cost) <= $187.50 and total notional
  <= $100,000; otherwise skip.

**Account policy FN25_RESEARCH (unchanged from S-MT2):**
- $25,000 start; 0.75% ($187.50) per trade; at most 4 positions; $750 total risk.
- Internal stops: 3% daily ($750) and 7% overall ($1,750, permanent). FundedNext's own limits are 4% and 8%.
- Equity is marked every M15 bar at the worst extreme. In a bar that touches both, the stop counts before the target.

**Costs (unchanged from S-MT2):**
- **Spreads:** the larger of the conservative assumption and the demo snapshot: XAUUSD 2.92, XAGUSD 0.035, US500 0.8,
  US30 3.0, DE40 2.0. FX uses the E table.
- **Slippage:** 0.25 x spread per side.
- **Commission:** $7 per lot per side for FX and metals; $0 for indices.
- **Carry:** real demo swap debits; credits count as 0.
- **Not modelled:** the EA fee.

## Win criteria (identical to S-MT2; the goalposts do not move)
- **W1:** the 7% overall stop is never hit.
- **W2:** net profit after all costs > $0.
- **W3:** at least 9 of the 14 years (2011-2024) are positive.
- **W4:** average return of at least 4% a year (>= $1,000/yr on $25k).

**Also reported:**
- trades, holding times, carry paid, carry-filter skips;
- the Phase-1 (+8% before -8%) table by start month;
- the gate number with K for 33 tests.

## What a result here can and cannot mean
- **W1-W4 all pass:** S-MT3 becomes a **candidate only**. It may then go to ONE of the following, chosen by the owner
  before either is run:
  - **(a)** a sealed 6-month MT5 demo forward test (`trillzz-forward-test`);
  - **(b)** a one-time final exam on the protected 2025+ data, using a separately sealed exam file.
- **Any of W1-W4 fails:** S-MT3 is rejected. There is no S-MT4 built from its results.
- The test runs **once**, and only after the owner says "run S-MT3". Nothing is changed after the result is seen.
