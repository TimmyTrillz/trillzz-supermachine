# Independent reviewer note: EMOM sealed prereg (thread C, 2026-12-12)

Owner authorisation: trillz approved the single sealed run on a decision card, 2026-12-12 11:51 UTC.
Reviewer: thread C Claude session. It did not write the prereg or the runner (Codex, branch codex/bot3-emom @ ff66418).

Checked before the run:
- Prereg SHA-256 matches the seal ABE369B3...8D747.
- MANIFEST.csv SHA-256 is a207c31c...b56a6. All 59 series files match their manifest hashes (0 mismatches).
- The swap export matches the expected hash 3ec94c19....
- Runner unit tests: 29/29 pass.
- Signals: monthly macro data is used 3 months after observation; quarterly data at quarter-end + 3 months. Lookback values are taken
  "as released". USD is excluded. Weights are dollar-neutral. A signal at a close only affects later days.
  No look-ahead found beyond the disclosed use of revised (not vintage) data.
- Not in lanes A or B: this is a macro-fundamental cross-sectional FX signal.
Readiness: READY.
