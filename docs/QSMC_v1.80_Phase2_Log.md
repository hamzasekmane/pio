# QSMC v1.80 Phase 2 implementation log

## Approved analytical policy — 2026-12-20

User confirmed **A**: `CQSMCEngine::Decide` / `QSMC_Decision::Assemble` is the **sole final scenario authority**, preserving score weights, thresholds and fallback order. `QSMC_Tree` is diagnostic only (the requested CSvpTree does not exist). Confirmed triggers contribute **0**, explicitly NOT SCORED, until a separately validated model is approved. All existing input names/defaults remain unchanged.

`tools/audit/decision_policy.json` is the durable decision record. `review.json.architectural_decision` records confirmation and `review.json.development` tracks current work. Phase 1 source hashes/results remain historical baseline evidence. Its generator refuses to overwrite the report after approval. Baseline audit-integrity checks compare baseline hashes/native inventory against the recorded Git commit; policy tests use current production source.

## Pre-implementation policy regression evidence

Command: `python3 -m unittest discover -s tools/audit -p test_decision_policy.py -v`

**PASS: 5 tests before any production changes.** Tests execute actual header bodies through `mql_subset_adapter.py` (limited C++ syntax bridge, NOT native MQL5). Private state is exposed only in temporary C++ fixtures. Arrays/strings/date primitives are bridged and the limitations are documented in that adapter. No production visibility or test-only setter was added.

- All **54 legal Tree fact vectors**: Engine follows the independent preserved +/-3 policy, not diagnostic Tree +/-2/expansion.
- All **24 disagreement vectors** locked in a frozen fixture.
- **405 full Engine output/bias/score vectors**: 81 fact/HTF combinations × five branches (empty, pending upper/lower swing, detected trigger, confirmed trigger).
- Empty => NO CLEAR SETUP; pending/confirmed alone => WATCH but score0; decisive tally wins even with contrary HTF, otherwise contradictory HTF yields WATCH.
- Missing/not-ready, valid neutral, contradictory and agreeing MTF context; stale nonready directional values do not vote.

Fixture: `tools/audit/decision_policy_baseline.json`, captured before production edits. Default tests never regenerate it. Improved prose explanations are not frozen as analytical policy; output/bias/score are frozen.

## Work and remaining gates

Implementation entries and exact red/green results will be appended here. No native MQL5 compilation/execution has occurred. No Phase 3 panel/ATR/journal/calibration completion is claimed. No version bump until release gates actually pass.

Git provenance: on this turn's initial checkout, the prior audit files existed but the previously reported `3d908af...` commit was absent from local history. Files were preserved in actual commit `9f9ecdf`. No history was reset, no branch switched, no remote push claimed.

## Fix 1 — liquidity retention (A1)

Regression-first: three actual-source bridge tests **failed before** the change (all-active capacity wrongly collapsed to one new entry; all-terminal book could not reclaim; mixed case retained terminal IDs). Changed only the compaction predicate to retain `ACTIVE` entries. Same **three tests passed after**; all five policy tests still passed (405 Engine outcomes unchanged). Raw before/after command/output/source hashes are in `tools/audit/phase2_results.json.liquidity_retention`.

Native counterpart added: `Scripts/QSMC/Test_LiquidityRetention.mq5`; **native compile/run UNVERIFIED**. No decision weights, thresholds, input defaults or analytical scoring policy changed. Detection data is intentionally corrected where capacity was formerly corrupted.

## Migration 2 — one authoritative SAnalysisSnapshot

Before implementing the type/API, three new source-bridge feature tests errored on the missing snapshot/publication APIs. After implementation those three pass; two additional post-change tests cover405 published HTF/fallback outputs and static live-entry/view/include boundaries. Raw evidence in `phase2_results.json.canonical_snapshot` distinguishes the original three-test red run from the five-test green run. All five pre-change policy regressions still pass; baseline405 outcomes remain identical.

Implemented `QSMC_AnalysisSnapshot.mqh` and `QSMC_Analysis.mqh`, registry/engine staged-snapshot overloads, snapshot-only dashboard/chart views, and authoritative narrative overload. Copied arrays freeze presentation facts against later Engine mutation. Optional failed context fields are cleared; current closed price and source are shared. Confirmed trigger contribution is explicitly0 / NOT SCORED. Existing legacy entry points remain wrappers; no production private state was exposed.

