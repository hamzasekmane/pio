# QSMC v1.80 — Independent API Blocker Closure Verification

## Outcome-aware publication repair addendum — 2026-12-20

The findings below are the **historical independent-verification result**, not an assertion that the repaired APIs still expose the same gaps. The repair-start source is now explicitly checkpointed as `a8e63fbc8bb7ef90b0b563972ccdc1bb9e9e0d30`; it does not recreate the four missing commits. The separately executed repair commit is **`c3deeba68655039ae68c347bc599a2fc91a96aa7`**.

The payload-only publication overloads now fail closed; supported Analysis and direct Dashboard overloads require explicit outcomes. REJECTED/unknown outcomes veto publication, UNAVAILABLE payloads are ignored in favor of fresh labeled absence, and READY facts are validated before replacement. Snapshot schema 2 carries outcomes through Dashboard/Narrative/Chart validation. Peer readiness is derived from the current evaluation, not retained output. Prior display artifacts remain unchanged on failed preparation.

**Final repair result: 168/168 tests PASS**, including all previous 153 tests, the seven independent-verification tests and eight new adversarial repair tests. Reference harness, approximate static checker, Python compileall and whitespace checks also pass. The tested source tree remained unchanged during the final run.

| Independent finding | Current repair verdict |
|---|---|
| IV-1 — rejected retained V170 through direct publication | **PASS — host contract**: mandatory outcomes; rejected values veto; legacy builders fail closed |
| IV-2 — unavailable retained MTF republished as ready | **PASS — host contract**: unavailable input ignored; fresh labeled absence/neutral abstention; readiness cannot be inherited |
| Native runtime / complete native transactionality | **UNVERIFIED** |
| Historical four-commit provenance | **Still unresolved**; the new checkpoint is not those missing commits |

The two original adversarial regressions and their entire source file are unchanged. Both now pass through the fail-closed legacy guards. Additional adversarial tests exercise the supported APIs, same-time recovery, repeated rejection/absence, acquisition/publication failures, full output preservation and typed-view bypass attempts. Existing test assertions and the frozen policy artifacts were not weakened or regenerated.

**Authoritative repair evidence, complete call graph, exact commands/results, API migration rules and native limits:** [Outcome-aware publication repair](QSMC_v1.80_Outcome_Aware_Publication_Repair.md), with evidence under `tools/audit/evidence/outcome_publication_repair/`.

**Lifecycle remains BLOCKED / NOT STARTED. Native MQL5 remains UNVERIFIED.** The original source verification and its failed acceptance evidence are preserved below for auditability.

---

2026-12-20 · `arena/be515489-pio` · **original verification HEAD** `24f947cb8fd15015758adadda2ee9c1e59ee6346`

## Decision: DO NOT clear the lifecycle gate

The previous **153 tests independently pass**, but the stronger requested guarantee across **all publication paths is not established**. New acceptance regressions reproduce two payload/status separation gaps. The four claimed implementation commits cannot be resolved in this checkout. Native MQL5 remains **UNVERIFIED**.

This report supersedes the blanket closure conclusion in `QSMC_v1.80_API_Blocker_Closure.md`; that historical document and its evidence have been preserved unchanged. No Trigger Lifecycle, chart lifecycle, dashboard redesign, analytical-policy, Inputs, or execution changes were made during this verification.

| Blocker | Verdict | Independently established scope / outstanding issue |
|---|---|---|
| V170 direct and transitive allocation checks | **PASS — host/source contract only** | All eight reached resize sites and both peer-prefix copy sites reject injected failure without replacing caller output; same-input retry matches fresh output. Native allocation/assignment semantics not certified. |
| Explicit READY / UNAVAILABLE / REJECTED throughout publication | **FAIL — all-path acceptance** | Guarded live shell passes existing rejection/absence tests. Direct Analysis and compatibility Dashboard publication cannot receive the outcome and accept retained data following REJECTED. See IV-1. |
| Non-destructive MTF/acquisition | **PARTIAL** | Direct failure preservation and fresh partial-frame construction pass. A wholly unavailable evaluation retains an old aggregate, which direct publication accepts as ready. See IV-2. |
| RingDouble bounds, allocation and chronological order | **PASS — host/source contract only** | Structural checks, bounded arithmetic, failed resize/swap preservation, finite pushes, wraparound and independent FIFO checks pass. Native runtime and arbitrary memory-corruption recovery not certified. |

