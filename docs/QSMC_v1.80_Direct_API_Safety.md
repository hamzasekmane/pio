> **Historical78-test checkpoint, not current status.** Superseded by [API Safety Inventory](QSMC_v1.80_API_Safety_Inventory.md) and [Transactional Audit](QSMC_v1.80_Transactional_Audit.md). Earlier evidence below is retained for provenance; its “current” and “next” sections describe that earlier checkpoint.

# QSMC v1.80 — Direct-API raw-safety checkpoint

2026-12-20 · branch `arena/be515489-pio` · **INCOMPLETE / release BLOCKED**

This supersedes the direct-API status in the earlier correctness checkpoint. It is not a Phase2 completion report. No dashboard redesign, order/trade execution code, new scoring model or input/default change was introduced.

## Completed isolated changes

| Commit | Change | Recorded red → green |
|---|---|---|
| `0410a88` | Registry validates before ID allocation/compaction or causal timestamp updates; two-pass all-entry arithmetic preflight; same-time retry | 5 failing tests → 6 passing tests (batch/reset extension); full50 |
| `ed74171` | Percentile bounds/nonfinite/p validation and overflow-safe opposite-sign interpolation | 4 failing → 4 passing; full54 |
| `318954c` | Direct zone/liquidity store validation, duplicate/stale protection, safe zone indexes and decay guards | 5 failing → 5 passing; full59 |
| `30adf7a` | Core scalar/swing and FVG/OB direct validation, safe OB dimensions and initialized success output | 4 failing → 4 passing; full63 |
| `9b541be` | Diagnostic rate detectors validate the consumed closed prefix before indexing or resetting caller output | 14 red tests (24 assertions including subtests) → 15 passing tests; full78 |

Exact commands, stdout/stderr, exit codes, source hashes and HEAD provenance are preserved under `tools/audit/phase2_results.json.correctness_continuation` in `direct_registry_safety`, `direct_percentile_safety`, `detector_books_safety`, `structure_detector_safety`, and `diagnostic_detector_preflight`. `review.json.development.correctness_runs` indexes them.

Two failed intermediate runs remain available, not overwritten:
- Percentile `.after`: finite quarter-quantile results differed by a rounding ulp from an exact-equality oracle. `.after_2` uses a scaled 2*DBL_EPSILON interior tolerance, finite-result checks and exact endpoints.
- Detector books `.after`: an old capacity fixture inserted historical events after future invalidations. `.after_2` fills first, then invalidates, preserving all original identity/capacity assertions. The native counterpart fixture was corrected too.

The earlier checkpoint files were verified against their recorded production hashes and preserved in actual local commit `f856ce4`. Older checkpoint commit IDs are historical references, not assumed present in this checkout.

## Current verification — limited to the tested contracts

- **78 local tests PASS**, including frozen54 legal vectors,24 Tree/Engine disagreements and405 Engine outcomes, plus14 input declaration/default preservation.
- Reference harness exit0; historical OLD18pass/19fail remains a separate old-model comparison.
- Approximate checker: **85 files /266 definitions /1314 arity checks /179 ambiguous skips /0 reported failures**. Its known schema/type/scope gaps remain.
- Python syntax checks and `git diff --check` pass.
- Tests use actual source through a limited C++ bridge and synthetic host mocks. **NOT native MQL5 compilation, ABI, chart behavior or performance evidence.**

Registry failure is return0/no mutation; Update rejection is a no-op. Positive chronological times, finite shaped OHLC, nonnegative volume/spread and finite nonnegative distances are required. Invalid registration cannot reclaim capacity or consume an ID. Existing zero sentinels for absent expiry/invalidation/target and absent zone(0,0) remain. Identical valid registration identities remain stable even after the event's timestamp; new past events are rejected. Corrected rejected updates can retry at the same timestamp.

Percentile retains its legacy return0 failure sentinel, also a possible valid quantile. Its prefix is read-only. Nonfinite samples outside the supplied prefix do not invalidate the prefix. Empty/invalid counts, invalid p, NaN/infinity, one element, extreme finite endpoints, repeated results and corrected retries are covered. Missing guards were asserted before invoking unsafe baseline OOB/NaN-index/huge-count calls; no such baseline execution is claimed.

## Public analytical entry-point audit matrix

**VERIFIED below always means the stated local tests only.** SOURCE GAP means source inspection found missing checks, not a native runtime reproduction or a completed fix. Raw-prefix safety does not imply auxiliary-parameter or derived-arithmetic safety.