Native smoke scripts added: `Test_DecisionPolicy.mq5`, `Test_AnalysisSnapshot.mq5`. **Not compiled/run in MetaTrader.** Native total now38 (35 baseline +3 new). Full seeded405-case checks require the documented temporary C++ visibility bridge, not a fabricated native execution claim.

Still open: timestamp/deep-history reset gates, data retries, all-input validation, trigger-distance/retreat/eligibility fixes, fuller exact WAIT explanations, SMT anchors, corrected native test infrastructure, ATR opt-in, incremental/expanded chart rendering, panel/DPI, journal/calibration and all real-symbol/native gates. Chart snapshot migration is not a claim of incremental rendering. No version bump or release completion.

## Fix 3 — closed-bar timestamp gate (A2)

Extended the limited bridge with explicit terminal host mocks (`mql_shell_stubs.hpp`). These are NOT MetaTrader semantics: provided deterministic arrays substitute for every timeframe; chart APIs record commands only. Actual `OnCalculate` source now participates in control-flow regressions, not a duplicated Python gate.

Before: fixed-count advancement failed (`processed48000 != expected48300`); deep-edit rebuild also failed. After timestamp-only change: advancing a constant-size window passes in BOTH ascending and series time-array orientations; the independent deep-reset regression intentionally still fails pending the next fix. Raw outputs: `phase2_results.json.calculation_freshness.before/after_timestamp_gate`. Timestamp identity supplements count instead of assuming count growth. No input/scoring change. Missing-context retry is still separate unfinished work.

A chart-command mock test passes for snapshot liquidity/PDH/PDL prices and unrelated-object preservation; this is not evidence of native pixels/queue/cleanup correctness.

## Fix 4 — platform full-recalculation reset (A3)

The actual-shell host-mock deep-history fixture edits bar15 by+1000 while the last96 stamps/end time remain unchanged. It failed before (`incremental state != fresh`) and still failed after the isolated timestamp fix. On `prev_calculated==0`, Integrity is now reset before observing and Engine is rebuilt regardless of the tail verdict. Integrity-requested replay also rebuilds Engine. Replay/full-reset paths clear prior alert state to suppress stale change alerts. The same deep fixture now equals fresh Engine state; all three shell/command tests pass. Raw result: `phase2_results.json.calculation_freshness.after_history_reset`.

This does not assert terminal history-event scheduling or native replay equivalence; those remain native gates. No score/threshold/input change.

## Fix 5 — unsafe parameter/index bounds (A4)

Before: mocked actual OnInit rejected only2/14 invalid test configurations; public ConfirmSwing had no negative-left guard. The baseline unsafe negative-index access was deliberately NOT executed. After: OnInit rejects14/14 with `INIT_PARAMETERS_INCORRECT`; defaults, zero proximity/tolerance and finite nonpositive decay-disable values remain accepted. ConfirmSwing rejects negative/oversized bounds before any access. Engine validates its public dimensions/distance/point parameters and closed-array extent; MTF validates dimensions/extent; expiry multiplication is widened to64-bit before addition. Existing14 input declarations/defaults are unchanged.

Raw before/after results: `phase2_results.json.parameter_validation` (two tests). Native counterpart: `Test_ParameterValidation.mq5`, not compiled/run. This is parameter/index safety, NOT a claim of comprehensive raw-history NaN/chronology validation. Full-suite source/host/integrity tests passed30/30 at this point; native gates remain UNVERIFIED.

Valid-data analytical policy is unchanged. Corrected capacity/replay bugs intentionally correct their downstream facts; invalid configurations are now explicitly rejected rather than retaining undefined behavior. A separately approved scoring model would be required to change trigger contributions.

## Consolidated checkpoint

