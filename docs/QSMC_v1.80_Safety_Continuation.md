# v1.80 Arithmetic/API safety — continuation

Phase2 remains incomplete. Engine.Decide/Assemble remains authoritative, Tree diagnostic, confirmed triggers unscored; frozen policy405/54/24 and14 input names/defaults are unchanged. Native compilation/runtime/visual/performance remain UNVERIFIED.

## Milestone9: Cursor/Replay boundary validation

Actual-source host bridge: **4 red -> 4 green; full118 PASS**. Reference harness, static checker and Python compilation exit0. Checker:86 files/296 definitions/1452 arity checks/183 ambiguous skips/0 failures. Exact evidence: `tools/audit/evidence/cursor_replay_boundaries.json`; full worktree history is also retained in `phase2_results.json`.

FastCursor now bounds count before indexing, validates the full requested prefix, distinguishes malformed input (`-1`) from the valid empty prefix (`0`), and leaves the committed clock unchanged on rejection. Replay validates before publishing index/advancing cursor/previous timestamp, rejects rewritten last-consumed timestamps, and permits corrected input at the same position. Exhaustion, invalid late suffix, malformed OHLC/volume, count extremes, empty input and reset/restart are covered. Unsafe oversized baseline reads were not executed: the red test first requires the absent bounds guard.

Contract clarification: Replay.IsValid describes committed state, not validity of the last rejected attempt. Invalid attempts return false without corrupting it; callers must check Next's return. Invalid data no longer emits a usable index with IsValid=false. Full-prefix validation is deliberately uncached because arrays are mutable; repeated Next calls cost O(n²) for a complete replay. Neither helper is used by the production indicator/Engine; native/performance acceptance is still outstanding. Replay does not fingerprint all previously consumed contents; Begin is required for historical rebuilds.

### Repository-state limitation

At continuation start local HEAD was `24f947c`, despite prior conversation reporting later commits. Prior implementation/test/document/evidence files were present as modified/untracked worktree content. No reset, checkout, cleanup or overwrite of that work was performed. This milestone commit intentionally isolates its two headers, regression file, this log and extracted evidence; it does not repackage all inherited changes. Evidence tests the complete existing worktree, not this commit applied alone to the original baseline. Earlier reported commit objects are not asserted to exist locally.

### Next gates

Continue auxiliary arithmetic/counter/provenance audit and coverage inventory. Native44-script compile/run, fixture/schema repair, snapshot assignment/allocation behavior, chart queue rollback and1500-bar timing remain unverified. No lifecycle/retreat/reconfirmation or SMT-policy work started.

## Milestone10: diagnostic health arithmetic

`health_metrics_boundaries`: **2 red -> 2 green; full120 PASS**, harness/checker/syntax exit0; checker86 files/296 definitions/1452 arity checks/183 ambiguous skips/0 failures. Exact evidence is in `tools/audit/evidence/health_metrics_boundaries.json`. Duration setters now reject NaN/infinity/negative samples without replacing the last finite measurement;0 and DBL_MAX remain valid diagnostic durations. Processed/duplicate/reset counters saturate at signed32 maximum rather than wrap; ordinary increments and unrelated fields are unchanged. Unsafe baseline counter overflow was not executed; a missing-bound assertion fails first. These counters do not determine analytical scenarios.

Only the health-class hunk is staged from Metrics; inherited Normalize guards are preserved as unstaged work, not attributed to this fix. Native behavior remains UNVERIFIED.

## Milestone11: direct V170 evaluation publication

`direct_context_publication`: **3 red -> 3 green; full123 PASS in after_2**, harness/checker/syntax exit0; checker86 files/296 definitions/1452 arity checks/183 ambiguous skips/0 failures. Exact evidence (including failed first full run): `tools/audit/evidence/direct_context_publication.json`.

V170.Evaluate now builds a fresh local result and publishes only on success. Invalid rates/ATR period/bias reject without clearing or modifying any previous context/narrative field. Allocation and exact-copy counts for both optional-peer prefixes are checked before Compare; resource failure rejects the attempted evaluation without modifying the prior output. Tests serialize every declared V170 result field and all24 hour buckets, inject both prefix allocation/short-copy failures independently, and compare corrected same-input retry/identical repeat with a fresh evaluation. Bridge allocator fault injection is NOT native OOM/assignment proof. Missing/invalid optional peer data retains the pre-existing local-context behavior; SMT alignment and analytical policy are unchanged.

First after run: focused3 PASS, full123 had1 failure from an older raw-data test requiring destructive output clearing. That test now explicitly requires preservation on zero-ATR/short-input failure, consistent with transactional publication. Shell/Analysis transaction tests still pass. Callers must check the returned bool, not infer success from retained valid facts. Final `.after_2` is green; failed `.after` remains retained.

Repository-state note: because V170's prefix/finite validation and raw-data tests were inherited but not tracked at continuation start, committing the corrected V170 header and its updated raw-data test also captures those existing guards/fixtures in those two files. The newly reproduced issue is only staged result publication plus checked peer buffer preparation; prior guards are not claimed as new work.

## Current local coverage and explicit residuals (123-test checkpoint)

| Surface | Evidence/status |
|---|---|
| Cursor/Replay | Milestone9, four direct regression tests; empty/count/chronology/nonfinite/retry/position bounds guarded. Complete replay O(n²), not native timing proof. |
| Health metrics | Milestone10, two tests; duration domains and saturating diagnostic counters. |
| Direct V170 | Milestone11, three tests; complete-field preservation and peer-prefix allocation/copy injection. Other diagnostic leaf failures retain existing availability/fallback semantics; no blanket aggregate-hardness claim. |
| Profile/AOI/Confluence/Registry/Engine/publication/views | Earlier worktree suites remain green; see phase2 log milestones1–8 and per-issue evidence.123 passes are not an exhaustive proof for all doubles, aliases, native allocation or every public helper. |
| TrueRange propagation audit | Current ATR_SMA and Auction callers first use QSMC_ValidateRates, which already rejects nonfinite h-l/h-prev_close/l-prev_close. The suspected overflow-to-zero path in those callers was not reproduced; no speculative policy change made. Direct scalar TrueRange retains documented ambiguous0 sentinel. |
| Scenario.Run | SOURCE GAP: count-vs-array bounds/allocation/results publication and native MqlRates.volume schema still need regression-first repair. This is a test/replay utility, not production Engine authority. |
| MTF direct helpers | Destructive failed-output behavior in StructureBias/SetLevel/Evaluate needs explicit direct-API contract review; shell staging alone does not prove all helper calls transactional. Preserve intentionally supported partial-data availability. |
| Remaining closure | Refresh older direct-API matrix (it is a78-test historical checkpoint), audit other direct helpers and native fixtures, verify displayed-value provenance. Native44-script compilation/runtime/visual/performance and implicit array/struct assignment failure behavior remain UNVERIFIED. |

For native acceptance: copy Include/QSMC, indicator and Scripts/QSMC into matching MQL5 directories, compile indicator and all44 scripts in MetaEditor, retain logs and require0 errors/0 warnings. Run every script and inspect each FAIL, then visual/multi-instance/reinit/cleanup and XAUUSD/BTCUSD M5 1500-bar recompute<50ms / reevaluate<5ms checks. No local source bridge result satisfies those gates. Phase2 remains incomplete; lifecycle/retreat/reconfirmation and SMT policy changes remain deferred.