**PASS in this table is not a native release certificate. Overall four-blocker closure is NOT approved.**

## 1. Repository provenance — not the reported four-commit history

Executed inspection: branch, HEAD, short status, complete available history/reflog, and `git show --format=fuller --binary` for each claimed commit. Exact commands, exit codes and responses are in `tools/audit/evidence/independent_api_verification/initial_repository.json`.

| Claimed commit | Local result |
|---|---|
| `3bf5d5f` — V170 allocations | Does not resolve; `git show` exits 128 |
| `609dd57` — Context outcomes | Does not resolve; `git show` exits 128 |
| `48efddc` — MTF/acquisition | Does not resolve; `git show` exits 128 |
| `3cb426c` — RingDouble | Does not resolve; `git show` exits 128 |

The available history contains the base commit, not these four objects. Their existence/order/parentage and complete commit-specific diffs are therefore **UNVERIFIED here**. This is not a claim that they never existed elsewhere. No replacement commits were fabricated; no reset, checkout, branch switch, or worktree cleanup was performed.

Implementation, tests, and documents survive as a broad modified/untracked worktree. The full tracked delta against the available base is captured in `initial_worktree.patch` (2,181 diff lines; 194,625 UTF-8 bytes). It spans earlier Engine, registry, snapshot/view, numeric and diagnostic work as well as the four blockers. It cannot be attributed solely to the four claimed commits. Untracked additions, including ContextData/Outcome, Analysis/Snapshot and most audit tests, are not contained in that tracked diff; their initial content hashes are in `initial_sha256.json`.

`recorded_evidence_comparison.json` compares the four historical before/after artifacts with the inspected files. After-stage recorded source sets have respectively **6, 4, 1, 0** current hash differences. This is compatible with later cumulative changes, but cannot establish ancestry. Even Ring's matching recorded source set does not recover the missing commit object. Historical JSON logs are supporting records, not fresh execution or authenticated Git history.

`preservation_and_environment.json` establishes that all **130 initially hashed files remain byte-identical**, including existing source, tests, stubs, frozen policy data and prior closure report. This verification adds its own tests/evidence/report only. No production correction or implementation commit is claimed.

## 2. Files and paths actually reviewed

Core blocker implementations and complete available base-to-worktree blocker diffs:

- `Include/QSMC/QSMC_SvpV170.mqh`: input validation, every leaf call/eligibility branch, direct arrays, finite check, final assignment and bool adapter.
- `Include/QSMC/QSMC_ContextOutcome.mqh` and `QSMC_ContextData.mqh`: outcome constants, provider error classification, cutoff selection, validation, resize/copy/swap and count publication.
- `Include/QSMC/QSMC_SvpMTF.mqh`: Valid, StructureBias, BuildLevel/SetLevel, AggregateOutcome/Aggregate and three-/five-frame entry points.
- `Include/QSMC/QSMC_Buffer.mqh`: complete RingDouble class and adjacent Integrity/copy preflight interaction.

Transitive numeric/allocation checks: `QSMC_Math.mqh`, `QSMC_RatesValidation.mqh`, `QSMC_SvpCore.mqh`, and the V170 Session, Regime, Auction, Wyckoff, Delta, SMT, TimeCycles, Nodes, VolumeProfile, MO, Ctx, SmcX and Confluence headers. Strong, Tree, Decision and Narrative call sites were checked for diagnostic/final-authority separation; the frozen policy tests were rerun.

