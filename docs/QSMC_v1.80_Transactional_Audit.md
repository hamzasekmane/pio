# QSMC v1.80 — adversarial transaction audit

2026-12-20 · branch `arena/be515489-pio` · **INCOMPLETE / native UNVERIFIED**

Current follow-up: [Four-area API blocker closure](QSMC_v1.80_API_Blocker_Closure.md),153 local tests PASS. The four local blockers identified in this historical checkpoint are now addressed; native guarantees remain UNVERIFIED.

This supersedes blanket transactionality claims, not the frozen analytical policy. Engine.Decide/Assemble remains sole authority; Tree diagnostic, confirmed triggers unscored;405 frozen Engine cases/54 vectors/24 disagreements and14 legacy inputs/defaults remain unchanged. No dashboard redesign, chart lifecycle change or analytical feature is part of this audit.

## 1. Ownership map (production include graph)

| Owner / lifetime | Mutable state | Staging, observation and commit |
|---|---|---|
| Shell-global `Engine` | Three owned stores below; `m_last_processed`, `m_evaluation_failed`; structure/zone/liquidity biases; last/prior high/low, PDH/PDL; high/low event times; previous high/low swings including classification; high/low classes; last structure event/time | Fork to local `Working`; Process itself forks a second local Engine. Explicit copies preflight all store capacities. All19 non-store fields now copied, including previously omitted failure flag. |
| Engine `m_signals` / Registry | Fixed-capacity backing `s[]`, live count, monotonic seq, last evaluation time; each live record's id, kind, direction, state, reference prices/distances/zone, availability/expiry/update/transition times | Only staged Engine is evaluated. CanUpdate preflights arithmetic across live records before Update. No separate persistent registry journal exists; record transition timestamps are its retained causal history. |
| Engine `m_zones` | Backing `z[]`, count, seq, last evaluation/decay times; all live zone state, price, temporal strength and lifecycle timestamps | Updated/decayed on staged Engine; preflight before all-zone decay. |
| Engine `m_liquidity` | Backing `a[]`, count, seq, last evaluation time; all live levels' state/id/price/touches/times | Staged Engine only. Stable ids and counters included in fingerprint. |
| Shell-global `Integrity` | `m_tail[]`, capacity96, count, last time, ready | Explicit copy to local PendingIntegrity. Observe/reset operate there. Final joint Engine/Integrity copy preflight occurs before either live copy. |
| Shell-global `LatestMTF`, `LatestV170` | Every declared field, including all5 MTF levels,24 time buckets, diagnostic/context facts and V170 narrative | Callback-local zeroed PendingMTF/PendingV170; assigned after the joint preflight/copies. Direct V170 API separately stages its result. Direct MTF outputs now stage/return explicit outcomes; see closure3 in the current follow-up. |
| Shell-global publication identity / scheduler | `g_last_closed_time`, `g_last_dash_output`, `g_context_retry`, `g_context_retry_at` | Updated only after validated snapshot and checked text rendering. Rejected evaluations preserve these values. Complete context has retry_at0. Missing optional context is a **successful labeled partial publication**, not a rejected evaluation. |
| Callback-local `analysis` / SAnalysisSnapshot | All declared scalar/nested facts, owned zones/signals/distances/levels arrays, narrative; input-stage bar/prior/metadata | Process stages its output; Analysis.Build constructs fresh local scratch and copies to the caller only after validation and nonempty narrative. No shell-global final snapshot currently exists. Thus callback-local values cannot be inspected after return; direct API tests serialize the complete caller-owned result. |
| Callback-local Dashboard | `validated_view` and internal view, fixed line arrays/counts/strings, rendered text | Build now stages the entire view. TryRender returns bool, preserves caller text on failure, and prevents nonempty fallback strings from authorizing a commit. Both validation passes run before causal commit. No independent global Dashboard cache. |
| Narrative namespace | No mutable global/static state; returned strings and caller-owned snapshot.narrative | Snapshot narrative constructed before publication; empty/rejected narrative vetoes Analysis.Build. Legacy diagnostic narrative is separate. No independent persistent narrative cache. |
| Context acquisition | Caller-owned `tf_*`, `tail`, `peer_tail`, stamps and local aggregation arrays | Local scratch per callback. Shell stamps/tail allocations and exact tail copy checked. Broker history/cache loading is external state and may change on a failed attempt. Direct acquisition now commits only checked READY scratch via ArraySwap (see current closure audit). |
| Chart presenter | `ChartObjects.prefix`; terminal-owned object names/coordinates/properties | Prefix initialized at OnInit, not during evaluation. No chart mutations on rejection. Successful rendering still occurs **after commit** and Clear/recreate behavior is unchanged. Native queue/command failures are outside analytical transactionality, not silently treated as rollback-safe. |
| Terminal display / side effects | Comment text, Alert calls; Print/Experts/Journal; terminal indicator buffer | Comment/alert/chart presentation after analytical commit only. OnDeinit intentionally clears presentation. Dummy[] is bound at OnInit and otherwise unused. Print calls on successful chart errors remain possible. There is no durable internal journal/counter store to claim invariant. |
| Other shell globals | Dummy[], NoPeerRates[], PeerRates[];14 input declarations | Arrays not mutated by this evaluation pipeline (NoPeerRates is an empty input, PeerRates unused). Included in host fingerprint. Inputs are configuration, not evaluation-owned state. |
| Supporting, not Engine-owned | CQSMCFastCursor.last; CQSMCReplay.cursor/previous/valid; CQSMCMetrics.h; CQSMCRingDouble buffer/cap/head/count; Scenario-local fresh Engine | No instances owned by production shell/Engine. Separate direct-API tests, including hardened RingDouble; do not invent cursor/health/journal mutation inside Engine. |

