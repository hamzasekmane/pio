# QSMC v1.80 — Final Publication Contract Acceptance Audit

2026-12-20 · branch `arena/be515489-pio` · analysis-only

## Decision: acceptance BLOCKED — do not open Trigger Lifecycle design yet

**Repository-integrity acceptance fails in the actual checkout.** The source survives, but HEAD is `24f947cb8fd15015758adadda2ee9c1e59ee6346`, the worktree is broadly modified/untracked, and none of `a8e63fb`, `c3deeba`, `15178e3` resolves locally. Their existence/parent relationships cannot be independently certified here. No history was reset, cleaned, reconstructed or silently replaced.

The surviving repair initially matches every recorded source/artifact hash, and its original **168 tests independently pass**. Expanded public-surface challenges found two further consistency gaps; both were reproduced red and corrected with narrowly scoped validation checks, not scoring or lifecycle changes. The pinned final full run passes **174/174 tests**; this is host evidence, not repository-provenance or native acceptance.

| Acceptance area | Verdict |
|---|---|
| Correct active branch | **PASS** — `arena/be515489-pio` |
| Reported HEAD / clean tree / three commit objects and parent links | **FAIL / UNVERIFIABLE** — base HEAD, inherited dirty tree, missing local objects |
| Recorded repair source/artifact content at audit start | **PASS** — 131 tested-file hashes and 27 artifact hashes match exactly |
| Existing 168 tests | **PASS**, independently rerun before new corrections |
| Supported publication contract / additional public-view consistency | **HOST CHECKS PASS** — 174/174 after two corrections; diagnostic/freshness limitations below, no universal/native guarantee |
| Inputs/scoring/authority/frozen policy | **PRESERVED** |
| Native MQL5 | **UNVERIFIED** |
| Trigger Lifecycle implementation | **NOT STARTED** |

A green host suite does not override the repository-integrity requirement. This audit does **not** recommend opening a separate Trigger Lifecycle design phase while that requirement remains unmet.

## 1. Repository and evidence integrity

Evidence: `tools/audit/evidence/final_publication_acceptance/`.

`initial_repository.json` records exact commands, exit codes, branch/HEAD, complete modified/untracked paths, all available history/reflog, and failed `git show --format=fuller --binary` calls for all three requested commits. Each show exits **128**. Available history contains the base commit, not the claimed three-commit chain. The prior recorded Git outputs are historical evidence, not currently resolvable Git objects. This does not prove those objects never existed elsewhere.

`repair_hash_comparison.json` establishes **zero mismatches** against:

- `outcome_publication_repair/tested_sha256.json`: **131 files**;
- `outcome_publication_repair/final_artifact_sha256.json`: **27 artifacts**, including both requested reports.

Thus the source at audit start is content-identical to the recorded repair, even though its commit provenance and clean-tree claim cannot currently be verified. These are distinct conclusions.

`initial_sha256.json` captures the actual audit-start files. `tracked_worktree_diff.json` retains the complete available base-to-worktree tracked delta. The six supplied repair-start before-images were compared with current source in `supplied_before_to_current_diffs.json`; these are supplied file comparisons, **not substituted commit diffs**. Actual diffs of absent Git objects cannot be inspected.

No new commits were created in this audit: doing so directly over this inherited dirty tree would not recover or verify the claimed commit chain. The two small audit corrections, new tests, reports and evidence remain visible worktree changes, separately identified by exact hashes/diffs in `minimal_consistency_corrections.json`. No user work was discarded.

## 2. Reports checked against source

Reviewed:

- `docs/QSMC_v1.80_Outcome_Aware_Publication_Repair.md`;
- `docs/QSMC_v1.80_API_Blocker_Independent_Verification.md`, including its repair addendum.

Confirmed in implementation: mandatory explicit outcomes for raw-input Analysis/direct Dashboard builders; false/no-write legacy publication stubs; fresh absence for UNAVAILABLE; rejection veto; schema-2 carried outcomes; current peer-readiness derivation; staged snapshot/view/text replacement; Engine-only final decision; diagnostic Tree and unscored triggers.

