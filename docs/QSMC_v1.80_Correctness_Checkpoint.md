# QSMC v1.80 correctness checkpoint — 2026-12-20

**Phase 2 NOT COMPLETE. No v1.80 release/version bump.** Branch `arena/be515489-pio`.

> **Historical checkpoint preserved in `f856ce4`.** For subsequent Registry, Percentile, detector-store/structure and diagnostic-prefix fixes, the latest78-test local result,43 native scripts and remaining direct-API gaps, see [Direct-API safety checkpoint](QSMC_v1.80_Direct_API_Safety.md). The results and next-task text below describe the earlier44-test checkpoint, not current completion. Earlier commit IDs are historical provenance references and are not assumed present in this checkout.

## Implemented in this continuation

| Isolated change | Failing baseline → final focused result | Successful code commit |
|---|---|---|
| Historical context cutoff + same-bar missing-context retry/backoff, no late alert | 3 failures → 3 passes | `ca9b4e0656ece126cbd9d9539694fe93576920cd` |
| Finite/shape/chronological closed-prefix validation before mutation/publication; guarded ATR/MTF; clear failed context | 6 failures → 6 passes | `218574b5d9971e94e5914d1830f345fe634be612` |
| Static checker recognizes SAnalysisSnapshot, including a genuine bad-field negative test | 2 failures → 2 passes | `943849d4e393453da480ac57c7053da3976d9e2f` |
| Distinct current trigger/invalidation reference distances from the same snapshot close; ID-bound view records | 3 failures → 3 passes | `fbca52361f4a985c27d7d3f7e89555d927ebbaa1` |

The distance fix's first full run failed on64 checker false positives. That result is retained, not discarded. Independent positive/negative checker tests reproduced its missing-type bug; the repaired checker and the distance fix were committed separately. Final green evidence is `distance_references.after_2`, not the failed first attempt.

## Exact evidence and scope

- `tools/audit/phase2_results.json.correctness_continuation`: before/after commands, complete stdout/stderr/exit codes, source hashes and HEAD provenance.
- `tools/audit/review.json.development.correctness_runs`: evidence index; baseline Phase1 data remains historical.
- Final available local suite: **44 tests pass**; locked54 legal vectors,24 disagreements and405 Engine output/bias/score cases remain unchanged.
- Original Python harness exit0: NEW37/0, ENGINE179/0. OLD18pass/19fail is deliberately separate historical comparison, not current acceptance.
- Approximate checker:83 MQL files /261 definitions /1252 arity checks /173 ambiguous skips /0 reported failures. Known schema/scope/model limitations remain; this is not a compiler certificate.
- All14 input declarations/defaults are unchanged. Engine.Decide/Assemble remains the sole final authority; diagnostic Tree is not promoted; confirmed triggers contribute0.
- Tests use actual source through a limited C++ syntax bridge and explicit terminal host mocks, plus Python/integrity checks. **NOT native MQL5 compilation/execution.**

Native smoke scripts added: `Test_RawDataSafety.mq5`, `Test_DistanceReferences.mq5`. Total41 native scripts; none compiled/run here. The fresh bounded toolchain probe is recorded under review.json development metadata.

## Remaining blockers — in requested engineering order

1. **Context/runtime acceptance:** real CopyRates historical boundaries, missing-data recovery timing and broker session/DST/holiday behavior require native evidence. Current retry runs on later OnCalculate events with one-second backoff; there is no timer refresh when no calculation event arrives. No arbitrary age threshold for valid historical session bars has been invented. A context-only republish retains the evaluation identity; journaling will need an explicit revision contract.
2. **Raw safety is not exhaustive:** live/aggregate paths now preflight history, but direct legacy API calls still need audit and guards. In particular `CQSMCSignalRegistry::Register/Update` can be invoked without the Engine preflight, `QSMC_Math::Percentile` has unchecked count/nonfinite inputs, and not every detector leaf has been proven safe for malformed dimensions/extreme arithmetic. Native malformed-data injection and original test-fixture/schema repair remain open.
3. **Distance native acceptance:** mirrored/current/new-detection/source-freeze cases pass locally; terminal formatting and live chart displays remain unverified. No monetary-risk interpretation is attached to quote-price distances.
4. **Trigger lifecycle/eligibility:** confirmed state can remain latched on retreat; approaching/waiting retreat/reset rules, prior-bar readiness, expiry/invalidation/target precedence, duplicate-bar behavior and current-vs-historical zone eligibility need mirrored regression coverage and minimal independent fixes. Existing COMPLETED means historical analytical target visit, not a fill. No trigger scoring may be introduced.
5. **SMT/explanations:** exact start-anchor alignment is still missing from SMT (end-time matching alone is insufficient). WAIT explanations still lack complete measured failed predicates, neutral structure can be named as a positive contribution, and required-confirmation prose can appear on already-confirmed/terminal states.
6. **Full snapshot provenance gate:** current freeze tests, ID matching and snapshot-only live call paths are partial evidence, not a complete field-by-field proof of every displayed value/metadata/derived number. Establish a producer→snapshot→consumer matrix with cross-consumer tests before dashboard redesign. **No redesign started.**
7. **Rendering/object lifecycle:** chart still clears/recreates rather than incrementally reconciling. Object limits/ownership/stable IDs, multi-instance cleanup, reinit/timeframe/input-change behavior, pixel/DPI/visual correctness and performance need implementation/tests. Host-mock object commands are not native chart proof.

**Cross-cutting release blockers:** actual MetaEditor all-unit0error/0warning compilation, all41 native script runs (plus later tests), real data parity/replay, visual lifecycle checks and1500-bar M5 XAUUSD/BTCUSD <50ms recompute /<5ms reevaluate remain UNVERIFIED. Broader original mission upgrades (ATR mode, expanded rendering/panel, journal/calibration/historical session contracts) are also unfinished; acceptance gates are not downgraded.

## Next recommended engineering task

Finish the remaining **priority2 direct-API safety pass first**: regression-first finite/bounds guards for Registry.Register/Update and Math.Percentile, including bad input followed by a corrected same-time retry with no prior mutation. Then move directly to mirrored confirmation→retreat→reconfirm and terminal-precedence tests (priority4), without changing Engine authority, trigger scoring or any input default. No further policy-A confirmation is needed.
