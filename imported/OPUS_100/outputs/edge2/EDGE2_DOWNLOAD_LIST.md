# Edge #2 locked replay: download list for OWNER APPROVAL (nothing downloaded), 2026-11-27

- **Owner decision (in chat):** "OWNER_OVERRIDE_DESCRIPTIVE_REPLAY". It is one locked replay, accepted as-is; it can never be called validated and cannot go to the demo on its own.
- **Checks so far:** read-only header requests and pages only. **No file has been opened or downloaded.**

| # | File | Exact URL | Size | Licence (as read) | Notes |
|---|---|---|---|---|---|
| E1 | World Bank "Pink Sheet" monthly historical prices | https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/CMO-Historical-Data-Monthly.xlsx | **not stated** by the server (streamed; typically about 1–2 MB) | "Data Access and Licensing" link → CC BY 4.0 expected, **not confirmed** on the page | Last modified 3 Nov 2026. **Not confirmed that it contains gold or that it starts in 1960.** First check after download: the gold column must exist and the data must start ≤ 1971, otherwise STOP. **These are monthly AVERAGE prices, which smooth the series:** momentum and stop checks on gold will be biased (disclosed) |
| E2 | FRED NIKKEI225 (daily close) | https://fred.stlouisfed.org/graph/fredgraph.csv?id=NIKKEI225&coed=2024-12-31 | not stated (estimate about 0.4 MB) | Nikkei, "Copyrighted: Citation Required"; downloading for research is allowed, redistribution needs Nikkei's permission | Cut at 2024-12-31; no 2025–26 prices |
| E3 | FRED NASDAQCOM (daily close) | https://fred.stlouisfed.org/graph/fredgraph.csv?id=NASDAQCOM&coed=2024-12-31 | not stated (estimate about 0.3 MB) | Nasdaq, "Copyrighted: **Pre-Approval Required**". FRED allows only **non-commercial educational or personal use**; other uses need Nasdaq's permission | Personal research is fine. Using it for a commercial trading product would need Nasdaq's permission. Cut at 2024-12-31 |
| — | Financing rates (already on disk, no download) | `DATA_EXT/fred_20261126/IR3TIB01USM156N.csv` (US, from 1964) and `IR3TIB01JPM156N.csv` (Japan, **from 2002 only**) | — | OECD, citation required | Nikkei financing before 2002 has no JPY rate on disk; the pre-registration will state the fallback (US rate) as a disclosed limitation |

- **Total:** probably under 3 MB.
- **Unconfirmed until opened:** the World Bank file's gold coverage and licence.
- **Folder:** a new `DATA_EXT/edge2_20261127/`, hashed and read-only. Both FRED files are cut at 2024-12-31.

**To approve, reply:** "approve E1–E3". You may drop E1 (gold) if you want to avoid the monthly-average bias; the replay would then be Nasdaq + Nikkei only.