The source does **not** support an unconditional clean-tree/provenance certificate now. The earlier complete-public-surface assurance was also too broad at audit start: it missed the two internally contradictory view cases in section 4. The original tests did not cover them. The checks added here close those specific inconsistencies; this report does not retroactively describe the original repair source as having passed those new tests.

The reports' explicit limitations remain material: direct callers must forward truthful current outcomes and closed data; public structs are not unforgeable receipts. Reprocessing retained raw arrays/levels after ignoring an upstream failure is not made safe by guessing READY or calling a legacy diagnostic producer. Hash agreement establishes content, not correct upstream usage or native behavior.

## 3. Public publication surface and repository search

The full nonignored project text search is recorded in `repository_surface_inventory.json`: **219 files / 271 classified hits** at inventory time. It includes tracked and untracked sources, tests, tools, documents and historical evidence. Historical JSON/copy snippets and negative test calls are classified separately from active MQL call sites; they are not counted as executable alternate routes. The scan covers publication calls, validity/publication/readiness assignments, outcome casts and terminal Comment/Alert calls. Manual review supplements regex results; this is not a formal compiled call graph. `reviewed_public_routes.json` records **44 declaration candidates and 65 qualified routes/terminal sinks** in the reviewed active headers, indicator and native scripts, with diagnostic/publication limitations explicit.

The source review covers the complete V170/MTF/ContextData/Analysis/AnalysisSnapshot/Dashboard implementations, live shell, snapshot Narrative/Chart consumers and native publication callers. Relevant diffs are retained as described above.

### Eligibility flow

```text
Fresh closed-data acquisition
  ├─ REJECTED → live abort; no commit or Comment
  ├─ UNAVAILABLE → fresh empty local input/count, not retained feed data
  └─ READY → validated scratch data
      ↓
V170 EvaluateOutcome / MTF Evaluate[5]Outcome
  ├─ non-READY → caller result preserved; status must be forwarded
  └─ READY → complete local result replacement
      ↓
Analysis Build(raw inputs, explicit MTF outcome, explicit V170 outcome)
  ├─ REJECTED/invalid enum → false; prior result unchanged
  ├─ UNAVAILABLE → IGNORE that retained input; fresh canonical absence
  └─ READY → validate payload and copied facts
      ↓
Engine.Decide once → staged schema-2 snapshot → facts/narrative validation
      ↓ accepted snapshot
  ├─ Dashboard Build(snapshot) → local validated view → replacement
  ├─ Dashboard TryRender(snapshot) → local text → replacement
  ├─ Narrative(snapshot) → shared facts validation
  └─ Chart.Render(snapshot) → published + shared facts validation

Dashboard Build(raw inputs, explicit outcomes)
  → local outcome-aware Analysis Build → Dashboard Build(snapshot)

Payload-only Analysis/direct Dashboard overloads → false, no writes
Raw Dashboard Render(view) → embedded outcomes + ValidView consistency checks
Live final precommit → Engine/Integrity copies → context/clock assignment → Comment
```

### Function-by-function boundary classification

