# QSMC v1.80 — four-area API safety closure audit

2026-12-20 · branch `arena/be515489-pio`

**Four requested blockers CLOSED under the stated local contracts. Full153 tests PASS. Native MQL5 verification UNVERIFIED. Overall Phase2/native transactionality is NOT certified. No mirrored trigger retreat/reconfirmation, dashboard redesign, chart lifecycle changes or new analytical features were started.**

This is the current audit. It updates the older [transaction ownership/commit-order map](QSMC_v1.80_Transactional_Audit.md) and [API safety inventory](QSMC_v1.80_API_Safety_Inventory.md), retaining historical failing evidence rather than overwriting it.

## 1. Ordered fixes and reproducible evidence

| Order / issue | Before | After and full suite | Evidence |
|---|---|---|---|
|1. `v170_small_allocations` |2 missing-bound assertions fail before unsafe baseline indexing |2 injected allocation/retry tests green; full136 PASS | `tools/audit/evidence/v170_small_allocations.json` |
|2. `explicit_context_outcomes` |6 failures: missing outcome APIs plus actual swallowed small-array/VWAP rejection |6 green; full142 PASS | `tools/audit/evidence/explicit_context_outcomes.json` |
|3. `direct_mtf_acquisition_staging` |4 destructive-MTF failures,2 acquisition cases already green after step2 |6 green; full148 PASS | `tools/audit/evidence/direct_mtf_acquisition_staging.json` |
|4. `ring_double_safety` |4 failures,1 prior wraparound case green |5 green; full153 PASS | `tools/audit/evidence/ring_double_safety.json` |

Each issue has a separate production/test/evidence/inventory commit. Each full run also passed the reference harness, approximate static checker and Python compileall. Final checker:88 files/309 definitions/1466 arity checks/183 ambiguous skips/0 reported failures. No tests removed. All134 pre-existing test cases are retained; one old SetLevel assertion expecting destruction was explicitly updated to the user-required preservation contract after its failure was observed. A corresponding native fixture expectation was updated but not executed. No frozen policy baseline was regenerated.

**Policy preserved:**405 frozen Engine outcomes,54 legal vectors,24 Tree/Engine disagreements;14 original inputs/defaults; Engine.Decide/Assemble final authority; Tree diagnostic; confirmed triggers0/unscored. Corrected same-timestamp/cutoff retries and repeated identical success remain deterministic in the host tests.

## 2. Explicit outcome contract

`QSMC_ContextOutcome` is returned separately from committed data:

- **READY:** complete validation/calculation for the supplied data succeeded; atomically replace the caller's local payload at the documented boundary. Individual optional diagnostic fields can still be unavailable, with their existing flags.
- **UNAVAILABLE:** expected optional-feed/history/readiness absence. Do not replace previous caller data. The live shell uses newly zeroed scratch and zero counts, so an absent frame cannot contribute a retained old vote. Short diagnostic history/zero ATR, missing optional feed, no closed bar by cutoff or no ready MTF frame are not arithmetic failures.
- **REJECTED:** invalid dimensions/enums/data, failed allocation/copy/swap, unexpected provider errors, or eligible calculation rejection. Do not replace previous caller data and do not commit the shell evaluation.

Required primary chart history is validated before staging. MTF and optional peer **absence** retains approved neutral abstention; invalid delivered MTF/peer data is rejected, not labeled a valid neutral context. V170 rejects invalid required local input and failed eligible diagnostics. The live path checks both acquisition and MTF/V170 outcomes before Snapshot/Dashboard construction and final commit.

Native provider absence codes presently admitted are0,4301,4302,4401,4403,4405. Other errors reject conservatively;4004 is explicitly a resource rejection. Actual broker/terminal error behavior remains unverified. ResetLastError and history loading are terminal side effects, not rolled-back analytical state.

Legacy bool/count/void adapters remain for compatibility. They preserve previous payload on failure/absence but cannot express the full distinction. **Never infer current success from retained validity or use a legacy bool/count as live publication authority.** Callers must honor the returned outcome. Struct payloads do not self-invalidate on a rejected attempt, because doing so would violate preservation.