Publication/call-site audit: complete `Indicators/QSMC_SmcVpEngine.mq5`, `QSMC_Analysis.mqh`, `QSMC_AnalysisSnapshot.mqh`, Dashboard's snapshot and compatibility Build paths and validators; snapshot consumers in Narrative/Chart; direct callers in `Scripts/QSMC` and audit tests. The complete broad earlier feature patch is retained for provenance, **not certified as a new independent audit of every unrelated earlier change**. Complete diffs of absent commits cannot be reviewed.

Test bridge/evidence reviewed: `mql_subset_adapter.py`, `mql_shell_stubs.hpp`, `transaction_state_adapter.py`, the four focused blocker test modules, context evaluation/publication tests, `test_transaction_fault_matrix.py`, policy tests, and all four recorded blocker evidence JSONs. The existing ownership/commit-order map remains in `QSMC_v1.80_Transactional_Audit.md`; this report does not upgrade its native claims.

## 3. New blocking findings

### IV-1 — a rejected retained V170 payload can reenter direct publication

**Reproduction:** `IndependentAPIVerification.test_rejected_retained_v170_payload_cannot_reenter_direct_publication` in `tools/audit/test_independent_api_verification.py`.

1. Run the actual shell source through the existing host bridge to obtain a successful Engine/MTF/V170 state.
2. Reevaluate V170 with the weight-array resize forced to fail. Confirm explicit **REJECTED**, while the retained caller payload correctly keeps `valid=true`.
3. Pass that retained payload to direct `QSMC_Analysis::Build` and to `QSMC_Dashboard::Build(engine, mtf, v170, ...)`.
4. Both return success. Observed output: **`1 1 1 1`** = rejected / retained-valid / Analysis-published / compatibility-Dashboard-published. Required broader acceptance: `1 1 0 0`.

Relevant code: `QSMC_Analysis.mqh:11–19` accepts payloads without outcomes; `:45–49` infers context readiness from `v170.valid`; `QSMC_SvpDashboard.mqh:164–170` forwards to that same payload-only boundary. The comment saying not to reuse subfields when Evaluate failed is not enforceable from this signature.

**Scope distinction:** this intentionally exercises a consumer that does not propagate the returned outcome. It is **not** evidence that the guarded live `OnCalculate` path currently commits on this rejection. The prior closure document explicitly requires callers to honor outcomes. That narrower precondition works, but it does not satisfy the user's stronger all-publication-path acceptance, and the public compatibility publication API cannot carry the distinction. This is a publication contract gap, not a reason to destructively invalidate retained caller data.

### IV-2 — unavailable MTF evaluation can be republished with old readiness

**Reproduction:** `IndependentAPIVerification.test_unavailable_retained_mtf_aggregate_cannot_reenter_direct_publication`.

1. Obtain a successful five-frame aggregate.
2. Call three-frame EvaluateOutcome with all inputs absent. Confirm **UNAVAILABLE** and preservation of the previous aggregate, including previous ready levels.
3. Direct Analysis Build accepts it, publishes it and labels all five frames ready.
4. Observed **`1 1 1 1`** = unavailable / retained-H1-ready / published / published-MTF-ready. Required broader acceptance: `1 1 0 0`.

`QSMC_Analysis.mqh:29–34` copies the supplied aggregate/readiness and passes its bias to Engine.Decide without an outcome receipt. The reproduction establishes stale readiness; it does not assert that its neutral synthetic aggregate changed the final scenario. The same API accepts non-neutral aggregates, so outcome provenance is necessary to rule out stale voting generally.

Again, this is **not** a failure of EvaluateOutcome's preservation contract. Fresh scratch in `Evaluate5Outcome` and in the live shell correctly avoids stale votes. A new independent non-neutral partial-frame test proves missing levels are zeroed when a successful partial evaluation replaces an old full result. The gap is reuse at an alternate publication boundary after a wholly unavailable attempt.

### Required contract correction before lifecycle