| Public API group | Outcome enforcement / retained-data handling |
|---|---|
| `QSMC_V170::EvaluateOutcome` | Produces an outcome, not an input outcome parameter. REJECTED/UNAVAILABLE do not replace output; READY is assigned only after local finite/narrative checks. Preserved `valid` alone never authorizes new Analysis |
| V170 legacy bool `Evaluate`, `Finite` | Diagnostic adapters/checks, not accepted-analysis publication receipts. False is ambiguous; no live publisher derives current success from it |
| `QSMC_MTF::BuildLevel`, `AggregateOutcome`, `EvaluateOutcome`, `Evaluate5Outcome` | Produce explicit outcomes. Direct aggregation assumes supplied levels are current; approved publication path builds fresh levels. Non-READY preserves old output. Analysis additionally requires explicit current aggregate outcome and `PublicationValid` |
| MTF `StructureBias`, `SetLevel`, `Aggregate`, bool Evaluate wrappers | Legacy diagnostic/scalar operations. They are not evidence of the latest acquisition attempt; ignoring upstream outcomes and reusing retained levels is outside the supported publication contract |
| `QSMC_AcquireClosedContext` / legacy count wrapper | Explicit status plus transactional data/count replacement; legacy zero retains data. The live shell honors rejection and uses fresh scratch. Neither wrapper itself publishes a view |
| Analysis Build, 13 arguments | Requires explicit current outcomes. Does not inspect retained input under UNAVAILABLE; REJECTED/invalid values veto before output replacement |
| Analysis Build, 11 arguments | Fail-closed migration stub, no result writes, even with apparently valid payloads |
| Direct Dashboard Build, 9 arguments | Requires explicit outcomes and routes through local Analysis; no bypass |
| Direct Dashboard Build, 7 arguments | Fail-closed migration stub, no result writes |
| Dashboard Build(snapshot), 2 arguments | Consumes an already accepted snapshot carrying outcomes; requires published/schema/facts validation, now including pending-state consistency |
| Dashboard TryRender(snapshot, text) | Same guards, local view/text and rendering checkpoint; false preserves old text |
| Dashboard Render(snapshot) | Compatibility by-value formatter; invalid input returns unavailable text, not a valid neutral scenario. Live shell uses TryRender before writing Comment |
| Dashboard ValidView / Render(raw view) | Carried outcomes and canonical MTF/absence checks; now duplicate HTF display fields must agree with the canonical MTF bias |
| Snapshot Narrative Build | Uses shared facts validation, also while Analysis prepares its local unpublished snapshot; it does not independently commit Engine/display state |
| Chart snapshot Render | Requires published + shared facts validation. Raw drawing primitives do not decide or accept an analytical snapshot; no lifecycle changes were made |

A view formatter does not need fresh outcome arguments when it consumes an immutable, already accepted artifact carrying outcomes. Re-rendering an old committed artifact after a failed attempt is allowed **display preservation**, not accepting retained raw context for a new evaluation. The caller's false result must not be reinterpreted as success merely because the retained artifact still has `published=true`.

Production qualified builder calls use the supported arities (the existing static call-site regression still passes). Native benchmark/test callers forward captured outcomes; native fixture constants describe known fixture inputs. No new live unchecked status-to-validity conversion or unlisted live Comment route was found. Diagnostic utilities such as CopyZones and scalar Narrative remain distinct from final analytical publication; this audit does not certify every unrelated auxiliary utility's native memory behavior.

## 4. New uncovered paths — red regressions, minimal corrections

The new tests are in `tools/audit/test_final_publication_acceptance.py`. `new_challenges_before.json` records **six tests: four pass, two fail** before correction. No test fixture/assertion was rewritten to turn these failures green.

### FPA-1: raw Dashboard can retain duplicate HTF facts after MTF absence

Start with an actual bullish staircase MTF evaluation and accepted READY view. Construct a checked UNAVAILABLE view: canonical `mtf` is empty/neutral, `higher_tf=0`, `contrib_htf=0`. Copy either duplicate field from the old bullish view into that unavailable view, without changing the explicit UNAVAILABLE outcome or empty MTF.

At audit start, `ValidView` and public raw `Render` accept both contradictory cases. Observed:

```text
setup / valid duplicate bias / rendered / valid duplicate contribution / rendered
1 1 1 1 1
```

Required: `1 0 0 0 0`. This is not a fully self-consistent fabricated receipt; the contradiction is visible inside the view, and the public validator omitted it. The supported builders themselves already set these fields consistently, so this does **not** demonstrate a live shell score change.

**Correction:** two comparisons in Dashboard ValidView require `higher_tf` and `contrib_htf` to equal the canonical `mtf.bias`. No score calculation, Engine decision or policy threshold changes.

### FPA-2: unavailable typed snapshot can falsely report no pending context

Construct a checked UNAVAILABLE snapshot with canonical absent MTF/V170 facts. Set its public `context_pending=false` and clear its reason. At audit start the shared validator, Dashboard Build, TryRender and Narrative accept it; TryRender overwrites the previous display text. Observed:

```text
setup / valid / dashboard accepted / rendered / narrated / outputs preserved
1 1 1 1 1 0
```

Required: `1 0 0 0 0 1`.

**Correction:** shared snapshot validation requires:

