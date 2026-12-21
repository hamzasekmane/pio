# Native compile feedback — reserved identifier and datetime conversion

## Supplied evidence and scope

The user supplied a MetaEditor listing for `QSMC_SmcVpEngine2.mq5` with **5 errors,
1 warning**. The repository entry point is
`Indicators/QSMC_SmcVpEngine.mq5`; both use the reported shared include files.
No duplicate/renamed indicator is added just to match a local filename.
The MetaEditor/terminal build was not supplied.

The native failure is real compiler feedback, not a host-mock result. The five
errors cascade from one local identifier in `QSMC_SignalRegistry.mqh:115`:
MQL5 reserves `input` as a global declaration modifier. C++ permits that name,
so prior bridge success did not catch it.

The warning in `QSMC_SvpChart.mqh:13` concerns implicit conversion of
`asof + delta` (a long expression) back to datetime.

## Minimal correction

- Rename the wrapper-local `SAnalysisSnapshot input` to `evaluation` and change
  its references. The typed Update call and all facts passed to it are identical.
- Keep the existing signed-time overflow check and make the conversion explicit:
  `end=(datetime)(asof+delta)`. No arithmetic, expiry, zone or chart policy changes.
- Add a targeted noise-stripped brace-scope check to the approximate static
  checker: local/class/namespace uses of the reserved `input` token fail. Valid
  global inputs and occurrences inside comments/strings are unaffected. This is
  not a full MQL keyword parser or native compiler replacement.

There are no changes to the indicator's 14 Inputs/defaults, Engine/Decision/Tree
policy, trigger scoring, publication outcomes or analytical behavior.

## Regressions and exact evidence

`tools/audit/test_native_compile_feedback.py` adds five tests covering:

1. rejection of the exact reserved local name, a primitive-name variant and an
   illegal local input declaration;
2. acceptance of global inputs and comment/string noise;
3. absence of the reserved name from executable Registry source;
4. equivalence of scalar-wrapper and typed snapshot updates, including repeat;
5. explicit datetime conversion plus normal, exact signed-boundary, overflow,
   zero/negative extension and historical-zone arithmetic behavior.

`tools/audit/evidence/native_compile_feedback/before.json` retains the red run
(two tests pass; three tests fail, with five failing assertions including the
parameterized checker cases). `after.json` records the unchanged five tests
passing. `diagnostics_and_scope.json` records the user diagnostics, actual branch/
base, source hashes and missing local native tools. `full/checks.json`,
`full/tested_sha256.json` and `full/stability.json` retain the first cumulative
run: 195 tests, 39 error records caused by the unavailable original baseline
Git object in the historical provenance tests (not C++ compile errors). No test
was skipped or weakened. Fetching the actual existing object with
`git fetch --no-tags origin 24f947cb8fd15015758adadda2ee9c1e59ee6346`
restored that dependency without changing the branch or worktree. The 12
provenance tests then passed. `full_after_history_fetch/` is the authoritative
final rerun and pins the exact corrected implementation.

Final cumulative result: **195/195 host tests PASS** in **242.925 seconds**,
including the frozen 405 Engine cases. Reference harness: **179 PASS / 0 FAIL**.
Static checker: **90 files / 324 definitions / 1,556 arity checks / 200 ambiguous
skips / 0 failures**. Python compileall and diff whitespace checks exit 0. All
**143** pinned inputs stayed unchanged throughout the final run. All **40**
existing test modules and indicator/authority/frozen-policy files are unchanged
(`preservation.json`).

No previous test assertion was weakened or removed. Old evidence/manifests are
historical and are not regenerated to match changed source.

## Native status and recompile instructions

No MetaEditor, MT5 terminal or Wine executable is on PATH here. **Native compile
success after this correction is still UNVERIFIED**, as are actual runtime,
visual and native performance acceptance. The provided listing demonstrates the
pre-fix failure; it does not verify the corrected source.

Copy the corrected `Include/QSMC/QSMC_SignalRegistry.mqh` and
`Include/QSMC/QSMC_SvpChart.mqh` into the terminal data folder's
`MQL5/Include/QSMC/`, replacing the old copies, then recompile the main indicator
(or the local `QSMC_SmcVpEngine2.mq5` that includes the same headers). Retain the
complete new compiler log and build number. These changes address the supplied
five errors and one warning; additional native findings, if any, must be handled
from that new log rather than assuming a zero-error result.
