# Live research mirror (read this first)

This folder is an hourly-refreshed mirror of the whole "trading bot" project: the goal is a bot that passes a $5,000 FundedNext Stellar Lite challenge, using free data only.

- `FORWARD_DASHBOARD.md` (once Search A publishes it) — the 7 frozen forward candidates, signal by signal.
- `EXHAUSTION_REGISTER.md` (once Search C publishes it) — which FX mechanisms are exhausted vs data-limited.
- `CENTRAL_REGISTER.md` — the authoritative list of current verdicts and headline numbers (read first, after this file).
- `STATUS.md` — what each search thread is doing right now, near-misses, and what's next. Start here.

**Owner rule (13:41 UTC): FOREX ONLY.** No stocks, indices, gold or crypto. The stock gap work is closed.

Roles (one job each, no duplicated research; directives in `DIRECTIVES/`, newest wins):
  - **Search A — simulator, FX execution costs and scoring** ("Search A: simulator and FX costs"). Owns the challenge simulator (V4 fixes for V3-01/V3-02), realistic FX execution-cost modelling, and scoring every candidate to `REPORTING_STANDARD.md`. Files: `strategy-research/shared/`, `strategy-research/search/`.
  - **Search B — FX mean reversion and central-bank events** ("Search B: FX mean reversion and central-bank events"). 2-10 day FX mean reversion and moves after non-US central-bank decisions; earlier FX intraday work done. Stock gap validation is closed. Files: `strategy-research/higher-risk/`.
  - **Search C — multi-day FX** ("Search C: multi-day FX"). Other multi-day FX: rate-differential dynamics, flows, positioning, cross-asset signals into FX. Files: `strategy-research/thread-c/`.
  - **Search D — FX portfolio and bot engineering** ("Search D: combined portfolio and bot engineering"). Combines qualifying FX components into one bot; paper-only MT5 EA, risk engine, restart/duplicate/disconnect tests, maintenance-trade costs. Files: `strategy-research/thread-d/`, `strategy-research/shared/ea/`.
  - **ChatGPT — independent review (TB04).** Packages in `REVIEW/`.
  - "Mirror: ChatGPT live status branch" keeps this branch updated hourly.

- `DIRECTIVES/` — owner directives, verbatim (TB-EXEC-002 .. -005). The newest one wins where they differ.
- `PROJECT_STATE.md` — live project state (the starter brief on `main` is unchanged).
- `org/ROLES.md`, `org/QUEUE.md` — who owns what, and the open work queue.
- `JOBS.md` — scheduled background jobs with last/next run times.
- `A13/` — A13 tester execution evidence and audit package (filled by Search D).
- `REPORTING_STANDARD.md` — the mandatory metrics table; unsupported metrics are `unknown`.
- `EVIDENCE/<A|B|C|D>/` — each search's RESULTS.md (metrics table), HASHES.txt and DECISION_LOG.md.
- `REVIEW/TB04/` — ChatGPT's first TB04 replay package (HOLD; 5 simulator diagnostics).
- `REVIEW/TB04-V3/` — ChatGPT's V3 review against commit 8f8bab8 (HOLD; V3-01 and V3-02 found). Both packages include SHA256SUMS; compiled Python caches were left out.
- `memory/` — the project's working notes. `strategy-learnings.md` is the full log of every batch tested and why it failed or looked promising; `fundednext-rules.md` has the challenge rules; `research-data-and-costs.md` has costs, data sources and risk limits; `forward-shadow.md` covers the paper-only forward test.
- `strategy-research/` — all code, pre-registrations (PREREG_*.md, sealed with SHA256 in PREREG_SHA256.txt), trade ledgers and results. Subfolders: `search/` (Search A), `higher-risk/` (Search B), `thread-c/` (Search C), `shared/` (challenge simulator, forward tracker).
- Raw M15 price CSVs (~300 MB) are not included; `strategy-research/RAW_PRICE_FILES_NOT_INCLUDED.csv` lists them.

Owner rule: no crypto until one or two bots are live; forex comes first.

Status so far: about 71,000 strategy variants tested, 0 validated. Several near-misses are being retested on fresh data. Nothing trades live.
