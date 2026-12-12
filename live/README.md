# Live research mirror (read this first)

This folder is an hourly-refreshed mirror of the whole "trading bot" project: the goal is a bot that passes a $5,000 FundedNext Stellar Lite challenge, using free data only.

- `STATUS.md` — what each search thread is doing right now, near-misses, and what's next. Start here.

The project's working threads (use these exact names):
  - "Search A: simulator audit and trend/carry" — audits/fixes the challenge simulator, slow trend and carry. Files in `strategy-research/search/` and `shared/`.
  - "Search B: stock gap validation" — validates the stock gap-continuation idea. Files in `strategy-research/higher-risk/`.
  - "Search C: M80, macro data and portfolio" — M80 reversal, free macro-surprise data, near-miss portfolio. Files in `strategy-research/thread-c/`.
  - "Mirror: ChatGPT live status branch" — keeps this branch updated hourly.

- `memory/` — the project's working notes. `strategy-learnings.md` is the full log of every batch tested and why it failed or looked promising; `fundednext-rules.md` has the challenge rules; `research-data-and-costs.md` has costs, data sources and risk limits; `forward-shadow.md` covers the paper-only forward test.
- `strategy-research/` — all code, pre-registrations (PREREG_*.md, sealed with SHA256 in PREREG_SHA256.txt), trade ledgers and results. Subfolders: `search/` (Search A), `higher-risk/` (Search B), `thread-c/` (Search C), `shared/` (challenge simulator, forward tracker).
- Raw M15 price CSVs (~300 MB) are not included; `strategy-research/RAW_PRICE_FILES_NOT_INCLUDED.csv` lists them.

Status so far: about 71,000 strategy variants tested, 0 validated. Several near-misses are being retested on fresh data. Nothing trades live.
