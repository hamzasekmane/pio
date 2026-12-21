# QSMC v1.80 — Outcome-aware publication repair

2026-12-20 · branch `arena/be515489-pio` · analysis-only

**The lifecycle gate remains BLOCKED. No Trigger Lifecycle work was started.** This report covers the two independent-verification publication gaps and their shared public API contract correction. Native MQL5 compilation/runtime/visual/performance and complete native transactionality remain **UNVERIFIED**.

## 1. Publication eligibility is explicit, not inferred from retained payloads

Supported signatures append **mandatory** `mtf_outcome, v170_outcome` arguments:

```cpp
QSMC_Analysis::Build(engine, mtf, v170, tail, n, atr_period, params,
                     symbol, digits, point, result,
                     mtf_outcome, v170_outcome);
QSMC_Dashboard::Build(engine, mtf, v170, tail, n, atr_period, view,
                      mtf_outcome, v170_outcome);
```

These arguments are the outcomes of the **current evaluation**, including propagation of acquisition rejection before evaluating retained arrays. They are not guesses based on `valid`, `ready`, count or a legacy bool. Direct callers are responsible for forwarding truthful outcomes. These are typed data contracts, not unforgeable capabilities or protection against a caller deliberately fabricating READY and matching facts.

| Input outcome | New analytical publication | Caller-owned retained payload | Previously committed display |
|---|---|---|---|
| **READY** | Consume that payload only after validation; publish the locally constructed snapshot only after all preparation succeeds | Read-only; never cleared | Replace only on successful overall publication |
| **UNAVAILABLE** | Ignore that payload completely. Construct **fresh canonical absence**, abstain neutrally for missing optional MTF/context, and label readiness/pending/absence explicitly | Retained unchanged, even if it still says ready/valid or contains invalid old values | A successful partial local analysis is a new, labeled publication, not a stale-context replay. If subsequent preparation fails, preserve the prior display |
| **REJECTED** | **Veto the entire new publication**, regardless of retained or new payload contents | Retained unchanged | Snapshot/view/string out-parameters remain wholly unchanged; live shell performs no commit or display write |
| Invalid outcome enum | Same veto as REJECTED | Unchanged | Unchanged |

`true` from Analysis Build means a **new accepted analytical snapshot**, possibly with explicitly unavailable optional context. `false` means **no accepted new snapshot**; an unchanged output remains the previous committed artifact. Its `published` flag is not evidence that the failed attempt succeeded. The caller must honor the return value. Re-rendering an immutable old committed snapshot is permitted display preservation, not accepting its raw context for a new analysis.

### Legacy restriction

The old payload-only Analysis and direct Dashboard Build signatures remain callable for source migration, but **always return false without reading or modifying outputs**. They no longer have publication authority, even for apparently valid retained payloads. There is no default outcome argument, silent validity inference, failure latch, or global last-outcome cache.

This is an intentional behavioral compatibility break: external callers must migrate to the supported signatures. Bool/count/void V170/MTF/acquisition diagnostic adapters still preserve their old outputs and ambiguous return forms; they cannot authorize a new publication through the disabled payload-only builders.

## 2. Complete publication call graph and escape audit

```text
Primary chart CopyRates + closed-prefix validation
    └─ failure → return previous count; NO Engine/Integrity/view/display commit

Optional frame/peer QSMC_AcquireClosedContext
    ├─ REJECTED → live shell aborts before publication
    ├─ UNAVAILABLE → fresh local arrays/counts remain empty
    └─ READY → validated local arrays/counts replace scratch
          │
          ├─ QSMC_MTF::Evaluate5Outcome
          │    BuildLevel ×5 → fresh aggregate → explicit mtf_outcome
          └─ QSMC_V170::EvaluateOutcome
               local complete diagnostic result → explicit v170_outcome
                         │
Direct callers ──────────┼─ mandatory outcomes (reject upstream acquisition errors)
                         ▼
QSMC_Analysis::Build(..., mtf_outcome, v170_outcome)
    ├─ REJECTED / invalid cast → false; retained result unchanged
    ├─ UNAVAILABLE → ignore retained input; fresh empty current context
    └─ READY → validate payload; never infer status from its flags
         ↓
    Validate rates/params, MTF metadata/aggregate/cutoff and V170 finite facts
    Engine.Decide exactly once → local SAnalysisSnapshot schema 2
    Copy causal stores; validate ALL copied snapshot/context facts
    Snapshot/narrative checkpoints → published=true → single result replacement
         │
         ├─ QSMC_Narrative::Build(snapshot): shared facts/outcome validator
         ├─ CQSMCChart::Render(snapshot): published + shared facts/outcome validator
         └─ QSMC_Dashboard::Build(snapshot, view)
              published + shared facts/outcome validator
              local view, propagated outcomes → checkpoint → single replacement
                    └─ ValidView + Render(view)
         │
         └─ QSMC_Dashboard::TryRender(snapshot, text)
              Build(snapshot, local view) → ValidView → Render(view)
              rendered checkpoint → replace text ONLY on success

QSMC_Dashboard::Build(engine,...,outcomes)
    └─ local snapshot → outcome-aware Analysis::Build → Build(snapshot, view)
       (a late dashboard failure cannot leak the local accepted snapshot)

Payload-only Analysis::Build / direct Dashboard::Build → false, NO writes
Render(snapshot) string compatibility adapter → TryRender or unavailable text
```

