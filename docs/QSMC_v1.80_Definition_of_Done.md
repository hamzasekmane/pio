# QSMC v1.80 — release acceptance gates

Status: **NOT COMPLETE — Phase 2 authorized/in progress** (2026-12-20).

Baseline production: `24f947cb8fd15015758adadda2ee9c1e59ee6346`.
Working branch: `arena/be515489-pio`. Do not interpret this document as a release certificate.


### Current implementation evidence (not native acceptance)

Policy A approved; all54 vectors/all24 disagreements/405 Engine outcomes locked before production edits. Staged snapshot/registry/dashboard/chart/narrative boundary, liquidity retention, timestamp gating, full-reset handling and parameter/index guards are implemented with local source/host-mock regressions. All14 legacy declarations/defaults remain unchanged. See Phase2 log and review.json.development for exact evidence. Native gates below remain unchecked. The old Phase1 counts/instructions are historical;41 scripts now exist (35 baseline +6 new), all current native runs UNVERIFIED.

Latest correctness work and exact unresolved gates: `QSMC_v1.80_Correctness_Checkpoint.md`. Context retry/as-of, raw aggregate validation and distance fixes have local regression evidence; no native or whole-Phase2 completion is implied.

## Identity and compatibility

- [x] Repository and current branch inspected; existing production inputs inventoried.
- [x] Production-source execution API scan performed (details/limitations in review.json).
- [x] All 14 existing input declarations/defaults preserved during Phase 1.
- [ ] Every development change preserves analysis-only operation. BUY/SELL enum values mean analytical bias, not instructions to place orders.
- [ ] UI uses Bullish/Bearish Scenario, Reference Zone, Invalidation Level, Liquidity/Value Targets, Market Structure and explicitly defined Analytical Confidence (never an unsupported percentage).
- [ ] Public inputs, names, defaults, overrides and intentional behavior changes documented and regression-tested.
- [ ] Invalid parameters return `INIT_PARAMETERS_INCORRECT` before allocation/indexing dependent on them; internal APIs defend bounds too.

## Phase 1 audit deliverables

- [x] `QSMC_v1.80_Review.md`: one verdict, five reasons, D1–D9, additional defects and explicit limitations.
- [x] `tools/audit/review.json`: commands/stdout/exit codes, hashes, dependency graph, facts, property/mutation results and native-test inventory.
- [x] `QSMC_v1.80_Architecture.md`: actual parsed include graph, nine-layer policy, state/dataflow and proposed snapshot boundary.
- [x] Existing harness/checker rerun, old 18-pass/19-fail comparison explicitly distinguished from current logic.
- [x] Ten scalar-source mutations evaluated against current assertions and exhaustive scalar comparison; scope is not native MT5.
- [x] 20 model explanation scenarios retained; missing production path/exact WAIT measurements identified rather than invented.
- [ ] Native compilation/tests, actual chart reproductions and real-symbol timing evidence. Environment currently lacks the native toolchain; gates remain open.
- [x] MIG-AUTHORITY confirmation: preserve Engine/Assemble final authority (recommended A) or deliberately promote auxiliary Tree (B, requires HTF policy). User approved A on 2026-12-20. Production development is authorized; Tree stays diagnostic and confirmed triggers unscored.

## Regression-first development

Before each fix record the exact reproducer/test that fails on baseline, then the same test passing after the fix. A pre-fix source/model counterexample alone does not constitute an after-fix pass. Do not modify old historical evidence to make it green. One independent logical fix group per commit.

- [ ] Test infrastructure: actual MqlRates schema, scalar/array declarations, full-prefix integration, consistent profile schema and native comparison fixtures.
- [ ] Liquidity capacity compaction retains live entries without ID changes.
- [ ] New closed timestamps process even with unchanged history count; ordinary same-bar ticks do not redo work.
- [ ] Platform full-recalculation/history correction rebuilds all dependent state; batch and incremental outputs agree on the same history.
- [ ] Validated swing/ATR/window/expiry/half-life/count/point and finite price inputs; no out-of-bounds access for invalid configuration or short history.
- [ ] Current invalidation and trigger distances have distinct references and quote-price units, updated after confirmation.
- [ ] Explicit confirmation retreat/revalidation contract tested; text corresponds to current state, not a generic required-condition suffix.
- [ ] Historical context and eligible current evidence are not silently conflated; empty-set behavior has mirrored regressions.
- [ ] SMT compares aligned start/end timestamps; missing peer/HTF data is unavailable, not fabricated neutral context.
- [ ] Failed/short-history/NaN/zero-ATR paths never publish stale facts as fresh and never cause initialization/replay alerts.
- [ ] VAH/PDH remain independent fields; legitimate equality retained. D7 mapping hypothesis was refuted, not a license to change the calculation.

## Snapshot and decision contract