Unused backing slots/capacity allocation internals are not public causal records. Host fingerprints include array sizes and every **live** record, not native uninitialized spare memory or allocator metadata. All declared struct fields are generated from the actual source schema by `transaction_state_adapter.py`; Engine's explicit19-field map is separately checked against both copy directions. New ownership fields require updating this inventory and tests.

## 2. Commit order

1. Read callback metadata and acquire closed chart bars into locals; reject malformed/incomplete history without altering the prior committed presentation.
2. Prepare stamps; fork Engine and copy Integrity; apply full-recalculation/rewind/reset to the **local** copies.
3. Engine.Process validates prefix/params/arithmetic, forks its own local Engine, updates staged stores/Registry, checks failures, then copies successful causal state to shell-local Working. Registry-stage and Engine-stage rejection checkpoints exist here.
4. Acquire closed context as-of cutoff; evaluate PendingMTF/PendingV170. Missing optional sources remain explicitly labeled availability, preserving approved policy.
5. Analysis.Build allocates/copies facts into local scratch, validates, builds Narrative, and publishes only to the local analysis result.
6. Dashboard.Build stages/validates its view. Dashboard.TryRender independently returns checked text. A rejected second validation is **not** converted into a success-authorizing fallback string.
7. Check Engine source/destination store capacities and Integrity source/destination capacity/count **jointly**. All rejection checkpoints, including immediately-before-final-commit, are before any live state copy.
8. In serialized callback execution, bounded prevalidated Engine/Integrity copies run without allocations/capacity changes or injected rejection between them. Assign LatestMTF/LatestV170 and closed-time identity.
9. Publish prepared Comment, optional alert, output identity/retry scheduling and chart commands. These external side effects are not a native atomic multi-object transaction.

The return values of the two final copy methods cannot reject under the unchanged, jointly prevalidated storage invariants in the current single-callback model. This is a source/control-flow argument, **not a guarantee against fatal runtime errors, concurrent external mutation, native implicit string/struct copy failures or terminal queue failures**. No rollback/atomic pointer swap is claimed for these cases.

