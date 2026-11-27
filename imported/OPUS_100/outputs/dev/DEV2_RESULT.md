# Development 2: new mechanisms from published research + gate (2026-11-27)

- **Status:** no strategy returns were computed. **Nothing was sealed:** the best new candidate failed the gate.
- **Code:** `outputs/code/m61_gold_asia_gate.py`. **Data:** `m61_gold_asia_gate.json`.
- **M count:** **M = 127** (the EDGE2 gate used 126), so **K = 4.20**.
  - **Correction:** the previous dev gate used M = 92 (K = 4.11). That was too low, but a higher K only makes its no-candidate verdict stronger.

## Literature search
- **Sources:** public web search, **abstract / excerpt level only; no full texts were read this session.**

| Candidate | Source | Named flow / premium | Events | Registry | Verdict |
|---|---|---|---|---|---|
| **M61 (NEW): gold rises in Asian hours / overnight, falls in US hours** | Blose, Gondhalekar & Kort 2018 (peer-reviewed; overnight +, day −); Donati & Jung, CBS thesis (Asian-hours appreciation, Sharpe 1.61 **before costs**) | Asian physical gold import demand; possibly the old London fix | ~20 a month | not in the registry (related family: F06 time-of-day, closed for FX) | **best candidate → gated below** |
| US macro-release-day currency premium | Bank of Canada working paper (2024; daily FX excess returns; FOMC and major US releases are sources of currency risk premia) | announcement risk premium | ~4–8 a month | new (M62); differs from M15/M18, which are conditional on the surprise | **direction unclear from the excerpt** (carry returns negative on announcement days); needs the full paper and a free release calendar (a download, so it needs approval) |
| FOMC-day short USD | Mueller, Tahbaz-Salehi & Vedolin (J. Finance) | monetary-policy uncertainty premium | 8 a year | M12 (open) | too few events |
| Treasury-auction demand → USD | Krohn et al. (Bank of Canada 2025) | auction demand shocks | 20-minute windows | M16/M17 closed | closed / too short |
| Quarter-end dollar funding | Kloks, Mattille & Ranaldo; Boston Fed WP 18-06 | bank window-dressing | 4 a year, priced in FX swaps, not spot | M31 family (blocked) | too few, wrong instrument |

## Gate: M61 gold Asian-hours drift
- **Trade:** buy XAUUSD at 02:00 server time, sell at about 10:00 server (one trade per trading day).
- **Sample:** 2015–2024 (the time-of-day rule), so **N = 2,500**.
- **MDE:** 4.20 / √2500 = **0.084 RMS**.
- **Literature effect:** Sharpe 1.61 a year before costs ≈ **0.101 RMS per trade**.
- **Cost per 1 oz round trip:** spread $0.30–0.40 + slippage $0.05–0.10 per side + FundedNext metals commission 0.0016% per side, giving **$0.45–0.65**.

| 8-hour RMS assumed | Cost / RMS | MDE + cost | Power check (≤ 0.15) | Literature ≥ MDE + cost? | Net edge if the literature is right |
|---|---|---|---|---|---|
| $6 | 0.075–0.109 | 0.159–0.192 | FAIL | **FAIL** | −0.01 to 0.03 SD |
| $8 | 0.056–0.081 | 0.140–0.165 | mixed | **FAIL** | 0.02–0.05 SD |
| $10 | 0.045–0.065 | 0.129–0.149 | pass | **FAIL** | 0.04–0.06 SD |
| $12 | 0.038–0.054 | 0.122–0.138 | pass | **FAIL** | 0.05–0.06 SD |

- **Literature check: it fails at every plausible session size.**
  - **Why:** the literature condition needs cost below 0.0175 RMS, which means a session RMS of **$26 or more**. That is about 3× real gold volatility for 8 hours.
  - **Data:** this holds whatever the actual data shows, so **no gold data download is needed**.
- **Timeline check: it also fails.** Even if the paper is right, the net edge is about 0.02–0.06 SD. In `REALISTIC_TIMELINE.md` that means a pass in roughly 40–50% of attempts within 24 months, with a 25–45% fail risk.

## Verdict
- **M61 FAILS the gate before any return was looked at.**
- **Status:** closed at this horizon. No rescue variants.
- **Not done here:** it was not written to the shared registry (another project's workspace). It should be added as a closed gate at the next close-out, if the owner approves.
- **Next candidate:** M62, the US macro-release-day currency premium. It needs (a) the full paper read, to get the direction and size, and (b) a free release-date calendar. The download is listed for approval in the next prompt.


> **ID correction (2026-11-27, from True Opus):** True Opus had already sealed M61-M63. In this workspace, **M61 (gold Asian-hours drift) is now M64** and **M62 (US macro-release-day premium) is now M65**. File names keep the old labels.