### Public boundary inventory

| Path | Enforcement / permitted escape |
|---|---|
| Direct Analysis Build with outcomes | Eligibility first; only READY inputs are read. Missing data normalized locally. Final facts/narrative validation precedes replacement |
| Payload-only Analysis Build | Always false, unchanged result; original regressions exercise this exact signature |
| Direct Dashboard Build with outcomes | Cannot bypass Analysis; builds into a local snapshot and publishes only a validated view |
| Payload-only direct Dashboard Build | Always false, unchanged view; original V170 regression exercises this exact signature |
| Dashboard Build from SAnalysisSnapshot | Requires an already accepted publication and revalidates embedded outcomes/facts. It is a view adapter, not a new context evaluator |
| Raw Dashboard Render / ValidView | Requires `published`, eligible embedded outcomes, coherent MTF and absence facts, finite values and valid consumed profile/session geometry. It does not re-decide |
| Dashboard TryRender / Render(snapshot) | Shared checks through Build/ValidView. TryRender preserves text on failure; by-value Render returns unavailable text, never a neutral valid scenario. Caller must not overwrite a committed display after a failed TryRender |
| Snapshot construction / validator | Schema **2** carries both outcomes. REJECTED/unknown enums or contradictions between outcomes and payload/readiness are invalid |
| Live indicator shell | Propagates actual evaluator outcomes to the mandatory API, retaining the existing acquisition rejection veto; all fallible text preparation and joint Engine/Integrity preflight remain before commit/Comment |
| Native Test_Dashboard and Benchmark_TreeReview | Migrated from legacy bool evaluators/payload-only builders to actual outcome-returning evaluations and mandatory publication arguments. Benchmark stops if view construction fails |
| Native AnalysisSnapshot/ArithmeticApiTransactions fixtures | Explicit statuses for trusted absent/invalid fixtures; assertions retained. Native execution is not claimed |
| MTF BuildLevel/SetLevel/StructureBias/Aggregate/Evaluate[5] | Analytical diagnostic result constructors, not view publishers. Preserve outputs on non-READY. Aggregate validity alone is NOT publication eligibility; stricter PublicationValid is required at the boundary |
| V170 EvaluateOutcome / legacy Evaluate / Finite | Diagnostic payload operations. No new view escape through legacy builders; a valid flag or Finite alone is not eligibility |
| Acquisition explicit / count-only compatibility adapter | Returns data/status, not a view. Retained arrays/counts are not proof of a successful attempt. Unexpected/resource errors must be propagated as REJECTED, never as absence |
| Narrative scalar overload / Dashboard CopyZones / raw chart primitives | Diagnostic text/data/drawing utilities, not Analysis/Dashboard analytical publication boundaries. They do not acquire context or choose a final scenario; no lifecycle redesign is included |

`call_sites.json` records every qualified production Analysis/Dashboard Build/TryRender/Render call (18 sites at this repair). The new static call-site regression scans Include/Indicators/Scripts and rejects unsupported publication arities. The source audit also covers unqualified internal view calls and all overload definitions, which a qualified-call scan alone would miss. No production call site still relies on a payload-only publication overload. Intentional legacy negative tests remain outside production.

## 3. Validation and preservation details

