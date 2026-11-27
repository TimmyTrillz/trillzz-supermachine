---
name: always-send-next-prompt
description: "User wants every completed turn to end with a ready-to-paste next prompt for the TRILLZZ research, plus a plain-English explanation of what it asks for"
metadata:
  node_type: memory
  type: feedback
  originSessionId: 02da4306-8f8c-4deb-afab-67b72b1df916
  modified: 2026-11-26T21:15:02.231Z
---

After finishing each request in the TRILLZZ trading-research work, end with a ready-to-copy "next prompt": a fenced block the user can send as-is, describing the next highest-value step. Also save it to outputs/NEXT_PROMPT.md. Above the prompt, ALWAYS explain in plain English what it asks for.

**Why:**
- The user said "every time I send a prompt and you do what's needed, always send me the next prompt", and drives the project by pasting prompts.
- On 2026-11-26 they added "always explain as well what the prompt is asking for". They are not a quant and get lost otherwise.

**How to apply:**
- Keep the prompt honest: pre-registration, C14 costs, ACCOUNT_C v4 limits, no 2025-26 data, no live trading.
- Limit it to one bounded step.
- Keep the explanation simple, with no jargon.

See [[trillzz-project-state]].