## 3. Failure-injection coverage

`test_transaction_fault_matrix.py` supplies a compile-time `QSMC_TX_ALLOW` predicate; normal builds compile it to true (no input, mutable production fault switch or stored test state). Checkpoints are before committed side effects.

| Injection | Assertion |
|---|---|
| after Registry staging | Live Registry/Engine ids, state, transition timestamps, clocks and counts unchanged |
| after Engine staging | Working attempt rejected; live Engine unchanged |
| after context staging | Both committed context structs and complete shell state unchanged |
| snapshot constructed | No caller snapshot or shell publication mutation |
| narrative constructing | Empty/rejected narrative vetoes publication; full prior snapshot retained |
| dashboard validated | Entire direct view retained and shell state unchanged |
| dashboard rendered | No committed text/state mutation |
| engine precommit, integrity precommit, immediately before final commit | No partial multi-owner copy |
| second Dashboard validation only | Failed formatting-time adapter validation cannot commit fallback text |
| stamps allocation, tail allocation | No indexing of failed allocations; committed state retained |
| snapshot zones/signals/distances/levels allocations | All previous committed facts retained |
| Integrity/Engine-store constructor allocations | Fork/copy rejected before live state mutation |

Every checkpoint case performs corrected retry at the **same timestamp**, compares Engine logical state against a fresh replay, then repeats successful callback input and checks full committed fingerprint/alert invariance. Historical deep-correction rebuild has its own failed-final-commit/retry/repeat check. Direct Snapshot/Dashboard APIs compare source-schema serialization of every declared field. Invalid acquisition/short-history rejection retains previous text and analytical identity, which remain timestamped as the prior publication (not falsely relabeled current).

Fingerprint includes all Engine logical fields, every live record field, count/seq/capacities/store clocks, complete Integrity retained tail, full LatestMTF/V170, all shell publication/scheduling globals, unused global arrays/Dummy, Chart prefix, mock Comment/object-coordinate state, alert count and Print-call count. No cursor/health counter is present in this pipeline; their direct tests are separate.

### Exact evidence and failed runs

`tools/audit/evidence/adversarial_transaction_boundaries.json` retains commands, source hashes, stderr/stdout and return codes. Initial baseline:5 tests failed (14 failures counting ten checkpoint subtests); most checkpoint reds demonstrate missing instrumentation, **not independently reproduced corruption at every boundary**. Invalid-history/short-history test reproduced display-state destruction; ownership assertion found omitted Engine flag. `.after` focused5 green/full128 had1 failure from legacy short-history destructive-clearing expectation; it was replaced by explicit prior-publication invariance, per current user contract. `.after_2`:6 green/full129. Additional occurrence-specific test exposed a real fallback-publication bug: `.before_2` also had a fixture counter-reset error; qualifying `.before_3` has exactly that one genuine failure. Final `.after_3`: **7 focused / full130 PASS**, reference harness/static checker/compileall exit0; checker87 files/299 definitions/1454 arity checks/183 ambiguous skips/0 reported failures. Frozen405 cases remain unchanged, not regenerated.

Inherited worktree files were already modified/untracked at audit start; no cleanup/reset is performed. Where a changed header was still inherited/untracked against baseline, the commit captures that file's existing guards too; their authorship/evidence remains in previous logs, not attributed to newly injected tests.

## 4. What cannot currently be observed/injected