- `QSMC_PublicationEligible` recognizes only READY and UNAVAILABLE; it is not a payload validator and never promotes failure to READY.
- `QSMC_MTF::PublicationValid` is stricter than diagnostic `Valid`: ready levels require positive count/time, no future timestamp beyond the closed chart asof; missing levels must be canonical empty; READY requires a ready level and an aggregate matching recomputation; UNAVAILABLE requires an empty neutral aggregate with zero clock and no conflict. Approved neutral abstention and unanimity are unchanged.
- V170 READY requires `valid` plus its complete existing finite-field check. Snapshot publication additionally validates all copied context facts: session ordering/finite values, regime enum/nonnegative ratio, and profile finite geometry, bounds, positive volume and bounded bins. An absent profile must be empty, not retained stale numeric fields.
- SAnalysisSnapshot's shared validator checks embedded outcomes/readiness/canonical absence and every copied logical record; Narrative, Dashboard and Chart snapshot views use it. Schema 1 is not accepted as schema 2.
- Dashboard views carry `published` and both outcomes. Raw view validation independently refuses rejected statuses, retained MTF under UNAVAILABLE and contradictory unavailable V170/session/profile/regime facts. Existing n/a/unknown presentation and snapshot pending/unavailable labels remain; no dashboard redesign was made.
- Peer request intent may be carried into the next input stage, but `peer_ready` is rederived from the current READY V170/SMT facts, never copied from the retained output. An unavailable context cannot retain an old peer-ready flag.
- All builders prepare locals and assign once at success. Failure does **not** invalidate an old caller-owned payload or clear an old display. There is no mutation to diagnostic V170/MTF inputs, no consumed retry clock on direct failure, and no changes to Engine/registry algorithms.
- A raw context payload has no authenticity proof. Explicitly lying about outcomes or fabricating a fully self-consistent typed published snapshot is outside this API's guarantees. The supported contract prevents accidental inference/legacy bypass, validates consumed facts and requires current outcomes to be forwarded. It is not a security capability system.

## 4. Regression evidence, without weakening assertions

Evidence root: `tools/audit/evidence/outcome_publication_repair/`.

### Original defects

`before.json`: executed against the repair-start defective worktree, **7 tests, 5 pass / 2 fail**. Both fail with observed `1 1 1 1` versus required `1 1 0 0`, exactly reproducing IV-1 and IV-2.

`original_regressions_after.json`: **7/7 pass** after the correction. The complete `test_independent_api_verification.py` file is byte-identical to repair start. Both failing assertions and all their setup/call sites are preserved, not rewritten to use the new API or converted to expected failures.

### New adversarial coverage

`test_outcome_publication_contract.py` adds eight tests:

1. Every checked-in production publication call uses the supported arity, not migration stubs.
2. All 25 pairs over outcome enum casts -2 through 2; invalid READY/invalid geometry/invalid aggregate/future/zero-count cases preserve old outputs. An explicit UNAVAILABLE ignores even invalid retained diagnostic bytes.
3. Repeated V170 rejection and MTF rejection preserve every declared snapshot/view field and text, plus observable shell state; READY at the same timestamp recovers identically.
4. Repeated MTF/V170 UNAVAILABLE on previously ready data publishes only fresh labeled absence/neutral abstention, preserves source payloads, and recovers READY at the same timestamp to the original complete publication.
5. Actual acquisition resource error 4004 and absence error 4401 are forwarded to both direct APIs; rejected publication preserves old snapshot/view; unavailable data cannot retain old readiness/votes; same-cutoff acquisition recovery succeeds.
6. Failure after successful acquisition at snapshot, narrative, Dashboard validation and rendering checkpoints preserves outputs and permits retry/repeat.
7. Tampered snapshot outcomes/readiness cannot escape through Dashboard Build/TryRender, Narrative or Chart snapshot rendering; raw view invalid outcomes are refused.
8. Legacy direct APIs reject even otherwise healthy payloads, repeatedly preserve old committed snapshot/view and cannot gain authority by avoiding the live shell.

Fixtures serialize every declared struct field, not just visible text. These tests use actual source through the C++ bridge; they do not inject native MT5 memory pressure.

### Existing tests migrated, assertions retained

Supported fixture callers needed the new mandatory arguments. Only their call signatures and one seeded MTF metadata fixture were migrated. The 405-policy publication fixture now supplies positive `bars/asof` for its already-ready synthetic frame; its output/score assertions and vectors did not change. The diagnostic Aggregate policy tests remain unchanged.

`preservation.json` compares Python assertion ASTs for every pre-existing test module with checkpoint `a8e63fb`: **all unchanged**, with no deleted modules/tests. It also records byte identity of the independent regression file, both frozen policy JSONs and Engine/Decision/Registry sources, and equality of the 14 input declarations/defaults. Test migration uses explicit known fixture statuses, not a production validity-inference shortcut.

### Intermediate failures retained

`new_adversarial_first.json`, `new_adversarial_second.json`, and `first_full.json` are not hidden: the first new fixture mixed string and timestamp types in one C++ `auto` declaration, initially selected a supposedly different MTF bias that could equal the real aggregate, and expected a narrative word not used by the established unavailable wording. The fixtures were corrected to isolate the intended conditions; no existing assertion was changed. The first full static scan also encountered repair-start source copies under evidence as duplicate active `.mqh/.mq5` files. Those identical copies were renamed `.txt`; the checker was **not weakened** or given a blanket exclusion. Final source checks cover the actual source tree.