Preserve non-READY outputs. Carry evaluation outcome/provenance to every publication entry point; veto REJECTED before views/commit, and construct explicitly unavailable fresh context rather than inferring current success from retained flags. Decide how legacy payload-only publication overloads are restricted/migrated. If retained last-known-good display is desired, it must be labeled and kept distinct from current evaluation votes/readiness.

This changes the public snapshot/publication contract, not merely a bounds check. **No speculative production fix, destructive output clearing, hidden global failure latch, analytical-policy change, or weakening of the two red tests was applied.** The S1 contract boundary requires explicit resolution; Decision A/Engine authority is already settled and is not reopened. There are no correction commits to certify.

## 4. Detailed safety findings under the existing guarded contracts

### V170

- Exact resize checks precede all direct prefix/bias/weight indexing. Prefix copies require exact counts. A local zeroed snapshot prevents leaf partial writes from reaching the caller; final result replacement occurs only after the finite/narrative checks.
- Independently injected **each reached resize invocation by ordinal**, not by presumed type/size alone: primary prefix, peer prefix, TimeCycles result, Nodes histogram, VolumeProfile histogram, SmcX feature ranges, bias array, weight array = **8 resize sites**; also both peer-prefix copies = **2 copy sites**. Eight resize invocations do not mean eight native allocations: the TimeCycles target is a fixed MQL array, modeled as a vector here. Each rejected, preserved the full logical output signature and recovered to fresh output on retry.
- Existing shell tests additionally cover inner histogram/feature/hour failures and full committed logical-state invariance. No cleanup frees caller-owned output on failure; local workspaces fall out of scope.
- Short history/zero ATR is UNAVAILABLE. Insufficient optional windows, no volume/flat profile, missing prior day/SMT alignment and all-neutral confluence remain optional absence. Eligible leaf failures reject. Auction UNKNOWN with a successfully computed ratio is not incorrectly made fatal.
- No native proof of fixed `hours[24]` resize behavior, string allocation, implicit assignments, or every floating-point input is supplied.

### MTF and acquisition

- Scalar StructureBias does not alter output before completing validation/calculation. BuildLevel, AggregateOutcome and three-/five-frame evaluation replace only on READY. Early bounds/swing-sum checks use safe arithmetic.
- New invalid-late-record checks independently reject each of the **five** frame positions, preserve the whole old aggregate and allow identical-time correction/retry.
- New partial reconstruction starts with real bullish staircase frames, then removes D1/H1/M5. Missing old non-neutral frames are cleared in the fresh successful result; present frames retain the approved neutral-abstention/unanimity policy.
- Acquisition stages CopyRates, checks returned count and timestamp order, selects only bars closed by the supplied cutoff, validates the entire selected payload, and checks exact resize/copy and ArraySwap before replacing output/count. Unselected open/future bars are not consumed as analytical OHLC facts. This is validation of consumed data, not certification of provider behavior.
- New error matrix checks `0,4301,4302,4401,4403,4405` as UNAVAILABLE, and `4004,4003,9999` as REJECTED, with full rates/count preservation and recovery. Invalid request counts include signed extremes. Existing regressions cover failed resize/short copy/swap and cutoff recovery.
- `QSMC_MTF::Valid` checks enum/range shape, not a complete provenance/semantic certificate: it does not prove ready implies positive bars/time or aggregate consistency/freshness. Existing hand-seeded vote tests even use zero metadata with ready flags. Passing this validator cannot repair IV-2.
- Legacy bool/count/void adapters are intrinsically ambiguous. Their preservation does not authorize treating retained payload as the current attempt's successful result.

### RingDouble

