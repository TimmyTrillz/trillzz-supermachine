---
name: trillzz-shared-registry
description: Cross-project TRILLZZ mechanism registry (Sonnet + True Opus + Arena); owner approved reading it 2026-11-26; check before any new gate
metadata:
  node_type: memory
  type: reference
  originSessionId: 179cea08-4644-4873-a3f2-48731fe2743b
  modified: 2026-11-26T13:45:54.844Z
---

The shared registry is at `C:/Users/joshp/Downloads/TRILLZZ_SHARED_REGISTRY/`. Start with README.md, then MECHANISMS.csv and DO_NOT_RETEST.csv.
- The Sonnet session built it on 2026-11-26.
- The owner approved this session reading it in chat on 2026-11-26. That is an exception to the standing rule against opening Sonnet or sibling folders, and it covers the registry folder only, not Sonnet's own workspace.

As of 2026-11-26: 67 executed tests, 55 mechanisms, 37 closed, 0 validated.

ID scheme:
- True Opus IDs carry the prefix TOP-, Sonnet's SON- and Arena's ARN-.
- Master mechanism IDs are M01-M59; new ideas get M60+.
- To add an idea, rebuild with `python -I build_shared_registry.py` in that folder.

**Why:** IDs collide across projects (S001-S020, X1, X3), and several mechanisms were tested twice.

**How to apply:**
- Before freezing any new hypothesis, look up its mechanism. If it is in DO_NOT_RETEST.csv, a new parameter set is not a new idea.
- Corrections I sent to its author:
  - True Opus S-series used C07, but the G1-G3 and X1E gates used C14.
  - TOP-X3E is JPY/CHF vs AUD/NZD/CAD, which the registry maps loosely to M23.

Related: [[trillzz-opus-duel-progress]]