`full_before_context_shape_checks.json` retains the earlier 168-test green run before the additional consumed-fact geometry checks; `full_before_peer_readiness_review.json` is another intermediate run, not the final pinned acceptance run. The final review also removed inherited peer-readiness inference and added its regression to the unavailable test. `final_checks.json` is the authoritative final source run; `tested_sha256.json` pins the exact source/test inputs used and `tested_tree_stability.json` checks that none changed during that full run.

## 5. Full final commands and results

The final verification result is recorded in `final_checks.json`; the tested tree is pinned by `tested_sha256.json`. `tested_tree_stability.json` confirms that all pinned source/test files were unchanged throughout the full run.

| Final check | Result |
|---|---|
| Complete unittest suite | **168/168 PASS**, exit 0, 180.851 s; original 153 plus the seven independent-verification tests and eight repair tests |
| Original two failures | **Both PASS**, with their entire original test file unchanged |
| New adversarial coverage | **8/8 PASS**, included in the full suite; no skipped/expected failures |
| Reference harness | Exit 0; **179 Engine reference checks pass / 0 fail** |
| Approximate static checker | Exit 0; **88 files / 314 definitions / 1,479 arity checks / 183 ambiguous skips / 0 reported failures** |
| Python compileall | Exit 0 |
| Git diff whitespace check | Exit 0 |

**Local repair acceptance: PASS for IV-1 and IV-2 under the explicit supported contract.** Lifecycle is still not started, the complete evidence is supplied for review first, and native verification is not promoted.

```bash
python3 -m unittest discover -s tools/audit -p 'test_*.py' -v
python3 tools/audit/qsmc_reference_harness.py
python3 tools/audit/mql5_static_check.py
python3 -m compileall -q tools/audit
git diff --check
```

The frozen policy artifact was not regenerated. Engine.Decide/Assemble remains authoritative; confirmed triggers remain **0 / NOT SCORED**. The same 405 Engine outcomes, 54 legal vectors and 24 diagnostic disagreements remain required by the full suite. `ApproachDistancePoints=20` and all other 13 Inputs/defaults are unchanged.

## 6. Git and evidence integrity

- Repair-start branch: **arena/be515489-pio**; repair-start HEAD: **24f947cb8fd15015758adadda2ee9c1e59ee6346**.
- `initial_repository.json` records the complete modified/untracked file list (`--untracked-files=all`), branch, HEAD, available log and failed `git show` commands for `3bf5d5f`, `609dd57`, `48efddc`, `3cb426c`. They remain **unresolved**, not reconstructed or claimed to exist.
- `initial_sha256.json` records exact repair-start file hashes. `before/` retains exact copies of the six most relevant headers/shell files, now with `.txt` suffixes so evidence cannot shadow executable source in tools.
- **a8e63fbc8bb7ef90b0b563972ccdc1bb9e9e0d30** — `Record inherited worktree checkpoint before outcome publication repair`. This deliberately records the broad inherited implementation/tests/docs plus repair-start evidence; it is **not this repair and not a recovered old implementation history**. No reset, clean, discard or branch switch occurred.
- **c3deeba68655039ae68c347bc599a2fc91a96aa7** — `Enforce outcome-aware Analysis and Dashboard publication contracts`. Executed successfully after staged whitespace checks. Contains the shared root-cause correction, migrated callers/assertion-preserving fixtures, new tests and the evidence report. The final documentation/evidence closeout records this actual hash; it does not change the tested implementation.
- Both defects share the same mandatory eligibility boundary, canonical absence handling and legacy restriction. They are closed by one coherent correction rather than unrelated policy edits. The inherited checkpoint is separate from the repair.

## 7. Host/native limits and gate decision

Host results establish the tested control flow, logical output preservation, retry behavior and fact validation. They do **not** establish native MQL5 struct/string assignment atomicity, fixed-array/ArraySwap/CopyRates semantics, real broker error behavior, allocator behavior, terminal/UI queues, fatal interruption rollback, or native performance. The existing source-derived fingerprints cannot observe all native state. Public typed structures are not unforgeable receipts.

Native MQL5 is explicitly **UNVERIFIED**. The indicator and all 44 existing scripts still require actual MetaEditor compile evidence (0 errors/0 warnings), script execution with inspection of every FAIL, acquisition/fault/retry checks, visual/multi-instance/reinit/cleanup checks, and XAUUSD/BTCUSD M5 1,500-bar recompute <50 ms / reevaluate <5 ms evidence. No host result replaces those gates; known unrelated native fixture/schema concerns remain.

**Do not start Trigger Lifecycle on the strength of a partial fix or this host report alone.** Review this complete repair evidence first. No scoring changes, confirmed-trigger scoring, dashboard redesign, chart lifecycle features, trade execution/order management, Inputs changes or new analytical features were introduced.