| Surface / public entries | Current coverage and remaining gap |
|---|---|
| SignalRegistry constructor, Clear, Count, Get, Register, both Update overloads | Raw validation, IDs, capacity rejection, invalid enums/times/numbers/zones, stale registration, same-time recovery, duplicate update, late-entry overflow transaction and reset covered locally. Retreat/reconfirmation and full mirrored terminal precedence remain a separate task. |
| Math::Percentile | Completed stated local count/p/nonfinite/extreme/interpolation/no-mutation tests. Failure sentinel is intentionally ambiguous0. |
| Math::ATR_SMA | Earlier prefix/count/nonfinite/overflow checks tested; failure output deliberately cleared0. |
| Math::Clamp/Lerp/Logistic/TrueRange/BinIndex/DayStart | SOURCE GAP: not uniformly defensive direct APIs. In particular BinIndex can convert nonfinite derived ratios to an index; general Lerp still overflows b-a. Percentile's local correction does not fix unrelated callers. |
| Core::ConfirmSwing/ClassifySwing/BreakAt/EvaluateBreaks/StructureBreak | Prefix/scalar/time/enum raw rejection and repaired retry covered. Disabled Engine level semantics unchanged; no new break-selection policy. |
| QSMC_Zones::DetectFVG/DetectOB | Raw consumed-prefix checks, invalid middle candle, safe lookback dimensions, initialized success output and same-index recovery covered. Wider boundary/extreme/property tests remain. |
| CQSMCZones constructor/Clear/Count/Get/Add/Update/Decay | Invalid Add, invalid Get, malformed update/retry, stale/repeated update, invalid/backward decay covered. Additional capacity, reset and multi-zone property tests remain; no native certification. |
| Liquidity::PDH_PDL/ClassifySweep/EqualLevel; CQSMCLiquidityBook constructor/Clear/Count/Get/Add/Invalidate/Process | Raw store guards and repeated identical observations tested; retention/capacity tests pass. Distinct events still merge under the existing tolerance rule. More mirrored/time/capacity edge coverage remains. |
| TemporalOB::AgeWeight/ApplyDecay | Invalid half-life and event/as-of ordering guarded; book smoke tests cover no corrupt strength. Direct extreme-time/property tests remain. |
| Auction::Classify; RegimeDetector::Detect | Raw-prefix bounds/nonfinite rejection verified. SOURCE GAP: threshold validation, intermediate sum/range/ratio overflow, insufficient-window output preservation. |
| Delta::Estimate | Slice dimensions use subtraction-safe checks; prefix rejection verified. SOURCE GAP: very wide finite ranges can overflow the `2*(close-low)` numerator. |
| Nodes::Build; VolumeProfileEngine::Build | Raw-prefix rejection verified. SOURCE GAP: bins/allocation handling, finite typical-price/histogram geometry/intermediate arithmetic and atomic failed output; profile fraction NaN. |
| Wyckoff::Detect | Raw-prefix rejection verified. SOURCE GAP: tolerance validation, finite range/tolerance boundaries and normalized position; short-window atomicity. |
| SMT::Compare | Raw-prefix rejection verified. SOURCE GAP: finite return arithmetic. Exact start-anchor alignment is still unresolved and intentionally follows mirrored lifecycle work per the requested task order. |
| MO::Get | Raw-prefix rejection verified. SOURCE GAP: subtraction overflow and coherent failure output for missing prior-day anchor. |
| Context::InWindow/Evaluate; Session::InHours/PriorDay/Build | Raw-prefix rejection verified (including PriorDay's untouched result on raw failure). SOURCE GAP: hour/anchor/calendar conversion contracts and Context weighted-product/sum overflow. |
| SmcX::Extract | Raw-prefix rejection verified. SOURCE GAP: NaN/infinite/tiny ATR, finite normalized features, insufficient-history failed-output atomicity. |
| TimeCycles::Build/Get | Raw-prefix rejection verified. SOURCE GAP: sum overflow, allocation/calendar-conversion checks, defensive bucket Get and result-array failure atomicity. |
| AOI::Nearest | SOURCE GAP: n>array size, finite price/scale/zone geometry/strength, derived distance, output atomicity. Not fixed by rate validation. |
| ConfluenceMatrix::Evaluate | SOURCE GAP: missing biases-array bound, invalid bias/weights and sum/denominator overflow; output resets before validation. |
| Fund::Evaluate | SOURCE GAP: future/stale/invalid time and numeric observations, age subtraction and OI division overflow, coherent rejected output. |
| Strong::Score/IsStrong | SOURCE GAP: NaN/infinity/out-of-range inputs not explicitly rejected. This remains diagnostic heuristic context, not approved trigger scoring. |
| Decision::Assemble; Tree::Decide; Engine::Decide | All legal frozen policy cases verified. SOURCE GAP: invalid externally cast enum inputs are not uniformly rejected. Do not change legal tallies/authority while fixing that. Tree stays diagnostic. |
| MTF::StructureBias/SetLevel/Aggregate/Evaluate/Evaluate5 | Earlier rate/count/swing bounds verified. SOURCE GAP: externally supplied aggregate enum/readiness/time contracts and transactional multi-output failure semantics require direct tests. |
| V170::Evaluate | Earlier prefix/ATR/peer dimensions and clear-on-failure behavior verified. SOURCE GAP: invalid bias inputs, propagated derived diagnostic failures and complete finite-result contract. A valid prefix alone is insufficient. |
| Engine::Process (both overloads), Reset, state getters; ValidateEngineParams/TargetFor | Raw malformed-prefix rejection before mutation verified; getters use guarded stores. SOURCE GAP: finite extreme target/midpoint/tolerance arithmetic and time+expiry overflow can still arise after causal work begins; aggregate Engine/snapshot transactionality is not proven. |
| Analysis::Build; ResetAnalysisSnapshot/ReferenceDistances; CopyClosedContext | Existing publication/reset/readiness/distance/context tests verified for their fixtures. SOURCE GAP: externally supplied MTF/V170/parameter integrity, availability timestamp overflow and complete output/provenance transaction contract. |
| FastCursor::FirstUnprocessed/Commit/Reset/Last; Replay::Next/Begin/IsValid/Position; Scenario::Run | Supporting utilities, not detectors: SOURCE GAP in count bounds, chronology and mutation-before-validation. Scenario still uses a non-native `MqlRates.volume` field; native schema repair remains open. |

Formatting-only text/renderer helpers are not promoted to analytical authorities by this audit. Their full snapshot provenance and native visual contracts remain separate Phase2 work.

## Next engineering task, in order

1. Finish diagnostic **finite-derived/auxiliary safety** regression-first: Nodes/Profile/BinIndex first (prevent unsafe numeric-to-index conversions), then sums/ratios/ATR/hours/bucket getters; keep rejected caller results transactional.
2. Close AOI/Confluence/Fund/Strong, invalid-enum aggregation and supporting utility gaps; prove Engine/snapshot finite-extreme/time-overflow rejection before any causal mutation. Run the focused and full suites and commit each isolated root-cause correction separately.
3. Only after Direct-API Raw Safety is complete, run mirrored trigger retreat/reconfirmation/eligibility/terminal-precedence tests; then SMT start-anchor and state-aware measured explanations.
4. Finish displayed-value snapshot provenance before any dashboard redesign; remaining incremental rendering, ATR/panel/journal/calibration/session work is still pending.

## Native acceptance / how to run

**43 native scripts, all compilation/execution UNVERIFIED.** New native smoke files are `Test_RegistryRawSafety.mq5` and `Test_PercentileRawSafety.mq5`; `Test_LiquidityRetention.mq5` has a corrected chronological fixture. These do not cover all diagnostic-leaf cases yet. Existing native scripts may initialize incomplete OHLC/prior timestamps; repair fixtures without weakening the new production validation. Native schema issues (including MqlRates.volume in Scenario) must not be hidden by the host bridge.

In a MetaTrader5 terminal, copy repository Include/QSMC into MQL5/Include/QSMC, the indicator into MQL5/Indicators, and Scripts/QSMC into MQL5/Scripts/QSMC. Compile the indicator and **every current script** in MetaEditor; retain compiler logs and require0 errors/0 warnings. Run each script on a chart, retain Experts/Journal logs and inspect every FAIL (an ending message is not an all-tests-pass result). Add native malformed-input/retry, mirrored parity/replay and chart lifecycle checks. Native XAUUSD/BTCUSD M5 1500-bar recompute<50ms and reevaluate<5ms measurements, visual/DPI/multi-instance/reinit/cleanup gates remain mandatory and untested here.

**Engine.Decide/Assemble sole authority; confirmed triggers unscored; all14 legacy inputs/defaults unchanged. Phase2 is not complete.**
