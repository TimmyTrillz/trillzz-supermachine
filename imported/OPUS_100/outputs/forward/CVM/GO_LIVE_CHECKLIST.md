# CVM demo bot: GO-LIVE CHECKLIST (2026-11-27). Nothing is attached yet.

- **Policy:** ACCOUNT_C v5 (`439ef8e9`).
- **Plan:** forward plan sealed (`31f796ed`), with build amendment FB1.
- **First live rebalance:** the first weekday of December 2026 at or after 02:00 server time, i.e. **Tuesday 1 December 2026**.

## 0. IMPORTANT: give the bot its own demo account (owner decision)
Your terminal's current demo account is shared with other projects' bots (for example `StellarLiteORB`, `TRILLZZ_Continuous_Tick_Collector` and `TRILLZZ_NEXT_TEST` in `MQL5\Experts`). That causes two problems:
- **It could close other bots' trades.** The risk rules are account-wide by design, so on a −£100 day or a −£300 total, the CVM bot **closes every position on the account**, including other bots'.
- **The demo test can't be judged.** Other bots' profits and losses would mix into its equity, danger total and daily limits.

**Recommended:**
- Open a **new MetaQuotes-Demo account used only for this bot**: £5,000, GBP, 1:100. MT5: File → Open an Account → MetaQuotes-Demo. **You** do this; I never create accounts.
- Run it in a **separate MT5 terminal** if the other projects must keep their current account and terminal. One terminal can only be logged into one account at a time, so switching accounts would also switch the other bots. Installing a second MT5 is your action too.

**If you choose to share the account anyway,** say so. That would need a code change (FB2) so the bot only ever closes its own positions. Even then, the account-wide limits and the test judgement would still be mixed up with other bots, so it is not recommended.

## 1. Pre-attach checks (done 2026-11-27)
| Check | Result |
|---|---|
| EA in `MQL5\Experts\TRILLZZ_OPUS\TRILLZZ_FWD_CVM.ex5` = FB1 build | sha256 `ab139ef8d57e4165…` ✅ |
| Inputs file in `MQL5\Files\TRILLZZ_OPUS\forward\CVM\cvm_inputs.csv` = project copy | sha256 `d542ff1e48a3e402…` ✅ (rows to 2026-11) |
| Terminal history: 7 pairs, D1 bars, and month-end bars for 2026-10, 2025-10 and 2021-10 | all 7 pairs, about 5,260 D1 bars each ✅ (`histcheck_result.csv`) |
| MT5 vectors (risk v5 / CVM selection) | 600/600, 587/587 ✅ |
| 2024 Strategy Tester mechanics (replay) | 0 mismatches (12 selections, 19 entries, 8 stops) ✅ |

**Re-check if you use a new account or terminal:** the EA file and inputs file must be in **that** terminal's data folder, and the history check must be re-run there.

## 2. Settings when you attach (EA Inputs tab)
| Input | Value |
|---|---|
| InpInitialBalance | **5000** (the dedicated demo account's starting balance, in GBP; must equal the balance shown before any trade) |
| InpPhaseTarget | **400** (8% of 5,000, phase 1 equivalent) |
| InpPhaseStart | **2026.12.01 00:00** |
| InpCycleStart | **2026.12.01 00:00** |
| InpFunded | **false** |
| InpInputsFile | leave the default (`TRILLZZ_OPUS\forward\CVM\cvm_inputs.csv`) |
| InpInputsDeadlineDay | leave the default (10) |

## 3. How to attach (you do this; I don't)
1. In the bot's own terminal and account, open **one EURUSD H1 chart**. The EA trades all 7 pairs from any single chart. Attach it **once only**.
2. Drag **Expert Advisors → TRILLZZ_OPUS → TRILLZZ_FWD_CVM** onto the chart.
3. **Common** tab: tick "Allow Algo Trading". **Inputs** tab: the values in section 2.
4. Click OK, then switch on the **Algo Trading** button in the toolbar yourself.
5. Check the chart's top-right corner shows the EA name with a smiling or active icon.
6. Check the Journal or Experts tab shows `INIT … inputs_loaded=1 … funded=0`.
7. Leave the terminal running, and the PC on and connected, over each month-end.

## 4. Monthly input update (about 5 minutes; deadline: the last weekday of each month)
- **When:** the EA reads the month just ended at the first weekday 02:00 of the new month. If that month's row is missing, it waits and goes flat on day 10.
- **What is downloaded:** the same sources as now:
  - FRED: IR3TIB01 US/AU/NZ/JP/CH/CA, CPIAUCNS, euro-area HICP;
  - ONS D7BT, Statistics Canada 18-10-0004-01, ABS Table 17 (quarterly), BoE IUMASOIA.
  - Each download needs your yes in chat, or a standing approval worded by you, e.g. *"I approve the monthly refresh of exactly the CVM input sources listed in GO_LIVE_CHECKLIST.md"*.
- **What is run:** `python -I outputs/code/make_cvm_inputs_live.py` with `CVM_INPUTS_LAST=<month just ending>`. It rebuilds the file, re-checks the lag rule and the history, and copies the file into MT5.
- **Rules unchanged:** rates use the latest published value carried forward at most 3 months (FA1); UK rate is SONIA (FA2); ONS and ABS are accepted under FA3; the overlap check is re-run on every refresh.

## 5. Weekly monitoring (read-only; I do it when you send the weekly prompt)
1. Copy `MQL5\Files\TRILLZZ_OPUS\forward\CVM\*.csv` to `outputs/forward/CVM/logs/`.
2. Run `python -I outputs/code/cvm_live_replay.py --logdir outputs/forward/CVM/logs`. Selection, entry and stop mismatches must be 0.
3. Report trades, refusals, spreads and slippage at fill, swaps vs the 2026-11-26 export, the equity path, and days left. Nothing in the EA, its inputs or its settings is changed during the test.

## 6. Stop / fail rules (from the sealed plan; applied as written)
**FORWARD_FAIL and the test stops if any of these happen:**
- any FundedNext-line breach (−4% day, −8% total);
- any v5 rule violation;
- any position without a stop or at a size other than 0.01;
- any unexplained live/replay mismatch;
- average spread + slippage above the model's round-trip spread + 0.6 pip;
- swaps more than 50% worse than the export.

**Pass:** after at least 6 months and 6 rebalances, net (with C14 added) ≥ the backtest's 5th-percentile path (6 months −$101.95, converted to GBP). **No restart with tweaks.**

## 7. The sentence that allows demo orders
The EA places and closes demo orders by itself. Before it is attached, you must type this in chat, exactly:

> **yes: demo account only, 0.01 lot, it will open and close trades by itself**

Please also say which account you'll use: a dedicated new demo account (recommended) or the shared one.
