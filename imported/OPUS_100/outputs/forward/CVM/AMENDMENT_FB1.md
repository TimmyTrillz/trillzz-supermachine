# Amendment FB1 to the CVM demo forward test (disclosed), 2026-11-27

- **Owner instruction (in chat):** "Fix the bug as a disclosed amendment: add #property tester_file … recompile … re-run the 600/600 risk and 587/587 selection vectors, record the new build hash".
- **Bug:** found by the True Opus session's 2024 Strategy Tester run (`tester_2024/RESULT.md`). The EA declared no `tester_file`, so MT5's Strategy Tester never gave it `cvm_inputs.csv`. It logged `inputs_loaded=0` and went flat in all 12 months (its sealed safety behaviour).
  - **Live and demo charts are not affected:** there the EA reads the terminal's own `MQL5\Files`.
- **Change:** one line, `#property tester_file "TRILLZZ_OPUS\forward\CVM\cvm_inputs.csv"`, plus the version moved 1.00 → 1.01 and a comment. **No trading rule, risk rule, input or setting changed.**
- **Checks:**
  - recompiled with 0 errors and 0 warnings;
  - MT5 test vectors re-run: **risk v5 600/600, CVM selection 587/587** (`mt5_tests_FB1/`).
- **Build hash:**
  - old (sealed plan `31f796ed`): `678b0116…`
  - **new: `ab139ef8d57e4165007fabc72e815947bbec6e08031fe5e62c32140eb6ef062e`**
  - full list in `CVM_FWD_BUILD_SHA256_FB1.txt`.
- **Effect on the sealed forward plan:** the plan's "EA = sealed build" check now refers to the FB1 hash. The original build list is kept unchanged.