- Current local suite: `python3 -m unittest discover -s tools/audit -p 'test_*.py' -v`: **30 passed**, including frozen policy405 cases, snapshot54/24 routing, actual-shell host mocks, safety and baseline artifact checks. Raw current stdout/stderr/exit codes are in `review.json.development.verification`.
- Existing Python harness: exit0, NEW37/0, ENGINE179/0; historical OLD18pass/19fail remains a deliberately separate old-model comparison. The harness is not promoted to a faithful whole-system oracle.
- Approximate static checker: **79 MQL files /254 definitions /1223 arity checks /169 ambiguous skips /0 reported failures**. The known built-in schema/type gaps are not repaired or hidden; native compile is still required.
- Fresh complete current MQL source/test safety scan: no executable trading/position-management calls. Documentary occurrences are classified separately. All14 legacy input names/defaults still match baseline.
- Native toolchain probe again returned no executable in checked locations. **All39 native script executions and native compilation remain UNVERIFIED.** No chart-pixel/DPI/queue, cleanup or real-symbol performance pass is claimed.
- Successful work commits before this documentation checkpoint: `9f9ecdf` (preserve audit), `1355d62` (approved policy/regressions), `06b62fa` (liquidity), `87c39c1` (snapshot), `1a8c1fb` (timestamp), `6a0cfc0` (history reset), `d266e4b` (parameters). No push/PR performed.

Current implementation is an incomplete development checkpoint, not the full v1.80 mission. Remaining source/behavior work includes missing-context retry, raw-data safety, distance/retreat/eligibility regressions, SMT/explanation/test-infrastructure fixes; remaining upgrades include ATR mode, incremental/expanded renderer, dashboard panel/DPI, journal/calibration and historical GMT/DST contracts. Native release gates remain mandatory. No further authority decision is being requested: user-approved A is recorded and in force.

## Correctness continuation 1 — context synchronization and recovery

Reproduced on actual shell source through explicit host mocks: H4 recovery stayed unavailable on the same chart bar; H1 context included a bar closing after the chart cutoff; recovered peer remained unavailable. **3 focused failures before, 3 passes after**. Full available local suite: **33 tests pass**, original harness exit0, approximate checker exit0 (80 files, known schema/ambiguity limitations), Python syntax pass. Exact commands/stdout/stderr/hashes: `phase2_results.json.correctness_continuation.context_sync_retry`; index in `review.json.development.correctness_runs`.

Small acquisition fix: `QSMC_CopyClosedContext` requests rates as-of the chart bar's availability timestamp, filters unfinished/future bars, trims to the legacy configured closed window and clears failed copies. Missing MTF/optional peer data schedules a one-second backoff retry on later OnCalculate events, including the same chart bar. Context-only refresh does not replay registry transitions; final decision still comes from Engine.Decide. Incomplete/late context suppresses stale change alerts. Snapshot exposes MTF/peer readiness, pending status and reasons; no new directional veto, score weight or input/default was added.

Limits: retries require calculation events (no timer added), requested-window availability still follows the existing minimum swing-readiness contract, and no invented market-session/DST age cutoff is imposed. Real CopyRates historical cutoffs, nominal bar-duration boundary semantics, terminal retry timing and all visual/performance behavior remain **native UNVERIFIED**. Raw-data safety and SMT start-anchor correctness follow separately, not silently bundled here. No dashboard redesign.

## Correctness continuation 2 — raw history, NaNs and short inputs

**6 focused failures before, 6 passes after; full local suite39 passes**, original harness/checker/syntax exit0. Raw evidence: `phase2_results.json.correctness_continuation.raw_data_safety`. No unsafe baseline MTF out-of-bounds call was executed: that specific regression asserts the missing bounds guard before making guarded calls after implementation.

Added shared finite/shape/volume/strict-chronology closed-prefix validation. Gaps are allowed; no new positive-price heuristic. Engine preflights before any mutation; shell preflights before integrity hashing and rejects incomplete/stale chart copies; publication validates the whole prefix, not just the last two bars. Context copies reject invalid retained prefixes. MTF SetLevel guards bounds before indexing. ATR rejects nonfinite/overflowing computations and uses subtraction-based bounds; failed output is0. V170 clears output on entry, rejects insufficient/zero-ATR input and bounds peer prefixes passed to SMT so backing-array future elements cannot be read. Optional invalid peer data abstains rather than vetoing local context. Insufficient/invalid shell history hides the stale presentation and suppresses stale alerts; repaired data is retried without latching it as processed.

