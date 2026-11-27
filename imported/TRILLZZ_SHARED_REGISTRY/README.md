# TRILLZZ shared research registry

One registry for every FX idea the TRILLZZ projects have tested, gated or screened, so no session repeats a closed idea.
Built 2026-11-26 by the Sonnet session. It is rebuilt from source by `python -I build_shared_registry.py`.

**Included:** Sonnet (`TRILLZZ_CLAUDE_DUEL_PRO_STARTER_20261119/.../SONNET_100`), True Opus (`TRILLZZ_TRUE_OPUS_CLEAN_START_20261120/TRILLZZ_TRUE_OPUS_100`), and Arena (`workspace-01a1fae7-...`: A1, D1/D2, v13-v18, X1, X3). The arena v18 registry already merged True Opus S001-S019; its "OPUS" lineage rows all come from the True Opus folder (checked).
**Excluded by owner instruction:** the first Opus duel workspace (`.../OPUS_100`). Nothing is read from it, and the build stops if any input points there.

## Files
| File | What it is |
|---|---|
| `SHARED_REGISTRY.csv` | 122 rows: every executed test, gate and screened idea, one master mechanism and family each, status, do-not-retest flag, results, cost basis, related IDs, evidence path |
| `MECHANISMS.csv` | 56 real master mechanisms (plus overlay/method/unknown rows): which projects examined each, how many tests, overall verdict |
| `FAMILIES.csv` | 27 rows: 25 real families plus "overlay/method" and "unknown source", with counts and whether anything is still open |
| `DO_NOT_RETEST.csv` | 37 mechanisms that are closed. Do not start these again with new parameters |
| `COUNTS.json` | Headline counts |
| `INPUT_HASHES.csv` + `inputs/` | Read-only snapshot copies of the 14 source files, with SHA-256. True Opus is still running, so this freezes a consistent version |
| `build_shared_registry.py` | The build (stdlib Python) |

## Headline counts
| | Count |
|---|---:|
| Executed tests (all projects) | **68** (Sonnet 27, True Opus 16, Arena 25) |
| Gates and screens with no returns computed | 54 |
| Distinct master mechanisms examined / executed | 56 / 41 |
| Families examined / executed | 25 / 19 |
| Mechanisms examined by more than one project | 22 |
| Closed (do not retest) | 37 |
| Blocked by missing data | 11 |
| Open: research only | 3 (M12 FOMC-day short USD, M19 carry, M38 currency value) |
| Open: inconclusive, small samples | 2 (M23 risk-off, M30 COT crowding) |
| Contested (some tests rejected, others inconclusive) | 4 (M14 lead-lag, M21 Treasury shock, M27 weekend gap, M59 fix-window W-pattern: 2015-17 gross +5.05 pips/day but net about 0 at C14, underpowered) |
| Open: needs more data | 1 (M01 monthly-horizon momentum) |
| **Independently validated candidates** | **0** |

## Before starting any new idea
1. Find its mechanism in `MECHANISMS.csv`. If it is in `DO_NOT_RETEST.csv`, stop: a new parameter set is not a new idea.
2. If it is blocked, the missing data is named in its rows; get the data first.
3. If it is new, add it to `build_shared_registry.py` with the next master ID (M61+) and rebuild.

## ID scheme (fixes real collisions)
- `SON-` Sonnet, `TOP-` True Opus, `ARN-` Arena, `UNK-` cited but source missing.
- **S001-S020 mean different strategies in Sonnet and True Opus.** **X1 and X3 mean different tests in Arena and True Opus**; True Opus's expanded-universe gates are stored as `TOP-X1E`, `TOP-X2E`, `TOP-X3E`.
- Sonnet's screen IDs M01-M30 are not master IDs; they appear as `SON-SCR-Mxx`. Master IDs M01-M41 follow the arena v18 vocabulary; M42-M60 and M95-M98 were added for ideas only Sonnet or the latest True Opus gates examined.

## Mechanisms closed in more than one project (the strongest evidence)
- **Post-London-fix reversal** (M04): True Opus S003, Arena D2-06, Sonnet S003.
- **Home-hours weakness** (M10): True Opus S009, Arena X3 (8 years, loses before costs).
- **Round numbers** (M11): True Opus S010, Sonnet M03 (frozen diagnostic, adequately powered).
- **Cross-sectional momentum** (M03): True Opus S008/S008R, Arena D2-20, Sonnet S014.
- **Tokyo fix** (M41): Arena X1 (cost), True Opus G2 and X1E (cost: X1E needed 4.46 pips vs 2.41 allowed, cost alone 3.28), Sonnet screen (below cost).

## Things the projects disagree on or have not settled
- **Cost basis differs by project.** Sonnet's base cost had no commission (stress added $0.07); Arena and True Opus's S001-S019 engine runs used C07 ($0.07 per 0.01-lot round trip; True Opus's later MT5-era gates G1-G3 and X1E already used C14), and Arena v15 showed C14 ($0.14) is the likely FundedNext rate. Net figures are therefore **not directly comparable across projects**; every Sonnet result would be about 0.7 pip per trade worse at C14. Nothing negative becomes positive.
- **Commission now has stronger evidence:** FundedNext's 2026 rate table says Stellar Lite forex is $7, and its metals example implies per 1.00 lot. Together with the official "per side" page, that gives **C14 = $0.14 per 0.01-lot round trip**. 1-Step and 2-Step accounts charge $5 (C10). See `BROKER_COMMISSION_EVIDENCE.md`.
- **Broker clock.** Sonnet assumed a New-York-close server following US daylight saving. True Opus verified UTC+2/+3 on **European** daylight-saving dates from 2015 (identical to MetaQuotes-Demo data). Arena verified HistData 2010-2017 is New York local time, and True Opus found HistData from 2019 follows European dates. The two server readings differ only in the few US/EU mismatch weeks; future time-of-day work should use the European-DST reading.
- **Account.** No FundedNext account has been bought. The owner's MT5 demo is in **GBP (£5,000)**; research budgets stay in USD.
- **Risk limits.** Arena and True Opus enforce the owner's P0 limits ($1,000 notional, $12.50 risk, $50 daily, $150 overall). Sonnet's tests used 0.01 lot with no notional cap, so its EURUSD/GBPUSD trades would not be allowed under P0: research only.
- **Missing sources.** S041 and X01 are cited in Arena but their files were never supplied (`UNK-` rows).

## What would move the open items
Longer history and real spreads: the M15 2010-2024 MetaQuotes-Demo export (True Opus) and HistData 2010-2017 (Arena) exist, but Arena reserves 2018-2022 for validation and 2025+ is protected. Paid or unavailable data (options, order flow, consensus surprises, broker swap history) blocks the 11 data-blocked mechanisms.
