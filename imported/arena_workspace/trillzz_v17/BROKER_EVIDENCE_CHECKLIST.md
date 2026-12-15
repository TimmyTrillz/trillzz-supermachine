# V17 broker-evidence checklist: FundedNext Stellar Lite $5,000 (read-only)

**Rules for collecting:**
- Use only the real FundedNext account terminal. MetaQuotes-Demo values do **not** count.
- Never share passwords, investor passwords or session tokens.
- Place no orders and attach no EA, indicator or script.
- **Do not record any price level dated 2025 or later.** For live observations, record the **spread only** (points), never bid/ask prices.

Put the results in `intake/broker_intake.csv` and `intake/account_intake.json`, then run `python -I intake/validate_intake.py`.

## 1. Account facts (`account_intake.json`)
| # | Fact | Where to read it (read-only) | Why the gate needs it |
|---|---|---|---|
| A1 | Account type, size, phase | FundedNext dashboard → account card | Confirms Stellar Lite $5,000, and challenge vs funded |
| A2 | Platform and server name | MT5 → File → Login window title / Navigator | Specs differ by server |
| A3 | Leverage | MT5 Navigator → account tooltip, or the dashboard | Margin |
| A4 | Deposit currency | MT5 Toolbox → Trade tab (balance line) | Tick value currency |
| A5 | **Server time offset to UTC** | Market Watch header time vs the exact UTC time at the same moment. Note the date. Repeat once after the next DST change, or record FundedNext's written statement | Session mapping, rollover hour, daily-loss reset |
| A6 | Daily-loss reset time | FundedNext rule page for your account, or support | Aligns the $50 pause with the firm's day |

## 2. Per symbol: AUDUSD, NZDUSD, EURUSD, GBPUSD, USDJPY (`broker_intake.csv`)
MT5 → Market Watch → right-click the symbol → **Specification**. Copy each field exactly as shown.

| Field | Spec label | Used for |
|---|---|---|
| S1 | Contract size | Notional, pip value |
| S2 | Digits / tick size | Pip conversion (a pip is 10 points on 5- and 3-digit symbols) |
| S3 | Tick value (in deposit currency) | Cross-check of pip value |
| S4 | Volume min / step / max | **Lot rounding** |
| S5 | Margin currency, calculation mode, initial margin rate | Margin requirement |
| S6 | Swap type, swap long, swap short, 3-day swap day | Holding cost |
| S7 | Stops level, freeze level | Feasible stop distance |
| S8 | Spread: "floating" or fixed value | Cost model |
| S9 | Trade sessions (quotes and trade), server time | Rollover gaps, tradable hours |

## 3. Commission (resolves C07 vs C14)
- **C1, only if the account already has closed deals** (place no new trade): Toolbox → History → right-click → Report (HTML or XLSX).
  - For each deal, record the volume and the commission. **Strip any price columns dated 2025+ before sharing**; volume and commission alone are enough.
- **C2, if there are no deals:** a written FundedNext answer to this exact question:
  > "For my Stellar Lite MT5 account, is the $7 forex commission charged per 1.00 standard lot (100,000 units) per side, i.e. $0.07 on open and $0.07 on close for a 0.01-lot trade? Is it charged on both opening and closing?"
- **Resolution rule:**
  - $0.07 per side at 0.01 → **C14**.
  - $0.07 per round trip at 0.01 → **C07**.
  - Anything else becomes a new scenario.
  - Until then, both scenarios are kept.

## 4. Spread evidence (two distinct kinds; never mix them)
- **P1 Live spot samples (current conditions).**
  - Record the Market Watch "Spread" column (points) for all 5 symbols.
  - Do it at 5 times on each of 5 weekdays: 23:30, 02:00, 09:00, 14:00 and 21:30 UTC (that is, Asia, Tokyo, London, the London–NY overlap, and NY close/rollover).
  - Record the spread only, with the UTC timestamp.
  - Label these **LIVE_SAMPLE**. They describe today's conditions, not historical averages.
- **P2 Historical broker spreads, optional and only if the server provides them.**
  - View → Symbols → Ticks tab → a date range **inside 2023-01-01 .. 2024-12-31 only**, e.g. the second week of Feb, May, Aug and Nov in each year → Request → Export.
  - **Do not request 2018–2022 (reserved) or 2025+ (protected).** `validate_intake.py` reduces these files to spread statistics, keeps no price levels, and refuses any timestamp outside 2023–2024.
  - Label these **HISTORICAL_BROKER**.

## 5. Facts still missing today (each one blocks the gate)
| Missing fact | Current status in `trillzz_v16/execution/evidence_status.json` |
|---|---|
| Commission lot basis (C1 or C2) | AMBIGUOUS_OFFICIAL |
| Volume min/step per symbol (S4) | HYPOTHETICAL 0.01 / 0.01 |
| Contract size per symbol (S1) | AMBIGUOUS_OFFICIAL 100,000 |
| Swap long/short and type (S6) | HYPOTHETICAL |
| Server UTC offset (A5) | FundedNext states GMT+2/+3 with DST; unverified on this account |
| FundedNext spreads by session (P1, ideally P2) | Only third-party HistData |
| Margin calculation (S5) | 1:100 VERIFIED_OFFICIAL on the general page; not confirmed per symbol |
| Stops/freeze level (S7) | Unknown |