Added `Test_RawDataSafety.mq5` (native boundary smoke only; **NOT RUN/COMPILED**). Current native script count40. Policy54/24/405 regressions and all14 input declarations/defaults still pass. Limits: this establishes live-path/aggregate boundary checks, not exhaustive direct-call safety of every legacy detector/math helper or all extreme-double arithmetic. Native malformed-data injection and timing remain open gates. No dashboard redesign or scoring change.

## Checker prerequisite discovered during distance full-suite run

The distance focused tests passed, but its first full run retained **64 approximate-checker failures**: the checker did not recognize SAnalysisSnapshot and attributed reused output variable `o` to the preceding QSMC_SignalDistances function. It could also silently skip a genuinely invalid snapshot field. Nothing was suppressed or renamed to evade checking.

Added two isolated checker regressions: valid reused-name scope falsely failed, and invalid snapshot field falsely passed. Both were red, then green after recognizing SAnalysisSnapshot in struct/declaration/parameter/return-type patterns. Full current working-tree suite44 passes, harness/checker/syntax exit0. Evidence: `correctness_continuation.static_snapshot_type`; the original failed distance full run remains under `distance_references.after`. Recorder supports numbered attempts without overwriting old results. This improves type recognition, NOT native compiler equivalence; MqlRates.volume and other known checker gaps remain open.

## Correctness continuation 3 — current trigger vs invalidation distances

**3 focused failures before, 3 passes after**; final full suite **44 tests pass**, original harness/checker/syntax exit0. The first full attempt exposed the independently fixed checker type-recognition bug; both failed and successful attempts are preserved (`distance_references.after`, `distance_references.after_2`). No acceptance failure was erased.

Registry now refreshes active trigger distance before confirmed/terminal checks rather than freezing it at confirmation. Publication builds separate ID-bound trigger and invalidation reference records using **one snapshot closed close**. Dashboard consumes those records, does not calculate from mutable Engine state and rejects mismatched signal/reference IDs. New detections get measured distances even before the next registry update. Zero invalidation retains the existing absent sentinel and displays n/a, not distance-to-zero. Quote-price distances are explicitly labeled; no cash-risk/size interpretation. Mirrored bull/bear fixtures and post-publication Engine mutation verify the same source price is retained.

Native counterpart `Test_DistanceReferences.mq5` added; native script count41, **all native compile/run still UNVERIFIED**. No authority/score/input-default change. Confirmation retreat/eligibility is still the next independent correctness task; confirmation prose is not falsely declared fixed by this distance change.

## Direct-API raw safety 1 — Registry transaction boundary

Evidence: `phase2_results.json.correctness_continuation.direct_registry_safety`: **before 5 failing tests; after 5 passing / full49; after_2 adds batch/reset coverage, 6 passing / full50**. Harness, approximate checker (84 files/263 definitions/1277 arity checks/179 ambiguous skips/0 failures), and Python syntax all exit0. Actual-source host bridge, NOT native MQL5.

Register rejects invalid bias/kind, nonfinite fields, nonpositive/reversed times, expiry not after availability (except absent0), reversed/out-of-level zones, wrong-side nonzero invalidation/target. Invalidation equal to level remains valid (zero tolerance). Absent zone(0,0), expiry0/invalidation0/target0 remain supported. New events older than the last accepted evaluation are rejected; identical valid identities return the existing ID even after that time. Rejection precedes compaction and seq allocation. Clear resets the evaluation clock.

Update validates shaped finite bars, volume/spread, strictly ordered positive times, finite nonnegative distances and representable derived distances/touch bands. A two-pass preflight rejects the entire call before changing any signal or its evaluation clock, including overflow at a later entry. Corrected same-time retries succeed; repeated valid calls do not advance twice. The prior snapshot fixture had open0 outside [12,13] and previous.time equal to current.time; corrected those synthetic fields, not its assertions. No production input/default, authority or confirmed-trigger score changes.

Native smoke counterpart: `Scripts/QSMC/Test_RegistryRawSafety.mq5`; **42 native scripts, all compile/run UNVERIFIED**. Existing legacy native fixtures may need explicit OHLC/previous-time initialization before their assertions can test the tightened boundary; no native pass is inferred. Percentile and detector-leaf bypasses remain next; mirrored retreat/reconfirmation and SMT/explanations follow afterward. No dashboard redesign; Phase2 remains incomplete.