- Native MQL5 initialization, class/string/struct/dynamic-array assignment/OOM, stack/heap exhaustion, process interruption, compiler ordering and event serialization. Host vector fault returns are not native memory semantics.
- Atomic rollback between the final bounded Engine and Integrity copies if an unmodeled fatal/native failure interrupts them; LatestV170 contains a string and native assignment failure is untested.
- Native Comment/Alert/Print delivery, durable Experts/Journal contents, de-duplication across terminal restarts, file/log flushing or external consumers. Host tests count calls, not native delivery. There is no internal durable journal to serialize.
- Chart queue processing, properties/objects missing after accepted commands, native ObjectMove/ObjectSet failures, visual/DPI/cleanup/timing. Mock coordinate maps cover data/control flow only. No chart lifecycle changes made.
- Terminal/broker history acquisition/cache side effects. Mock CopyRates call count is an **attempt diagnostic**, intentionally not part of committed analytical state; it increases during failed attempts. Mock pointer-address series bookkeeping is also harness-only, not a production-owned cache.
- Arbitrary instruction-level failure inside text concatenation, record assignment or loops. Checkpoints simulate recoverable rejection at named semantic boundaries, not all possible hardware/runtime exceptions.
- Native uninitialized unused backing slots, raw memory padding, allocator metadata, returned references/aliasing outside declared const APIs; no memory-image equality claim.
- Thread/process races outside serialized OnCalculate, huge native dimensions, realistic1500-bar execution times. Host timing is not native performance acceptance.

**VERIFIED:** stated actual-source host tests and source map only. **REFUTED:** blanket rejection invariance in the earlier shell/UI implementation and fallback render path. **UNVERIFIED:** complete native transactionality. Phase2/lifecycle gates remain open until remaining auxiliary API bounds/contracts are resolved; native release acceptance remains blocked until actual MetaTrader compilation/execution.

## Auxiliary follow-up A — Scenario.Run

`scenario_bounds_publication`: **4 red -> 4 green; full134 PASS**, harness/checker/syntax exit0 (87 files/299 definitions/1456 arity checks/183 ambiguous skips/0 failures). Evidence: `tools/audit/evidence/scenario_bounds_publication.json`.

The auxiliary replay utility now checks both counts against backing arrays and both allocations before access; validates parameters, full chronological OHLC prefix and expectation domains; stages its result; and propagates Engine rejection instead of silently continuing and returning a partial report. A valid run with unmet/out-of-range expectations still returns true with failed expectations, preserving its documented contract. Corrected identical run/repeat and finite expiry-overflow rejection are tested. The header's non-native MqlRates.volume typo is corrected to real_volume. Runtime baseline tests used an explicitly documented volume-token shim solely to reach the pre-existing runtime bugs; a separate source test failed that schema typo, and green runs use the header unmodified. No native compilation is inferred, and the old native Scenario fixture has additional independent schema/signature issues still requiring repair.


## Coverage refresh and remaining safety gate

Current complete suite is134 PASS after Scenario follow-up. The refreshed [API safety inventory](QSMC_v1.80_API_Safety_Inventory.md) replaces the historical78-test status and explicitly identifies remaining source gaps. In particular, outer context checkpoint rejection does **not** prove resource/arithmetic failure propagation from every diagnostic leaf; V170 still has unchecked3-element weight/bias allocations and conflates some rejected evaluations with optional unavailable context. Direct MTF/CopyClosedContext and RingDouble bounds/contracts need focused work. These findings block declaring this the final completed safety audit or starting mirrored lifecycle work. Native verification remains UNVERIFIED independently of those local fixes.

Final inventory checkpoint `.after_4`:7 focused / full134 PASS, reference harness/static checker/compileall exit0; checker87 files/299 definitions/1456 arity checks/183 ambiguous skips/0 failures. The ownership test also parses the Engine's declaration block and checks exact equality to its19-field serializer map, so a newly declared non-store member cannot silently escape the map. This extends schema coverage, not native reflection.


## Current follow-up — four requested areas locally closed

See [fresh closure audit](QSMC_v1.80_API_Blocker_Closure.md) for exact protected fields, explicit outcome semantics, allocation propagation, all four red/green histories and native observability limits. Current full suite153 PASS, frozen405 outcomes unchanged; no lifecycle work started. The earlier source gaps listed above are historical findings, not current claims that V170 small allocations, MTF/acquisition outputs or RingDouble remain unfixed. Complete native transactionality remains UNVERIFIED.