- ValidState bounds capacity to **65,536**, checks exact backing size and head/count ranges; partial rings require `head==count`, while full rings permit wraparound. Default uninitialized state is accepted only with empty backing/head/count.
- TryInit allocates/initializes scratch then checks swap before updating scalar state. Failed initialization and first-push default initialization retain old logical/backing state in the bridge. Successful reinitialization resets records; corrupt structural state can be replaced by an explicit successful init.
- TryPush checks finite input and structural validity before indexing. Increment branches cannot exceed the bounded capacity. TryAt checks index/state and the selected record before replacing its scalar output.
- With these invariants, `head-count` is bounded; one wrap and the split `until_wrap` calculation keep every resulting index in `[0,cap)`. No signed-overflow-prone four-term modular expression remains.
- Existing cases exercise invalid capacities/indexes, singleton/full/empty, structural corruption, failed resize/swap and thousands of wraps. New deterministic pseudo-random data is checked against an **independent deque FIFO**, including maximum capacity, invalid pushes, random reads and every final stored record.
- ValidState is structural, not a scan of every live record. Selected nonfinite records are rejected on read; arbitrary private-memory corruption and implicit native class-copy/assignment failures are not certified. The resource ceiling is an auxiliary bound, not a new analytical input/default.

## 5. Test independence and available pre-fix evidence

Historical immediate-pre-fix commit objects are unavailable. To avoid fabricating a red/green history, an archive of the **available base** was extracted to a temporary directory, with current test/bridge tooling copied there; the working branch/source were not switched or modified. Eight selected old tests ran: **7 FAIL, 1 PASS**. Exact selection/log is in `available_base_checks.json`.

- **Actual runtime assertion failures against the older base:** Ring nonfinite push; MTF StructureBias preservation; SetLevel preservation; three-/five-frame preservation.
- **Source/API-presence failures, not runtime safety proofs:** the two V170 allocation guard assertions and the explicit-outcome presence assertion. Unsafe allocator OOB was deliberately not executed.
- Ring wrap/order already passes on that base; it is a preservation test, not evidence that the closure fixed wraparound.
- This available base predates multiple other changes. These runs do **not** establish minimality, exact immediate-pre-fix behavior, or authorship/order of the absent commits.

The new ordinal fault test is less coupled to allocation-size assumptions than the old type/size hooks. It still covers only paths reached by its fixture, not every possible allocator/native failure. The FIFO oracle is independent of Ring's index expression. The new publication tests deliberately cross the shell guard boundary missed by existing tests.

Remaining weak coverage: bridge primitives return configured failures, rather than experiencing native memory pressure; finite signatures cover logical fields, not padding/spare slots/native allocator state; hand-built MTF/published structs are not proof of semantic integrity; current manual V170 signatures need maintenance if its schema changes. No false claim of mutation-testing every guard or exhaustive input enumeration is made.

## 6. Commands, results and preserved policy

Evidence directory: `tools/audit/evidence/independent_api_verification/`.

| Command | Independent result |
|---|---|
| `python3 -m unittest discover -s tools/audit -p 'test_*.py' -v` before adding independent tests | **153/153 PASS**, exit 0; `baseline_checks.json` |
| `python3 -m unittest discover -s tools/audit -p test_independent_api_verification.py -v` initial six-test challenge | **4 PASS / 2 FAIL**, exit 1; `adversarial_checks.json`; raw output in `adversarial_observations.json` |
| `python3 -m unittest discover -s tools/audit -p 'test_*.py' -v` with all seven new tests | **160 run: 158 PASS / 2 FAIL**, exit 1; `final_checks.json` (178.942 s). The two failures are IV-1 and IV-2; all prior 153 tests still pass. |
| `python3 tools/audit/qsmc_reference_harness.py` | Exit 0 in baseline and final run; final **179 Engine reference checks pass / 0 fail** |
| `python3 tools/audit/mql5_static_check.py` | Exit 0; **88 files, 309 definitions, 1,466 arity checks, 183 ambiguous skips, 0 reported failures** |
| `python3 -m compileall -q tools/audit` | Exit 0 |
| `git diff --check` | Exit 0 |