## Direct-API raw safety 2 — Percentile bounds and extremes

Evidence: `phase2_results.json.correctness_continuation.direct_percentile_safety`: **4 red before, 4 green after_2; full54 pass**, harness/checker/syntax exit0 (85 files/264 definitions/1289 arity checks/179 ambiguous skips/0 failures). Missing count and NaN-parameter guards were asserted before executing unsafe baseline calls; ordinary nonfinite samples and finite-extreme interpolation were actually executed on the baseline. No unchecked huge allocation/OOB/NaN-index baseline is claimed to have run.

Percentile now rejects count outside the backing prefix, nonfinite samples or p, and p outside [0,1] before allocating/indexing; checks allocation/copy results; does not mutate the input. Its legacy failure return remains0 (ambiguous with a valid zero quantile). Opposite-sign convex interpolation avoids overflowing b-a; same-sign interpolation preserves legacy rounding. Corrected array/parameter retries and repeated results are tested. Empty/one-element arrays, invalid/huge counts, valid prefixes with nonfinite trailing elements, NaN/infinity and ±DBL_MAX endpoints are covered.

The first after run is retained as failed: the extreme test demanded bitwise equality for interior convex floating-point arithmetic, which differed by a rounding ulp at quarter quantiles despite finite correct results. The final test uses a scaled 2*DBL_EPSILON error bound for interior quantiles, still requires finite values and exact endpoints, and retains all assertions on source preservation/ordinary quantiles. No implementation failure was suppressed. Native counterpart `Test_PercentileRawSafety.mq5` added; **43 scripts, all native compile/run UNVERIFIED**.

## Direct-API raw safety 3 — zone/liquidity mutable stores

Evidence `correctness_continuation.detector_books_safety`: **5 red -> 5 green / full59 pass in after_2**, harness/checker/syntax exit0. First after run's failed all-terminal capacity test is retained. Its fixture interleaved Invalidate(time1000) with the next Add(availability201...), an explicit backward chronology. Changed to fill then invalidate, retaining exactly the same 257/1/257 capacity/identity assertion. Native `Test_LiquidityRetention.mq5` fixture corrected identically; not compiled/run.

Shared single-rate validation now underpins zone/liquidity direct calls. Zone Add validates enums/times/finite bounds/representable span before seq/compaction. Zone Get handles invalid indexes with an id0/INVALID empty record; Update rejects malformed, stale and repeated bars before touch counting. Decay rejects nonfinite/backward parameters before changing any strength; Clear resets clocks. Liquidity Add validates numeric/time boundaries and makes identical observations idempotent while preserving merging of distinct observations; Process rejects malformed/stale bars; Invalidate rejects backward times. Scalar EqualLevel/ClassifySweep and temporal AgeWeight/ApplyDecay reject invalid data. Nonpositive finite decay-disable and zone expiry<=0 legacy contracts remain.

These are host-bridge checks, **not native parity/compile/runtime verification**. Remaining detector leaves (Core/FVG/OB and diagnostic rate/feature aggregators), general helper/aggregate entry contracts and extreme-derived Engine transactionality still require separate audit/fixes. Do not interpret the clean full suite as complete Direct-API Raw Safety or Phase2 acceptance.

## Direct-API raw safety 4 — structure/FVG/OB entry points

Evidence `correctness_continuation.structure_detector_safety`: **4 red -> 4 green / full63 pass**, harness/checker/syntax exit0 (85 files/266 definitions/1300 arity checks/179 ambiguous skips/0 failures). ConfirmSwing validates its closed prefix before comparing; ClassifySwing rejects invalid/stale price/time records. BreakAt/StructureBreak/EvaluateBreaks abstain with initialized NONE evidence on invalid bars, levels, enums or future event stamps. Legal analytical break selection and frozen54/24/405 cases remain unchanged.

FVG validates the middle candle too, as well as its consumed prefix and finite gap span; malformed history cannot publish a zone. OB uses subtraction-safe dimension checks before loops (no lookback+1 overflow); validates the consumed prefix; no zero-width order block is emitted. Failed raw calls leave caller output untouched; corrected same-index/time retries succeed. Successful zone outputs are fully initialized rather than containing uninitialized metadata. The unsafe overflowing baseline OB dimensions were guarded by a missing-guard assertion rather than executing undefined baseline indexing. No native test pass is inferred. Full-prefix scans add direct-call safety, not a native performance claim; required native 1500-bar timing remains open.

