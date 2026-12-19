# QSMC v1.70 — Phase 1.5 Report: Signal-Lifecycle Completeness

**Phase:** 1.5 (spec §7/§8) — the explanation payload every signal must
carry: detection reason, distance, required confirmation, invalidation,
target, and full transition timestamps; plus explicit enforcement evidence
for the confirmation rules (never confirm on the creation candle;
touch ≠ confirmation).
**Date:** 2026-12-19
**Status:** **PASS WITH CONDITIONS** (all deliverables executed in Python;
MQL5 compilation and test execution remain BLOCKED — no MQL5 toolchain,
re-verified this phase).

---

## 1. Architecture report

### What was added

| Component | File | Role |
|---|---|---|
| `QSMC_DetectionKind` enum (new) | `Include/QSMC/QSMC_Types.mqh` | Why a signal exists: NONE/BOS/CHoCH/MSS/equal level/sweep rejection/sweep acceptance/PDH/PDL/FVG/order block |
| `QSMC_Signal` fields (extended) | same | `kind` + `watching_time`, `approaching_time`, `waiting_time` — the transition timestamps that were missing (touch/confirmation/termination already existed) |
| Explanation helpers (new) | `Include/QSMC/QSMC_SignalRegistry.mqh` | `QSMC_DetectionKindText`, `QSMC_SignalStateText`, `QSMC_RequiredConfirmationText`, `QSMC_ExplainSignal` — composed on demand from stored fields; nothing derived is duplicated into the signal |
| `Register(..., target=0, kind=NONE)` | same | Kind recorded at registration; dedup key, capacity policy, and identity semantics unchanged; sentinel `Get()` initializes the new fields |
| `Transition()` (extended) | same | Records `watching_time` / `approaching_time` / `waiting_time` alongside the existing touch/confirmation/termination stamps |
| 8 engine call sites | `Include/QSMC/QSMC_SvpEngine.mqh` | Kind passed at every registration: equal level ×2, structure (BOS/CHOCH/MSS from the event), sweep (rejection/acceptance from the sweep result), PDH, PDL, FVG, OB |
| Snap mirror (extended) | `Scripts/QSMC/Test_EngineReplayDeterminism.mq5` | Per-signal serialization now includes `kind:watching:approaching:waiting` so replay determinism covers the new fields |
| Harness ports + fixtures | `tools/audit/qsmc_reference_harness.py` | Kind/timestamp fields, text helpers, `synth_reject()` fixture, 2 scenarios (15 assertions) |
| New test | `Scripts/QSMC/Test_SignalExplanation.mq5` | MQL5 mirror of all 15 assertions + direct registry unit tests (staged lifecycle with exact timestamps) |

### Design decisions (binding, per spec §7)

1. **Detection reason is stored, not derived.** `kind` is set once at
   registration from the event that produced the signal; it never changes,
   so explanations are replay-stable and identical between batch and
   chunked processing.
2. **Required confirmation is a pure function of direction** (close beyond
   the level *and* beyond the prior bar's extreme — exactly the `Update`
   rule), exposed as `QSMC_RequiredConfirmationText` rather than stored, so
   the explanation can never drift from the actual confirmation logic.
3. **Transition timestamps are written by the single `Transition` choke
   point** — one place to audit, impossible for a state change to occur
   without its stamp.
4. **Backward-compatible interface:** `kind` was appended after the
   defaulted `target` (both defaulted), so all 22 pre-existing test call
   sites compile unchanged; the engine passes it explicitly at all 8 sites
   (grep-verified).
5. **Confirmation rules were already structurally enforced** (the
   `bar.time <= available_time` guard blocks creation-candle transitions;
   ZONE_TOUCHED → WAITING_CONFIRMATION → CONFIRMED are distinct stages on
   distinct bars). Phase 1.5 does not change the state machine — it makes
   the rules *observable and testable* via timestamps.

## 2. Severity-ranked findings

