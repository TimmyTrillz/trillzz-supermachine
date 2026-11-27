# Currency value: data availability (official sources, ≤ 2024-12-31)

Date: 2026-11-20. Model: claude-opus-5-5.

**Run:** `python -I src/b8_value_data.py`. Every request carries an explicit upper bound ≤ 2024 (`bounded`, tested).
Responses are re-checked for later dates. **Manifest:** `external_data/raw/value/VALUE_MANIFEST.jsonl` (URL, sha256,
time). Raw files stay local.

| Data | Request result | Coverage | Use and caveats |
|---|---|---|---|
| **BIS broad real effective exchange rates** (CPI-based, 2020 = 100), AU / XM / GB / NZ / US | **OK** (BIS stats API, `endPeriod=2024-12`) | 1994-01..2024-12, monthly | **Level 100 is an index reference, NOT a fair value.** It is multilateral, so foreign/US REER only approximates the bilateral RER. A modern download is a **revised vintage** (BIS revises weights and history). **Used only for signal magnitudes** in the power analysis |
| **OECD PPP (annual, PPP for GDP)** | **HTTP 403** from the OECD SDMX endpoint | - | Not bypassed. In any case PPP benchmarks are re-based with each ICP round, so a current download is not point-in-time |
| **Fed H.10 daily FX** (already in project: `outputs/v9/FX_H10_DAILY.csv`) | Existing | 1999-01..2022-09 | Public domain; market prices, not revised |
| **Project development candles** | Existing | 2022-10..2024-12 | Month-end bid closes complete the 1999-2024 FX path |
| **US CPI-U NSA** (BLS via FRED `CPIAUCNS`) | **OK** | 1990-01..2024-12 | Public domain |
| **Foreign CPI via FRED (OECD MEI)**: EA, GB monthly; AU, NZ quarterly | **HTTP 404** (series apparently discontinued on FRED) | - | Official national sources (Eurostat HICP, ONS, ABS, Stats NZ) were **not retrieved**. Their release lags and revision policies were not verified |
| **ALFRED vintage probe** (US CPI-U, vintage 2010-01-20) | Returned data | - | Not confirmed that the `vintage_date` parameter was honoured (the documented ALFRED API needs a key, not used). **Vintage availability unverified**. Foreign CPI vintage probe: 404 |
| **Fundamentals** for the adjusted value measure (productivity, export quality, NFA, output gaps) | Not retrieved | - | MSSS state real-time versions do not exist |

## Summary
- **Unadjusted value (5-year CPI-RER change):** inputs exist from official sources in principle. FX history is complete
  for 1999-2024. Foreign CPI still has to be retrieved from national statistics offices.
- **Fundamental-adjusted value:** not reconstructable.
- **OECD PPP:** blocked (403) and not point-in-time anyway.