## Direct-API raw safety 5 — diagnostic closed-prefix bypasses

Evidence `correctness_continuation.diagnostic_detector_preflight`: **14 tests red (24 failed assertions including guard subtests) -> 15 tests green; full78 pass**, harness/checker/syntax exit0. Final checker:85 files/266 definitions/1314 arity checks/179 ambiguous skips/0 failures. Additional green test executes47 invalid dimension cases only after the formerly missing guards exist. Unsafe baseline OOB/huge allocation calls were not executed.

Auction, Regime, Delta, Nodes, VolumeProfile, Wyckoff, MidnightOpen, Context, SmcX, Session/PriorDay, SMT and TimeCycles now validate their supplied closed prefix before resetting any caller output, allocating or reading indexes. Delta uses subtraction-safe slice dimensions. Malformed input leaves the caller's result sentinel intact; fixing the same history (same timestamps) allows each detector to run again. This isolates the missing-preflight root cause. It does **not** claim that finite-but-extreme derived arithmetic, every auxiliary parameter, allocation failures, output-array Get contracts or all other public helpers are already safe. Those require the next independent tests/fixes; SMT start-anchor policy remains deferred until the requested later step. Native compile/run/performance are still UNVERIFIED.

## Arithmetic/API milestone 1 — histogram geometry and publication

`profile_finite_arithmetic`: **4 red -> 4 green; full82 pass**, harness/checker/syntax exit0. Nodes/Profile now stage outputs, guard allocations and indexes, reject nonfinite fractions/unrepresentable spans and sub-ULP bin widths. BinIndex returns-1 on invalid geometry/nonfinite inputs and clamps finite outside prices before subtraction. Typical price falls back to bounded differences when the legacy three-price sum overflows. Bin centers use step-first multiplication. Caller bins are capped at65536 (explicit resource-safety ceiling, at most512KiB per double histogram; legacy32 unchanged). Huge baseline allocations and explicit NaN-index cases were guarded by missing-check assertions. The finite-extreme runtime baseline also traversed the old unsafe conversion path; it is only failure evidence, not a reliable native result. Final extreme typical-price fixture uses close1.4e308 rather than1.3e308 to avoid an accidental exactly-on-bin-boundary oracle. No policy/authority/input-default change; native UNVERIFIED. Further volume-integer precision and other arithmetic/API transactions are NOT certified by this fix.

## Arithmetic/API milestone 2 — AOI and Confluence

`aoi_confluence_arithmetic`: **4 red -> 4 green; full86 pass**, harness/checker/syntax exit0. Bounds/enum/weight/geometry/strength/scale checks precede indexing; output is committed only after every candidate/vote is valid. Finite derived distance/normalization, denominator or sum overflow rejects the entire call, allowing a corrected retry. Confluence compensated summation fixes a reproduced `1e16+1-1e16` false-neutral vote; nonzero residual underflow to a zero normalized score is rejected instead of misclassified. Negative weights now explicitly reject rather than silently abstain (invalid-parameter contract; legal/default weighting unchanged). AOI no-candidate returnsfalse without changing its caller output. Missing-bound baseline calls were not executed. This is not a proof of exact-real classification for every arbitrary-double voting arrangement. Native compilation/runtime UNVERIFIED; Engine authority and trigger scoring unchanged.

## Arithmetic/API milestone 3 — detector-derived values and staged results

`detector_derived_arithmetic`: **6 red -> 6 green; full92 pass**, harness/checker/syntax exit0. Auction/Regime/hour buckets reject overflowing accumulations before caller output changes. Wyckoff rejects nonfinite/negative tolerance and overflowing span/boundaries/position; MO guards distance subtraction; SmcX guards ATR/normalized return overflow and nonzero-to-zero underflow; SMT guards invalid or precision-collapsed returns (start-anchor alignment intentionally unchanged). Delta divides the bounded close location before multiplying by2, fixing a reproduced infinite estimated delta on a finite DBL_MAX-wide bar. Context rejects unrepresentable typical-price/weighted-product/accumulation rather than publishing infinity. Rejected weighted means may have a mathematically representable result: conservative rejection is explicit, not clipping or a new analytical policy.

