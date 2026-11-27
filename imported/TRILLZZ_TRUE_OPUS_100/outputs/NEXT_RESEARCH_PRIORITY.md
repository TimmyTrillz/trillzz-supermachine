# Next research priority: economic feasibility first

Date: 2026-11-20. Model: claude-opus-5-5. Inputs: `outputs/v7/FEASIBILITY_TABLE.csv`,
`outputs/v7/feasibility_numbers.json` (unconditional AUDUSD/NZDUSD volatility, 2023-24 development data; **no
strategy returns computed**), the v7 guarded results, and the research log. Holdout not opened. No data invented.

## 1. What the frozen risk policy actually permits
- Notional cap $1,000 at 0.01 lot: **EURUSD (~$1,050-1,110) and GBPUSD (~$1,210-1,320) can never be held**, and AUDUSD
  (~$662) and NZDUSD (~$609) cannot be held together. **At most one AUDUSD or one NZDUSD 0.01-lot position at a time.**
- Risk budget $12.50 including costs and a 5-pip gap allowance: stop <= about 117 pips (AUD) or 116 pips (NZD).
- Value per pip: $0.10. An 8% target on $5,000 = $400 = **4,000 net pips**.

## 2. The binding arithmetic
| | AUDUSD | NZDUSD |
|---|---|---|
| sd of daily return (pips) | 39.9 | 36.9 |
| $ volatility per year of a 0.01-lot position **held every day** | **$64.39** | **$59.53** |
| Years to $400 at an annual Sharpe of 0.5 / 1.0 / 2.0 (fully invested) | 12.4 / **6.2** / 3.1 | 13.4 / **6.7** / 3.4 |

By horizon (one position at a time; full table in FEASIBILITY_TABLE.csv):

| Holding horizon | Plausible trades/yr | sd per trade (AUD pips) | Cost as % of sd | Net edge per trade needed for $400 in 12 months | Implied annual Sharpe needed | Minimum detectable edge with 2 years of data |
|---|---|---|---|---|---|---|
| 1 hour | 500 | 8.4 | 23.8% | 8.0 pips | **21.3** | 0.7 pips |
| 4 hours | 250 | 16.9 | 11.8% | 16.0 | **15.0** | 2.1 |
| 1 day | 250 | 39.9 | 5.0% | 16.0 | **6.3** | 5.0 |
| 3 days | 80 | 64.7 | 3.1% | 50.0 | **6.9** | 14.3 |
| 5 days | 50 | 85.1 | 2.4% | 80.0 | **6.7** | 23.8 |

**Conclusion.** Under the frozen policy, no realistic strategy can reach an 8% target within a year. Documented
currency-strategy Sharpe ratios rarely exceed about 1 (e.g. Menkhoff et al. momentum, Mueller et al. FOMC Sharpe up to
0.5 net), which implies **6-13+ years** even if the strategy were always in the market. This follows from the
$1,000 / 0.01-lot policy, not from any one strategy. Changing it is a **policy decision for the project owner**. It
has not been changed here.

A second implication: **short-horizon ideas are cost-dominated** (cost is 12-30% of one-trade volatility at 1-4 hours),
while **long-horizon ideas cannot be confirmed with two years of data** (minimum detectable edge of 14-24 pips per
trade at 3-5 days). Daily horizons are the only zone where cost is small and statistical power is moderate.

## 3. Candidate mechanisms, evaluated against the requested priorities
| Candidate | Independent mechanism? | Evidence | Cost sensitivity | Frequency | Data in workspace for an honest test? | Fits one AUD/NZD position? | Verdict |
|---|---|---|---|---|---|---|---|
| Carry (interest differential) on AUD/NZD vs USD | Yes (risk premium) | Strong (Lustig-Roussanov-Verdelhan 2011) | Low; but swap is the P&L | Continuous | **No**: needs point-in-time policy rates and the broker's actual swap history | Yes | **Blocked**: highest-value data to acquire (public central-bank rates are free) |
| Commodity terms of trade, AUD/NZD | Yes (fundamental) | Moderate (citation unverified in-session) | Low (daily+) | Daily/weekly | **No**: needs commodity prices (iron ore, dairy) | Yes | **Blocked**: public data could be sourced with approval |
| Global risk appetite (equity/VIX) to AUD/NZD | Yes (safe-haven flows) | Moderate (Ranaldo-Söderlind 2010; findings not retrieved) | Low | Daily | **No**: needs equity/VIX series | Yes | **Blocked**: public data could be sourced with approval |
| Daily/weekly time-series momentum, AUD or NZD only | Partly (S001/S008 family) | Strong long-sample (Moskowitz et al. 2012) | Low | ~50-250/yr | Yes | Yes | **Not new**: S001 (all pairs) failed in 2023-24; a single-pair re-test is a variation, not a new mechanism |
| FOMC pre-announcement premium, single AUD or NZD leg | Same as S011 | Direct (Mueller et al.) | Low | 8/yr | Yes | Yes | **Not new / underpowered**: re-registration would mine S011; only 16 events |
| Macro-surprise drift | Yes | Mixed (ABDV 2003 contrary) | Medium | ~100/yr | **No**: no consensus data | Yes | **Blocked** |
| Order-flow / dealer positioning | Yes | Strong (Evans-Lyons) | - | - | **No** | - | **Blocked** |
| Intraday seasonality, fixes, home hours | Tested (S002, S003, S009, S013) | Mixed | **High** | High | Yes | Yes | **Rejected family** (cost-dominated) |
| Liquidity-stress reversal | Tested (S017) | Equity-only direct | Low | ~5/yr | Proxy only | Yes | **Rejected** |

## 4. Shortlist and honest status
1. **No hypothesis currently has both strong independent evidence and sufficient in-workspace data for an honest,
   economically meaningful test.** The strongest mechanisms are all blocked by missing point-in-time data.
2. **Priority A (owner decision, not research):** the frozen $1,000 / 0.01-lot policy makes any funded-account target
   economically unreachable (section 2). Either accept that the project is a research exercise, or formally revise
   the policy with a new registration. It must not be changed silently.
3. **Priority B (data acquisition, requires approval):** point-in-time **official policy rates** (RBA, RBNZ, Fed) and
   a documented **broker swap schedule**, which would unblock carry, the best-evidenced currency premium. Free public
   sources exist. Downloading them needs your go-ahead; nothing was downloaded.
4. **Priority C (after B):** commodity terms of trade and global risk appetite for AUD/NZD, with public commodity and
   equity series, also requiring approval.
5. **Not recommended:** further price-only intraday or seasonality variants, single-pair re-runs of failed families,
   or any re-registration of S011/S017. These would be cosmetic or post-hoc.
