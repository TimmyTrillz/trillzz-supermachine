# M22-OIL-CAD replay result: NOT A CANDIDATE (no edge before costs; 0 of 4 win rules)

Date 2026-11-27 · model claude-opus-5-5 · run once as sealed (0b6cedf8), on the owner's "Yes, run ... ONCE" ·
script `src/m22_oil_cad_replay.py` · outputs `replay_result.json`, `replay_trades.csv`, `lab_section.json` ·
Backtest Lab v7.

| | Training 1986-2009 | Validation 2010-2024 (run once) |
|---|---|---|
| Trades | 1,240 | 780 |
| Before costs | **-$39.46** | **-$116.11** |
| Costs | -$415.15 | -$272.39 |
| After costs | **-$454.61** | **-$388.49** |
| Winning trades | 605 (48.8%) | 391 (50.1%) |
| Stops hit | 2 | 0 |
| Profitable years | 9 / 25 | 6 / 15 |
| Random twin | p = 0.535 (median -$416) | p = 0.65 (median -$282) |

**Win rules, all failed:**
- W1 training net > 0: no.
- W2 twin p <= 0.05: no.
- W3 validation net > 0: no.
- W4 at least 8/15 validation years positive: no.

**Verdict:**
- Before costs, last week's oil move told us nothing about next week's USDCAD, in either period. The strategy did no
  better than random directions.
- This matches the published view (not read this session) that the oil-CAD link is same-day, not lagged.
- **M22 is closed at the weekly horizon.** No variants (other commodities, thresholds, holds or pairs), as sealed.

**CVM correlation:**
- Not computed: OPUS 1's CVM P&L was not read from this project.
- It is moot with no edge.

The year-by-year totals are in `replay_result.json`.