Struct results and bucket arrays are staged until success; invalid hour windows and bad/empty bucket Get leave outputs unchanged. Calendar conversions are checked; the host bridge's TimeToStruct now returns bool and handles null gmtime to reflect the native primitive's failure contract, without claiming native calendar equivalence. Short/absent-data leaf failures now leave their caller output unchanged; V170 still supplies a zeroed scratch result. Native UNVERIFIED; no trigger lifecycle changes or dashboard redesign. More precision/API/aggregate transaction checks remain.

## Arithmetic/API milestone 4 — scalar, score and integer-weight boundaries

`scalar_auxiliary_safety`: **5 red -> 5 green; full97 pass in after_2**, harness/checker/syntax exit0. General Lerp avoids opposite-sign subtraction overflow and validates its interpolation domain; Clamp/Logistic/TrueRange/DayStart and Strong validate scalar domains with documented0 failure sentinels. Decision/Tree reject invalid enum casts before integer arithmetic, preserving caller score; diagnostic Narrative rejects invalid scalar enums with empty text. Legal54/24/405 policy results are unchanged.

Fund stages results and rejects future/stale/invalid observations or OI division overflow. Rejected Fund calls now leave output unchanged (the old native stale-flag assertion needs updating to this explicit transactional contract; not a native pass). Feature normalization validates sums before resizing. Nodes/Profile/Context/Delta reject integer tick-weight totals above2^53, preventing distinct integer volumes from collapsing to identical double weights and silently changing POC/weight classification. This conservative exact-integer domain is explicit; no volume clipping.

The first full after run is preserved: its scalar adapter replaced Types with only an enum and could not resolve the newly used QSMC_ValidBias. The adapter now includes actual Types through the existing limited source bridge; the frozen policy artifacts were NOT regenerated and no vector was removed. Native compilation/runtime remain UNVERIFIED. This does not yet certify Engine/snapshot transactionality or every precision edge.

## Arithmetic/API milestone 5 — staged Engine evaluation

`engine_staged_transactions`: **3 red -> 3 green; full100 pass**, harness/checker/syntax exit0. Reproduced late Registry distance rejection with Engine timestamp advancement, and a target overflow after liquidity transitioned. Engine now evaluates against an explicit bounded copy of all three owned stores and its scalar/swing state. It commits state plus input-stage snapshot only on success. Copy operations preflight existing fixed capacities and do not resize; no implicit class assignment or public raw-state restore is used. Fork/CommitFrom copy only owned Engines. CanUpdate exposes Registry's existing side-effect-free preflight so Engine cannot silently swallow a void Update rejection.

Target calculation has a checked API (no overflow or precision-collapsed level==target); existing scalar helper retains0 failure sentinel. Engine midpoint interpolation uses guarded Lerp. Full consumed-span, integer-volume and signed timestamp+horizon checks precede work. Invalid evaluations do not consume clocks/IDs or change input-stage metadata; corrected same-time retry, identical repeat, fresh full rebuild and incomplete-prefix recovery are tested. Serializer includes every declared signal/zone/level field, counts, seqs, evaluation/decay clocks and Engine causal scalars/swings, not just output decisions. Frozen54/24/405 unchanged. This stages Engine.Process, NOT yet the entire shell/context/publication transaction. Explicit copy semantics, allocation failure behavior and added copy overhead remain native compile/runtime/performance UNVERIFIED.

## Arithmetic/API milestone 6 — staged shell/publication boundary

`publication_staged_transactions`: **4 red -> 4 green; full104 pass in after_3**, harness/checker/syntax exit0. Analysis.Build stages a new snapshot; a rejected attempt leaves the previous publication/narrative intact. Shared finite/raw/enumeration validation gates Analysis, Dashboard and snapshot Narrative; external invalid MTF or nonfinite context cannot publish. Registry/zone explanation APIs reject malformed facts. MTF evaluation initializes aggregate output before validation; V170 checks its complete numeric payload. Array allocations in publication are checked.

