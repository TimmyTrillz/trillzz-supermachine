---
name: trillzz-closeout
description: End-of-batch close-out for TRILLZZ FX research - run tests, append the trial ledger, update FINAL_STATUS and MODEL_ID, rebuild the shared registry, write checkpoint hashes and a verified handoff zip, then report WHAT DONE / VERIFIED / BLOCKED / NEXT. Use when a TRILLZZ batch, gate round or milestone is finished, or the owner asks to "wrap up", "checkpoint", "make a handoff" or "close the batch".
---

# TRILLZZ batch close-out

Do the steps in order. Stop and report if any step fails; never skip one silently.

## 1. Tests
```powershell
python -m pytest -q tests -p no:cacheprovider
```
Record the exact counts (e.g. "192 passed, 5 xfailed"). New code in this batch needs new tests. A failing test is
reported, never deleted or loosened.

## 2. Ledger (append-only)
Append every attempted config, gate and variant of this batch to `outputs/TRIAL_LEDGER.csv`, failed ones included.
Never rewrite earlier rows; corrections are new rows that reference the old ones.

## 3. Status files
- `outputs/FINAL_STATUS.md` / `outputs/UPDATED_FINAL_STATUS.md`: archive the old copy to
  `outputs/archive_pre_<label>/` first, then update. Lead with the verdict in plain English.
- `outputs/MODEL_ID.md`: append a section for this batch: model ID from the system prompt, working directory,
  UTC timestamps, any model change, subagents used, files written. Note that `/status` must be checked by the owner.

## 4. Shared registry
If the batch tested or gated any mechanism, add it to
`C:/Users/joshp/Downloads/TRILLZZ_SHARED_REGISTRY/build_shared_registry.py` (prefix `TOP-`, next master ID M61+ for a
genuinely new mechanism) and rebuild:
```powershell
cd C:\Users\joshp\Downloads\TRILLZZ_SHARED_REGISTRY; python -I build_shared_registry.py
```
Report the new headline counts (executed / closed / validated).

## 5. Checkpoint + handoff zip
From the project root:
```powershell
python -I $env:USERPROFILE\.claude\skills\trillzz-closeout\scripts\handoff.py <LABEL> --dry-run
python -I $env:USERPROFILE\.claude\skills\trillzz-closeout\scripts\handoff.py <LABEL>
```
`<LABEL>` is short and unique (e.g. `COT_GATE`). The script writes `outputs/CHECKPOINT_<LABEL>_SHA256.txt` and
`HANDOFF_TRILLZZ_TRUE_OPUS_<LABEL>_<date>.zip` + `.sha256`, excludes raw data/ticks/MT5 chunks/literature/images and
earlier zips, then extracts to a temp folder and re-verifies every hash. It refuses an existing label.

Housekeeping: only the latest 2 handoff zips need to stay in the project root. Offer (never do without a yes) to move
older ones to `Downloads\TRILLZZ_ARCHIVE\`.

## 6. Memory
Update the project memory file (`trillzz-opus-duel-progress`) with a short dated entry for the batch:
verdict, sealed SHA prefix, test count, next step. Keep it terse.

## 7. Report to the owner (short, in chat)
```
WHAT DONE:  ...
VERIFIED:   tests N passed + 5 xfailed; seal <sha8>; handoff verified from clean copy
BLOCKED:    ... (name the owner decision or data needed)
NEXT:       one recommended step
```