## 3. Allocation and arithmetic propagation audit

### Direct V170 arrays

| Array | Guard / failure action |
|---|---|
| `primary_prefix[n]`, `peer_prefix[peer_n]` | Exact resize and copy counts checked; REJECTED before publication |
| `b[3]`, `w[3]` | Both resize counts checked before any index write; REJECTED before result mutation |
| Fixed `hours[24]` result | TimeCycles.Build must return24; its resize/output failure propagates as REJECTED |

Transitive workspace allocations are also checked by their existing leaf APIs, whose rejection is now consumed: Nodes32-bin histogram, VolumeProfile32-bin histogram and SmcX feature range array up to50 elements. Allocator fault tests exercise the small arrays, histogram, features and hour result through the actual shell and verify complete committed-state invariance. Peer-prefix allocation/exact-copy tests remain green. Native fixed-array resize behavior is not modeled faithfully by the vector bridge and must be compiled/run in MT5.

Eligible Session/calendar, ATR, Regime, Auction, Wyckoff, Delta, SMT arithmetic, Nodes/Profile, midnight-distance, VWAP, features and confluence calculations cannot fail and silently leave ready zero facts. Expected missing windows/flat ranges/no volume/no prior-day/no alignment are classified before invoking the corresponding required leaf computation. An UNKNOWN auction **with a computed valid ratio** remains legitimate inconclusive analysis, not failure; the ratio-output success sentinel distinguishes it from rejection. All-neutral diagnostic confluence has no vote denominator and remains an abstention. SMT start-anchor/decision logic was not changed.

The finite-extreme VWAP-overflow regression demonstrates a formerly swallowed arithmetic error now preserving the prior whole V170 result and recovering after correction. This is guarded finite arithmetic, not an exact-real arithmetic or all-double proof.

## 4. Precisely protected mutable state

| Owner / state | Protection now established locally |
|---|---|
| Live Engine's19 non-store fields, including processed clock/failure flag/biases/swings/structure references | Staged evaluation and joint copy preflight unchanged. Context rejection now propagates before any live copy. Source-schema/explicit-field fingerprints, fresh replay and repeated input tests remain green. |
| Registry, Zones, Liquidity: every live record/id/transition time, seq/count/store clocks and decay clock | Remain owned by staged Engine. The new inner context failures leave their complete live logical state unchanged, as well as all original transaction-fault tests. |
| Integrity: capacity/count/retained96-bar tail/last clock/ready | No commit on rejected context; final destination/source preflight still precedes bounded copies. |
| Shell LatestMTF/LatestV170 and closed-time/output/retry globals | Unchanged on REJECTED; expected UNAVAILABLE is handled only through fresh local absence before a labeled partial publication. Comment/object-coordinate mock state and alert/Print counts remain part of shell fingerprints. |
| Direct V170 caller result | Every declared field, validity/narrative and all24 buckets retained on non-READY; only a fully successful local result replaces it. |
| Direct MTF scalar/level/aggregate outputs | StructureBias uses local bias. BuildLevel/AggregateOutcome/EvaluateOutcome/Evaluate5Outcome use local fixed structs and replace only on READY. No-ready/invalid calls preserve previous bias/ready/asof/bars and all aggregate fields. Every frame is built in fresh scratch, not copied from old output. |
| Direct acquisition caller's MqlRates array and bar count | CopyRates receives scratch. Selected closed prefix allocated/copied/validated locally. Checked ArraySwap commits only after preparation; bar count written only after success. Failure/absence leaves both prior values unchanged. Same-cutoff allocation/short-copy/swap failure and corrected retry tests pass. |
| Snapshot, Dashboard, Narrative caller-owned results | Existing staging/validation/nonempty narrative and checked TryRender remain before causal commit; both Dashboard validations are covered. They are callback-local, not invented shell-global caches. |
| RingDouble: cap/head/count and entire backing array | TryInit prepares/zeros scratch and checks swap before committing metadata. TryPush validates structure/finite input before lazy initialization/writes; TryAt validates state/index/value before writing caller output. Invalid calls do not consume a slot or alter stored records. Explicit reinitialization can recover corrupted structural fixtures. |
| FastCursor/Replay/diagnostic health counters | Prior direct safety tests still green. Not Engine/shell-owned; no new instances or lifecycle behavior added. |