The shell forks Engine and Integrity, uses local context results, validates the completed snapshot AND dashboard adapter, then commits causal state, integrity, context and closed-bar identity before rendering. Failed Engine work cannot be republished as current merely because a context retry was due. Integrity compares finite stamps directly instead of converting price*1e8 to an unsafe/precision-losing integer checksum; periods use wide gap arithmetic. No execution/order API or analytical feature was introduced.

Failed attempts are retained: `.after` exposed two old tests expecting destructive failed-Build clearing and direct committed-Engine processing. Their assertions now require prior-publication preservation and explicit Working/CommitFrom staging; all frozen policy vectors are unchanged. `.after_2` exposed uninitialized local MTF aggregate fields during retry; explicit initialization in Evaluate/Evaluate5 and shell scratch context fixed it. `.after_3` is the green run, not either failed attempt. Fresh rebuild, same-time corrected retry, context recovery and all prior suite cases pass locally. Native compile/runtime, implicit struct/array assignment failure behavior and staging overhead remain UNVERIFIED. Residual API/precision/provenance checks still block milestone completion; no lifecycle work has begun.

## Arithmetic/API milestone 7 — view reuse and final numeric adapters

`view_reuse_numeric_safety`: qualifying `.before_2` **4 red -> 4 green; full108 pass in after_2**, harness/checker/syntax exit0 (86 files/294 definitions/1446 arity checks/183 ambiguous skips/0 failures). Initial `.before` is retained with3 failures and1 fixture compile error (unprovided host color clrRed); the fixture uses the existing clrDimGray mock before the qualifying baseline. The initial ZoneEnd baseline traversed signed-overflow behavior; the qualifying regression asserts the missing bound before executing that unsafe dimension. No native overflow result is inferred.

Fresh bounded input-stage/publication scratch avoids copying arbitrary caller arrays or retaining stale AOI facts on successful reuse. A failed AOI computation with live candidates rejects publication; a genuinely absent AOI remains absent. Snapshot validation checks AOI indexes before views, and the raw Dashboard Render overload rejects nonfinite numeric views. Chart DrawZone/DrawLevel/Render validate numeric/time input before any object mutation; ZoneEnd checks signed time-extension overflow. This is validation only: Clear/recreate rendering is unchanged, not a dashboard redesign or native chart transaction guarantee. One snapshot-to-chart fixture now supplies the valid bar/prior/point/availability fields its claimed publication requires; copied-price and ownership assertions are unchanged.

Added `Test_ArithmeticApiTransactions.mq5`: **44 native scripts, all compile/run UNVERIFIED**. Updated Fund's native stale-rejection assertion to preserve the previous complete output and initialized the previous observation time in AdvancedSelfTest; no native pass is claimed. Native implicit snapshot assignment/OOM behavior, object-queue failure/rollback and full original fixture/schema repair remain open gates. Milestone completion still requires final coverage/precision review; no trigger retreat/reconfirmation work has begun.

## Arithmetic/API milestone 8 — second-order precision and exhaustion boundaries

`precision_counter_decay_boundaries`: **6 red -> 6 green; full114 pass**, harness/checker/syntax exit0 (86 files/296 definitions/1450 arity checks/183 ambiguous skips/0 failures). A second-order `1e100+1+1e-100-1e100-1` case still collapsed to neutral with ordinary compensation. Confluence now detects loss inside the compensation itself and rejects atomically instead of inventing an exact tie. Profile geometry rejects duplicate rounded bin centers, not just collapsed endpoint widths. These are explicit conservative representability guards, not claims of exact-real arithmetic for arbitrary input distributions.

All three stores reject new identity allocation at signed64 exhaustion before compaction (existing identities/valid merges remain stable). Textual ids use64-bit conversion instead of truncating at2^31. Liquidity rejects a saturated touch counter before increment; unsafe signed-increment baseline execution was avoided by a missing-guard assertion. Temporal decay has a checked exponent API and all-zone preflight; an overflowing finite age/half-life normalization cannot set strengths to0 or partially advance the decay clock. Engine propagates that failure through its staged rejection. Legitimate finite exponential underflow to0 remains model behavior. Corrected same-time decay retry is covered. Native tools and all44 scripts remain UNVERIFIED; broader audit/acceptance closure is not inferred from114 passes.