```cpp
context_pending == (!context_ready || !mtf_ready ||
                    (peer_requested && !peer_ready))
```

All consumers already pass through this validator, so no separate rendering policy was introduced. Invalid typed snapshots now fail before modifying output view/text. Existing pure builder output satisfies the same equation.

`minimal_consistency_corrections.json` preserves exact audit-start/current hashes and the complete small patch. The two new negative tests now pass unchanged (`new_challenges_after.json`: **6/6 pass**). The corrections add validation only, not new analytical behavior.

## 5. Independent state-transition and transaction tests

The other four new tests independently exercise:

- **READY → REJECTED → READY**, separately for MTF and V170;
- **READY → UNAVAILABLE → READY**, separately for MTF and V170;
- **REJECTED → REJECTED → READY** and **UNAVAILABLE → UNAVAILABLE → READY**;
- all events at the same closed-bar timestamp T, with identical successful recovery;
- a separate acceptance counter based on successful Build results, never retained `published` flags; rejection leaves the complete snapshot and display unchanged;
- explicit UNAVAILABLE may accept a **new partial analysis**, but carries fresh absence/neutral abstention, not retained context;
- actual leaf invalid/short-history outcomes and preserved payloads forwarded to publication; READY recovery at the same timestamp;
- invalid outcome casts, both typed text surfaces, legacy raw-input overloads, and whole-output preservation;
- two consecutive failures at snapshot, Dashboard validation/rendering, Engine/Integrity precommit, and **before_final_commit**, with complete observable shell fingerprints, Comment text and clock invariance, followed by successful retry/repeat.

The final precommit tests inject after preparation but before the first final bounded copy. They do **not** claim native rollback after Engine has already copied or during fatal/native string/struct assignment. That interval has no injected native proof. The existing transaction ownership/fault tests remain intact.

### Mutable-state ownership and commit order

The full field-level ownership map remains in `docs/QSMC_v1.80_Transactional_Audit.md` §§1–3 and its adapter audit; the indicator, Engine, registry and ownership tests are unchanged here. The new repeated-failure regression reuses their actual-source generated fingerprints, not an isolated transaction mock.

| Owner | Preparation and final mutation boundary |
|---|---|
| Engine, registry, stores, IDs/cursors/counters/journal and last-processed identity | `Working` fork receives Process changes; `CanCommitFrom` jointly preflighted; live Engine copied only in final bounded section |
| Integrity history/fingerprint/counters | `PendingIntegrity` observes scratch stamps; live Integrity copied after the same joint preflight |
| Context acquisition and current MTF/V170 | Local arrays/counts and Pending snapshots; failures discard them. Latest globals assigned only after final causal copies |
| Snapshot and narrative | Local `analysis`; Build stages and validates before replacing caller result; no globally committed mutable snapshot cache |
| Dashboard view/text | Local validated view and `dashboard_text`; TryRender completes before final preflight; Comment occurs only after causal/context commit |
| Closed-time, decision-output and retry clock state | Updated only on accepted live path, not merely because retained display remains published |
| Chart objects and terminal alert queue | Post-acceptance view/external effects; not covered by native atomic rollback. OnDeinit clears are lifecycle cleanup, not a newly accepted analysis |

The observable invariance claims cover live schema fields, sizes and records serialized by the existing adapters. Spare allocator storage, native object/alert queues, implicit string-copy failures and instruction-level fatal failure remain unobservable/noninjectable. No complete native transactionality certificate follows from these tests.

## 6. Commands and exact results

Authoritative command logs: `baseline_checks.json`, `new_challenges_before.json`, `new_challenges_after.json`, `final_checks.json`. `tested_sha256.json` and `tested_tree_stability.json` pin the final source/test tree and check that it stayed unchanged throughout the final full run.

```bash
python3 -m unittest discover -s tools/audit -p 'test_*.py' -v
python3 -m unittest discover -s tools/audit -p test_final_publication_acceptance.py -v
python3 tools/audit/qsmc_reference_harness.py
python3 tools/audit/mql5_static_check.py
python3 -m compileall -q tools/audit
git diff --check
```