| # | Sev | Finding | Status |
|---|---|---|---|
| F1 | MEDIUM | Signal explanations are bounded by `QSMC_MAX_SIGNALS` (128) with terminal-only eviction: during the rally FVG flood the registry compacts repeatedly, so by bar ~400 only the last ~29 signals remain — historical equal-level/CHoCH/sweep explanations are gone from memory | By design (memory bound, Phase 0 capacity policy); documented. Dashboard/persistence phases must consume explanations as they occur (event log) rather than reading the registry at end-of-history; raising capacity is a performance-phase decision, not a silent change |
| F2 | LOW | Detection kinds MSS, PDH, PDL are not produced by any current fixture (synth ends its structure at CHoCH, never rejects a session level) — their engine mapping is code-reviewed and their text/unit paths are tested, but no fixture observes them end-to-end | Documented; a session-boundary rejection fixture is deferred to a later data-rich phase |
| F3 | LOW | `distance` freezes at the last update of a terminal signal (stale by design — last observed distance) | Informational; dashboards should read `state` first |
| F4 | INFO | Sandbox re-cloned mid-session again (HEAD reset to baseline `fc8a8ca`, worktree intact, origin at `ecc0b3f`); recovered with `git fetch` + `git reset FETCH_HEAD` (mixed) — worktree diff then showed exactly the Phase 1.5 changeset | Resolved; recovery recipe validated a second time |
| F5 | INFO | `QSMC_ExplainSignal` formats numbers with `_Digits` of the running chart; the MQL5 test asserts the digit-agnostic prefix `level=10` | By design |

No CRITICAL or HIGH findings this phase.

## 3. Files inspected

- `Include/QSMC/QSMC_Types.mqh` (signal/state enums, struct layout),
  `QSMC_SignalRegistry.mqh` (Register/Update/Transition in full),
  `QSMC_SvpEngine.mqh` (all 8 registration sites, minified — extracted
  with `grep -o` for exact text), `QSMC_SvpLiquidity.mqh`
  (`ClassifySweep`/`Process` — confirmed transitions only ever return
  REJECTION or ACCEPTANCE, never NONE), `QSMC_SvpZones.mqh`,
  `QSMC_SvpV170.mqh`, `QSMC_SvpDecision.mqh` (no signal construction)
- `Scripts/QSMC/` — all 23 tests (Register call sites confirmed
  compatible with the appended defaulted parameter), incl.
  `Test_EngineReplayDeterminism.mq5` (Snap mirror) and the new
  `Test_SignalExplanation.mq5`
- `tools/audit/qsmc_reference_harness.py` (registry port, engine call
  sites, snapshot format)
- `git show ecc0b3f:...` / `git show f3dc1ec:...` — used to prove signal
  counts were unchanged across Phase 1.3 → 1.4 → 1.5 (338 registrations,
  29 surviving at n=400 in every version)

## 4. Files modified

| File | Change |
|---|---|
| `Include/QSMC/QSMC_Types.mqh` | `QSMC_DetectionKind` enum; 4 new `QSMC_Signal` fields |
| `Include/QSMC/QSMC_SignalRegistry.mqh` | 4 explanation helpers; `Register` kind param; `Transition` timestamps; sentinel init |
| `Include/QSMC/QSMC_SvpEngine.mqh` | 8 registration sites pass kinds |
| `Scripts/QSMC/Test_EngineReplayDeterminism.mq5` | Snap: `kind:watching:approaching:waiting` appended per signal |
| `tools/audit/qsmc_reference_harness.py` | ports, text tables, `synth_reject()`, 2 scenarios / 15 assertions |
| `Scripts/QSMC/Test_SignalExplanation.mq5` | **new** — MQL5 mirror + staged-timestamp unit tests |

No silent interface changes: `Register` gained only defaulted parameters;
`QSMC_Signal` gained fields (append-only); buffers/indicators untouched
(the indicator needs no change this phase); `Assemble`/`Decide` untouched.

## 5. Change explanations

- **Why an enum instead of a string reason?** Enums serialize as ints in
  the snapshot (determinism-checkable), cannot be mis-spelled, and the
  display text lives in one audited table per language.
- **Why store timestamps instead of recomputing?** Spec §7 requires
  transition timestamps as evidence; recomputation would depend on
  retained bars (which the engine does not keep) and could not be
  replay-verified from the snapshot alone.
- **Why extend the Snap format?** Replay determinism must cover every new
  observable field — otherwise a bug that scrambled `kind` or timestamps
  while keeping states identical would pass the determinism test.
