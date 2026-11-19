# What YOU (the owner) need to do — beginner steps

No programming needed. Nothing here costs money, places trades or connects to a broker.

## Step 0 — The single most useful thing right now (from Issue #3)
Provide **one** development-period bid/ask price export for one symbol (AUDUSD is ideal), **plus** that broker's symbol specification for the same symbol. The specification is the "Specification" window in MT4/MT5: right-click the symbol in Market Watch → Specification → screenshot it or copy every line. Make sure no login or password appears. Everything else in Step 1 can come later.

## Step 1 — Put your original files somewhere Claude can read them (most important)
The repository has **no price data, no R21 files and no MT4/MT5 logs**, so no research can be rerun yet.

Gather, **without editing or renaming them**:
- the R21 original ZIP (and any R21 source / trade ledger files)
- `TRILLZZ_R21_RECOVERY_GATE_20261118.json`
- the AUDUSD October 2026 quote export
- the TRZ_RESEARCH_R01 archives
- any MT4/MT5 Strategy Tester reports, journals/logs and `.set` files
- a broker **symbol specification** export or screenshot for each symbol (contract size, minimum lot, lot step, tick size, tick value, account currency)

Before uploading, check: (a) the files contain **no passwords, account logins or personal ID**; (b) your data licence lets you share them with Claude and Codex.

**Small files (each under 25 MB) — upload through GitHub in your browser:**
1. Go to github.com and open your `trillzz-supermachine` repository.
2. At the top, click the branch dropdown (it says `main`) and choose `claude/confident-goodall-lmch4u`.
3. Click **Add file** → **Upload files**.
4. Drag the files in. Please put them inside a new folder by typing `originals/` in front of each name in the upload box, or just upload them and tell Claude.
5. At the bottom, write a short message like "Original R21 files, unmodified", choose **Commit directly to the claude/confident-goodall-lmch4u branch**, and click **Commit changes**.

**Large files (over 25 MB, for example the 3.3-million-row AUDUSD file):** do **not** force them into GitHub. Tell Claude in chat how big they are. Claude will suggest a safe route, for example compressing to ZIP first or storing only hashes plus a small sample.

## Step 2 — Restore the missing `.gitignore` — DONE
Done on 2026-11-19 (commit `0a5c212`), and the hash matches the original. Thank you.
Note: `.gitignore` tells git to skip `*.log` files. If you upload MT4/MT5 log files through the GitHub website they will still upload. If git ever skips one, tell Claude and we'll record its hash instead.

## Step 3 — Make one decision (written, in chat)
The internal safety caps ($1,000 max position, $12.50 risk per trade, $50 daily loss) are stricter than FundedNext's. Under them, the $400 phase-1 target equals 40% of the biggest position allowed, so even a genuine edge would take hundreds of trades. Claude will **not** change these caps. Tell Claude one of:
- "Keep the caps; research only", or
- "I want a written risk analysis of alternative caps before deciding."

## Step 4 — Tell Claude which platform your account uses: MT4 or MT5
You can see this in the FundedNext dashboard or your account email. Just reply "MT4" or "MT5".

## Step 5 — Review, don't merge
Claude's work is on branch `claude/confident-goodall-lmch4u`. Nothing has been merged into `main`. When you are ready, ask Claude to "open a pull request" so you (and Codex) can review it. Click **Merge** only after the review.

## Things you should NOT do yet
- Do not buy any challenge, EA add-on or VPS: there is no proven strategy.
- Do not give Claude or Codex your broker login or passwords.
- Do not run any EA on a live, evaluation or funded account.