| Check | Result |
|---|---|
| Original full suite before audit corrections | **168/168 PASS**, exit 0, 199.078 s |
| New independent challenges before correction | **4 PASS / 2 FAIL**, exit 1; failures are FPA-1/FPA-2 |
| Same six challenges after correction | **6/6 PASS**, exit 0 |
| Final complete suite | **174/174 PASS**, exit 0, unittest 215.601 s (command wall time 215.702 s) |
| Reference harness | **179 PASS / 0 FAIL**, exit 0 |
| Static checker | **88 files / 314 definitions / 1,479 arity checks / 183 ambiguous skips / 0 failures**, exit 0 |
| Python compileall | exit 0 |
| Git diff whitespace check | exit 0 |
| Final tested-tree stability | **132 files unchanged throughout**, `stable_throughout=true` |

`preservation.json` verifies all pre-existing test modules are byte-identical to audit start: no weakened, removed, skipped or rewritten prior assertions. Frozen policy files and Engine/Decision/Tree/indicator sources are also unchanged during this audit. The frozen suite continues to compare **405 Engine outcomes**, **54 legal vectors**, **24 diagnostic disagreements**. No baseline was regenerated.

All **14 input declarations/defaults** exactly match the available base. In particular, `ApproachDistancePoints=20` is unchanged. Engine.Decide/Assemble remains sole final authority; Tree remains diagnostic; confirmed triggers remain unscored. No order/trade/position-management execution calls were added; documentary terms in historical reports are not executable additions.

## 7. Native limitations and lifecycle recommendation

All executable regressions use actual source through the documented limited C++ bridge and deterministic terminal mocks. They do not establish MQL VM semantics, provider behavior, native fixed/dynamic arrays, allocation/string/struct atomicity, native queues or fatal-failure rollback. Static checking is approximate, with ambiguous calls skipped explicitly. Public structs/outcome arguments are not authenticity capabilities; callers must forward actual current outcomes and closed data rather than fabricate or infer them.

No MetaEditor/MetaTrader/Wine executable was found on PATH, and no actual native compile/run evidence was supplied. The indicator and **44 native scripts** remain **UNVERIFIED**, including zero-error/zero-warning compilation, runtime FAIL inspection, native acquisition/failure/retry checks, visual/multi-instance/reinit/cleanup and XAUUSD/BTCUSD M5 1,500-bar timing requirements. Host checks are not substitutes.

Native verification run instructions (not executed here):

1. Copy `Include/QSMC`, `Indicators/QSMC_SmcVpEngine.mq5` and `Scripts/QSMC` into a clean terminal's matching MQL5 folders. Record terminal/MetaEditor build and the exact source hashes. Compile the indicator and all 44 scripts in MetaEditor; retain complete logs and require zero errors/warnings. Existing native fixture concerns are blockers to fix, not permission to omit scripts.
2. Run all compiled test scripts on actual terminal data; save Experts/Journal output, inspect every FAIL and reconcile totals. In particular exercise `Test_AnalysisSnapshot`, `Test_Dashboard`, `Test_MTFContext`, `Test_V170Subsystems`, `Test_ArithmeticApiTransactions`, `Test_RegistryRawSafety` and `Test_DecisionPolicy`.
3. Exercise missing/not-ready/malformed context and peer feeds, historical corrections, same-time corrected retries and repeated failures; record both current acceptance and prior display preservation. Named host injections do not constitute terminal allocation-failure tests.
4. Check multi-instance independence, reinitialization/timeframe changes, cleanup, retained historical zones and displayed snapshot provenance; record screenshots and logs. Benchmark XAUUSD/BTCUSD M5 over 1,500 bars and retain native timings against recompute <50 ms / reevaluate <5 ms gates. Do not infer those timings from Python/C++ wall time.

**Recommendation: keep the lifecycle gate BLOCKED.** Restore or otherwise establish verifiable reviewed Git provenance and a clean, explicitly scoped tree without discarding the surviving work; review/record the two minimal validator corrections and rerun acceptance on that actual commit. Only after the publication audit's repository and behavioral criteria both pass should a **separate Trigger Lifecycle design phase** be recommended. This task implements no lifecycle, no scoring change, no dashboard redesign or chart lifecycle feature, and no trade execution/order management.