- **Why is the state machine unchanged?** It already satisfied the spec's
  confirmation rules; changing transition conditions would invalidate 19
  passing Phase 0 lifecycle assertions for no requirement.
- **Why fixture diversity via several series instead of one?** Capacity
  compaction (F1) intentionally evicts terminal signals, so no single
  end-of-history snapshot can show all kinds — the scenarios sample
  pre-compaction snapshots (n=100), a trending series (BOS), and a
  wick-pierce mini-fixture (rejection).

## 6. Tests added

- `Scripts/QSMC/Test_SignalExplanation.mq5` — three groups:
  1. *Text tables*: all 11 detection kinds and all 9 states have display
     text; spot-checked contents (PDH sweep, MSS, WAITING_CONFIRMATION).
  2. *Registry payload + staged timestamps*: kind stored at registration;
     timestamps start zero; creation-candle update is a no-op; exact
     stamps recorded for WATCHING(160) → APPROACHING(200) →
     ZONE_TOUCHED(220) → duplicate-bar guard → WAITING(280) →
     CONFIRMED(340) with `touch < waiting < confirmation`; explanation
     text contains kind, state, level, and required confirmation.
  3. *Engine payloads + invariants*: detection-reason completeness,
     kind coverage (equal level/FVG/OB/CHoCH/acceptance on synth(100),
     BOS on staircase, rejection on wick-pierce), and the full timestamp
     invariant set over 6 engine runs.
- Harness: `scen_signal_explanation` (10 assertions),
  `scen_signal_timestamps` (5 assertions).

## 7. Tests actually executed

| Suite | Result |
|---|---|
| Harness OLD (Phase 0 baseline) | 18 pass / 19 fail (unchanged — expected OLD defects) |
| Harness NEW (audited ports) | **37 pass / 0 fail** |
| Harness ENGINE (Phases 1.3–1.5 ports) | **42 pass / 0 fail** (was 27/0; +15 this phase) |
| Harness exit code | **0** |
| Staging-sequence mirror (exact MQL5 bar sequence run through the Python registry) | all state/timestamp expectations OK |
| Static check (60 `.mq5`/`.mqh`, balance + placeholder/TODO scan) | **60 files, 0 problems** |
| MQL5 compilation | **BLOCKED** — no MetaEditor/wine/mono (re-checked) |
| MQL5 test execution | **BLOCKED** — `Test_SignalExplanation.mq5` verified only through its Python mirror |

Defects caught during this phase before reporting: two staging bars in the
new MQL5 test (one breached the invalidation level, one would have
registered as a touch instead of an approach) and a digits-fragile
assertion — all fixed and re-verified through the Python mirror.

## 8. Compilation results

**BLOCKED — explicitly, not "unverified".** The MQL5 toolchain is absent
(re-checked this phase). All MQL5 evidence is static (balance checks,
exact-text extraction of the minified call sites, signature-checked
helpers) plus executed Python mirrors. No test is claimed as passed on
the MQL5 side.

## 9. Remaining defects

- **BLOCKED:** MQL5 compilation and execution of all 24 test scripts
  (19 Phase 0 + 3 Phase 1.3 + 1 Phase 1.4 + 1 Phase 1.5).
- F1: explanation history bounded by capacity 128 (documented; event-log
  persistence belongs to the dashboard/performance phases).
- F2: MSS/PDH/PDL kinds not fixture-observed end-to-end.
- Carried over: MTF context ages within a bar (Phase 1.4 F2); no M15/M5
  frames; dashboard (Phase 2), scenario engine (Phase 6), H-3 performance
  still future phases.

## 10. Recommended next phase

**Phase 1.6 — Zone lifecycle completeness (spec §5/§7)**: the zone side
of the lifecycle contract — touch history, mitigation/invalidation/void
transitions as first-class explained events, creation/availability/
validation timestamps already in the snapshot, expiration rules, and
stable zone identity under capacity pressure (the zone analogue of this
phase's F1). Alternative priorities: Phase 2 dashboard (now has both
explanation payloads to render) or an MQL5 toolchain environment to
compile and execute all 24 tests.