RingDouble details: valid explicit capacities1..65536, default lazy capacity64 unchanged. The65536 ceiling bounds auxiliary storage to512 KiB and is not a new analytical parameter. Invalid/nonpositive capacity now rejects instead of silently clamping. Partial rings require head==count; full rings allow any in-range head. Index calculation uses a bounded difference plus a single wrap; no signed `head-count+i+cap` chain. Capacity1/2/3/64/127 each receive2048 sequential pushes with **every retained index** compared to the exact expected oldest-to-newest sequence at every step. Empty/full states, invalid extremes, corrupt cap/head/count/storage, nonfinite samples, failed init/default-init/swap and recovery are covered. ValidState is structural, not a scan of unused memory or a guarantee against arbitrary external private-memory corruption.

## 5. Guarantees NOT established

1. **Native MQL5 compilation/execution:** still UNVERIFIED for the indicator and all44 scripts. C++ vector translation is not MQL5 dynamic/fixed-array initialization, ArraySwap, series-flag, string or struct assignment semantics.
2. **Native allocation/fatal failure atomicity:** tests inject returned failures from modeled primitives. Native stack/heap exhaustion, implicit snapshot/string assignment failure and interruption between the prevalidated Engine/Integrity/context copies have not been injected or proven rollback-safe. This is not a hardware/process-level atomic commit.
3. **Terminal/provider state:** CopyRates history/cache loading, last-error state and actual broker error taxonomy are external side effects. They are not rolled back. Host acquisition attempt counts are deliberately not committed analytical state.
4. **External presentation/journaling:** native Comment/Alert delivery, Experts/Journal contents, chart object queue/properties/visuals and post-commit ObjectMove/ObjectSet errors remain unverified. There is no internal durable journal to claim invariant; mocks observe Print/alert call counts, not native journal delivery. Chart lifecycle remains unchanged.
5. **Memory/aliasing/concurrency:** no proof about padding, native spare uninitialized backing slots, arbitrary private corruption, output-reference aliasing into arrays being swapped, concurrent external writes or nonserialized event execution. Public callers must not supply invalidating alias relationships.
6. **Exhaustiveness/performance:** named finite extremes and property sequences are tested, not every floating-point distribution, huge platform dimension or all terminal sessions/DST conditions. Native1500-bar timing and staging overhead remain unverified.
7. **Unrelated inventory residuals:** SymbolProxy's count-domain contract, native fixture/schema repairs, displayed-value provenance and other broader Phase2 release gates are not certified by closing these four areas.

**VERIFIED:**153 available local tests and the stated source/control-flow contracts. **REFUTED:** earlier silent context failure-as-neutral and destructive direct MTF behavior. **UNVERIFIED:** native execution and complete native transactionality.

## 6. Native acceptance / next boundary

In MetaTrader5, copy Include/QSMC, the indicator and Scripts/QSMC into matching MQL5 directories. Compile the indicator and all44 scripts in MetaEditor and retain logs requiring0 errors/0 warnings; run each script and inspect every FAIL (a final PASS label is not sufficient). Repair known fixture/schema defects without weakening validation. Exercise native optional-history absence vs malformed/resource failure, corrected same-timestamp retries, dynamic/fixed ArraySwap and allocation/copy/assignment behavior. Retain Experts/Journal logs and perform visual/multi-instance/reinit/cleanup checks and XAUUSD/BTCUSD M5 1500-bar recompute<50ms / reevaluate<5ms measurements.

No native pass is claimed here. The requested four-area local closure is complete; mirrored trigger lifecycle work remains **not started**, as explicitly requested.