An intermediate full run with the original six new tests was **159 run, 157 pass, 2 fail**, retained separately as `final_checks_159_intermediate.json`; it is not mislabeled as the final seven-new-test run. The first seven-new-test run had **160 run / 3 failures**, retained as `final_checks_160_fixture_error.json`: the new staircase fixture accidentally gave adjacent peak bars identical highs and therefore did not establish its required bullish initial condition. Its own OHLC fixture was corrected to use asymmetric up/down wicks; no production source or existing test was changed. The corrected focused seven-test run is **5 PASS / 2 FAIL**, retained in `adversarial_checks_seven.json`. The two acceptance failures are ordinary test failures, not skipped or expected failures. There were no removed, loosened or edited existing tests.

The frozen policy suite independently compares all **405 Engine outcomes**, checks **54 legal vectors** and preserves all **24 Tree/Engine disagreements** as diagnostics. Both policy JSON files are unchanged from initial capture; neither was regenerated. The 14 input declarations/names/defaults exactly match the available base, including `ApproachDistancePoints=20`. Engine.Decide/Assemble remains the sole final authority and confirmed-trigger contribution remains **0**. No production source was changed in this verification, and no execution API was added.

## 7. Host versus native and transactionality limits

**VERIFIED:** the executed host results and inspected guarded source contracts, within their explicit preconditions. **REFUTED:** the stronger claim that all callable publication paths enforce outcome distinction. **UNVERIFIED:** missing commit provenance and native compile/runtime/visual/performance/full transactionality.

The bridge translates actual MQL source to C++17 and uses vectors for both dynamic and fixed MQL arrays. It supplies mock CopyRates/error/time/series/chart/alert behavior and replaces ZeroMemory with C++ value initialization. Its ArraySwap and class/string/struct behavior are not the MQL VM. C++ warnings are not native MetaEditor diagnostics. Static checking is approximate and has 183 ambiguous skips. Python/reference results alone never establish native correctness.

The existing transaction-fault matrix still passes for the live shell's checkpoints, Engine's 19 mapped non-store fields, stores/IDs/counters/clocks, Integrity tail, context and observable shell/view mock state, including same-time retry, repeated input and rebuild. Source preflight orders Engine/Integrity checks before bounded copies. This is not atomic rollback of native string/struct assignment, fatal interruption/OOM, native backing storage, provider caches/GetLastError/history loading, Comment/Alert/Print/chart queues, or external side effects. The final commit block and postcommit chart rendering remain outside a proof of complete native atomicity. Output aliasing/concurrent mutation is not certified.

No MetaEditor/terminal/Wine executable was found on PATH and no actual terminal compile/run logs were supplied. All **44 native scripts** and the indicator remain unverified. Known fixture/schema concerns cannot be erased by a host pass.

### Required native evidence (not executed here)

1. Install Include/QSMC, indicator and all 44 Scripts/QSMC files into the matching MQL5 tree; compile indicator and each script with MetaEditor, retaining logs and requiring **0 errors / 0 warnings**.
2. Run every script and inspect each FAIL, not only the final summary. Resolve fixture/schema problems without weakening production validation.
3. Exercise dynamic/fixed array and failed copy/swap/assignment behavior; feed absence versus malformed/resource error; closed-cutoff acquisition; corrected same-timestamp retries and repeats/rebuilds. Retain Experts/Journal logs.
4. Perform visual, multi-instance, reinit/cleanup checks and XAUUSD/BTCUSD M5 1,500-bar timing checks: recompute <50 ms, reevaluate <5 ms. Host timings are not substitutes.

## 8. Next task / stop boundary

**Do not begin Trigger Lifecycle.** Resolve the outcome-aware publication/legacy API contract behind IV-1/IV-2, demonstrate these red regressions turning green through the smallest approved correction, rerun the complete unchanged prior suite and frozen policy checks, and commit that correction independently. Recover/verify the claimed Git objects or explicitly establish a new reviewed provenance chain without pretending these missing commits are present. Native acceptance remains an additional separate gate.

No new analytical features, scoring, lifecycle changes or production corrections are bundled into this independent audit.