- [ ] Confirm authority before output-changing consolidation; record accepted policy and vectors.
- [ ] Define and implement `SAnalysisSnapshot`, built once and frozen per evaluation, with deterministic evaluation ID, schema/policy version, timestamps, symbol metadata, price source, readiness and section freshness.
- [ ] Dashboard/chart/narrative/journal consume the same published snapshot, not mutable Engine getters or repeated decision computations.
- [ ] Registry consumes the same evaluation-input fields during causal transitions; ownership/builder boundary is explicit and not cyclic.
- [ ] Last closed chart close is the explicit recommended price policy; live diagnostics separately labeled; historically aligned context as of that evaluation.
- [ ] Exact fact values, contributions, thresholds, failed branch and remaining measured conditions explain WAIT. No invented CSvpTree/Dump/SVP_F APIs.
- [ ] Confirmed trigger contribution is explicit. Recommended compatibility policy: NOT SCORED; no double-counting correlated detection events as independent confidence.
- [ ] Explicit lifecycle contract covers DETECTED/WATCHING/APPROACHING/TOUCHED/WAITING_CONFIRMATION/CONFIRMED/INVALIDATED/EXPIRED and handles existing COMPLETED/target-visited compatibility intentionally.
- [ ] ATR-relative distance mode, effective units and legacy override are explicit; existing names/defaults preserved. No uncalibrated multiplier described as statistically optimal.

## Presentation, context and observability

- [ ] Incremental chart upsert/retire, owned instance namespace and bounded object count; stable relevance ordering and historical/live distinction.
- [ ] Render existing-supported zone, structure, liquidity, profile, session and scenario facts with labels; no invented advanced classifications.
- [ ] Filled zones/score-based appearance tested under actual MQL chart capabilities; no unsupported alpha promise.
- [ ] Dashboard background, wrapping, corner/collapse controls, DPI/resize handling, price/source/time/freshness/explanation/performance details.
- [ ] Native remove/reinit/timeframe/input-change and multi-instance/multi-chart tests: zero owned orphans, zero unrelated-object deletion, intentional shared Comment migration.
- [ ] Historical GMT/DST/server-offset session contract; MO deviation only when its reference is ready, with price/percent/ATR units separately defined.
- [ ] Any FVG/OB extension has causal specification and mirrored regressions; unsupported Breaker/IFVG/propulsion classifications stay unavailable.
- [ ] Historical reaction calibration is versioned descriptive data with readiness/sample counts, not invented confidence/profitability statistics.
- [ ] Optional bounded append-only CSV/journal (disabled by safe default), schema version, stable evaluation IDs, error handling and rotation; no silent file truncation.
- [ ] Structured debug facts/path/score/zones/triggers and stage timings, with bounded overhead and no per-tick unbounded I/O.
- [ ] Missing external/HTF data retries without waiting indefinitely for another chart bar; no stale alerts and no tester-specific unsupported assertions.

## Native compilation and test runbook — mandatory

No terminal or MetaEditor was found by the recorded PATH/bounded filesystem probe. The following steps are **instructions, not executed results**. Do not substitute a Python/C++ adapter result for any gate here.

1. Copy `Include/QSMC` to the terminal data directory's `MQL5/Include/QSMC`, `Scripts/QSMC` to `MQL5/Scripts/QSMC` and the indicator to `MQL5/Indicators`.
2. Compile **every** indicator/script and its includes in MetaEditor. Save actual compiler build, full log and exact source commit. Require **0 errors / 0 warnings**. The current original tests contain invalid field/type usages: fix them first; do not ignore failures.
3. Run all 32 scripts in old DoD groups A→E (`QSMC_v1.70_Definition_of_Done.md`); inventory is repeated in `review.json.native_tests`. Save actual Experts log, test name, input data and terminal build.
4. Run the three additional scripts: `Test_ChartZones`, `Test_TreeReview`, `Benchmark_TreeReview`. The defect-revealing TreeReview tests are not passes merely because they execute. Capture each FAIL/PASS line.
5. Run all new regression scripts introduced by development, including before/after evidence; update the inventory instead of freezing the count at 35.
6. Match native fixtures to Python inputs and compare field-by-field numeric/state/time/ID outputs. Disclose any intentional model divergence. Whole-shell replay must include context and rendering manifest, not just Engine state.
7. Run native chart lifecycle/visual/DPI/ownership checks and interrupted/unavailable-history/retry/alert checks, including tester cases where supported.
8. Profile 1,500 closed M5 bars on actual broker XAUUSD and BTCUSD symbols (record suffixes). Record digits/point, time bounds, data availability, server timezone, terminal build, hardware and full repetitions/median/worst timings. Split acquisition, integrity, detection, lifecycle, context/MTF, decision, snapshot, dashboard/chart enqueue/render/cleanup and journal costs using `GetMicrosecondCount`. Existing benchmark covers only part of this requirement.
9. Require **recompute <50 ms / reevaluate <5 ms** under the agreed measured workload. Never report these targets as achieved from static complexity or synthetic Python timings.

## Release documentation and final handoff

- [ ] README/CHANGELOG/architecture/DoD show actual implemented behavior and remaining limitations, not blanket completion claims.
- [ ] Compatibility `.set` presets reflect implemented inputs only; no preset for a nonexistent mode.
- [ ] After all gates pass, set `SVP_VERSION` and indicator `#property version` to 1.80 consistently, with release commit evidence. **No version bump during this incomplete audit.**
- [ ] Final ten-part handoff: scope/verdict; evidence; fixes; source/test changes; red→green results; native/performance/visual results; unverified items; decisions/questions; backlog; exact successful commits and branch.

Current disposition: **WORKS WITH DEFECTS; release blocked; Phase 2 in progress; Phase 3 not complete.**
