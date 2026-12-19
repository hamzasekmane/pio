# QSMC v1.70 — Phase 1.6 Report: Zone Lifecycle Completeness

**Phase:** 1.6 (spec §5/§7) — the zone side of the lifecycle contract:
touch history, distinct mitigation/invalidation/expiry transitions as
explained events, expiration rules, and stable identity under capacity
pressure.
**Date:** 2026-12-19
**Status:** **PASS WITH CONDITIONS** (all deliverables executed in Python;
MQL5 compilation and test execution remain BLOCKED — no MQL5 toolchain,
re-verified this phase).

---

## 1. Architecture report

### What was added

| Component | File | Role |
|---|---|---|
| `QSMC_ZONE_EXPIRED=4` state (new) | `Include/QSMC/QSMC_Types.mqh` | Terminal, deliberately placed `>= QSMC_ZONE_MITIGATED` so every existing relative guard (`>=` skips, `<` keeps) treats it correctly with zero call-site changes |
| `QSMC_Zone` fields (extended) | same | `touch_count`, `first_touch_time`, `mitigated_time`, `invalidated_time`, `expired_time`, `expiry_time` — `validation_time` kept as "last transition" for compatibility |
| Zone explanation helpers (new) | `Include/QSMC/QSMC_SvpZones.mqh` | `QSMC_ZoneKindText`, `QSMC_ZoneStateText`, `QSMC_ExplainZone` — composed on demand, same pattern as Phase 1.5 signals |
| `Add(..., expiry=0)` | same | Expiry recorded at creation; defaulted 0 = never expires (all pre-existing unit call sites unchanged); `Update(bar)` signature unchanged |
| `Update` (extended) | same | Conservative order: **invalidation → expiry → touch**; every overlap increments `touch_count` and stamps `first_touch_time`; a later overlap stamps `mitigated_time` |
| Engine wiring (2 sites) | `Include/QSMC/QSMC_SvpEngine.mqh` | Zone expiry = `available + signal_expiry_bars × period` — the *same existing input* as signal expiry, no new threshold |
| Snap mirror (extended) | `Scripts/QSMC/Test_EngineReplayDeterminism.mq5` | Zone segment now includes `touch_count:first:mitigated:invalidated:expired:expiry` so replay determinism covers the new fields |
| Harness ports + scenarios | `tools/audit/qsmc_reference_harness.py` | ZoneBook expiry/touch-history ports, text tables, `explain_zone`, `staged_zone_lifecycle`, 2 scenarios (15 assertions) |
| New test | `Scripts/QSMC/Test_ZoneExplanation.mq5` | MQL5 mirror: text tables, staged lifecycle with exact stamps, engine payload invariants |
| Evolved assertion | `Scripts/QSMC/Test_MTFContext.mq5` | See F2 — the Phase 1.4 "zero active signals" check encoded the zone-freeze symptom |

### Design decisions (binding, per spec §5)

1. **Expiry reuses `signal_expiry_bars`** (existing input, default 24
   bars) rather than introducing an arbitrary new threshold; zones and
   signals then share one staleness clock.
2. **Conservative transition order**: invalidation beats expiry (a zone
   whose invalidation was pierced is INVALIDATED even on its expiry bar),
   expiry beats touch. Mirrors the signal engine's invalidation-first
   order.
3. **Touch ≠ state**: `touch_count`/`first_touch_time` record history
   independently of the current state; `validation_time` remains exactly
   "the last transition stamp" (existing tests assert on it).
4. **`Update(bar)` signature unchanged**; only `Add` gained a defaulted
   parameter — no test call site touched except the two engine sites.
5. **No new zone kinds this phase** (breaker / inverse FVG / void are
   *detection* features = analytical intelligence, P2). This phase is
   lifecycle only: same two kinds, complete contract.
6. **OLD-path compatibility**: the repository-order port receives the
   same additive fields, but with `expiry=0` the state machine behaves
   identically (OLD 18/19 and NEW 37/0 unchanged).

## 2. Severity-ranked findings

| # | Sev | Finding | Status |
|---|---|---|---|
| F1 | HIGH | **Zone capacity saturation froze zone formation.** Rally-era zones never invalidate (price moves away), so the 256-slot book filled and stayed full: after ~bar 210 no new zone (and therefore no new zone signal) could ever be registered for the rest of history — at n=400 the engine had **0 active signals** (Phase 1.5 assertion) | **Fixed** — expiry reclaims stale slots: at n=400 there are now **24 active signals, exactly bars 376–399** (the expiry window) and **125 expired zones** reclaimed. Verified before/after |
| F2 | MEDIUM | The Phase 1.4/1.5 assertion `"fully expired history -> zero active signals"` encoded F1's symptom, not a pure expiry property | **Evolved** (both harness and `Test_MTFContext.mq5`) to: all active signals lie inside the expiry window **and** fresh signals still form (`active > 0`). Rationale documented in both files |
| F3 | LOW | Zone touch history is bounded by terminal-only compaction (same class as Phase 1.5 F1): a mitigated/invalid/expired zone evicted under capacity pressure loses its stamps from memory | By design (memory bound); dashboards must consume zone events as they occur; capacity sizing belongs to the performance phase |
| F4 | INFO | The repository-order (OLD) zone port now carries the additive stamp fields | Behavior identical at `expiry=0` (states and `validation_time` unchanged); OLD/NEW probe totals unchanged |
| F5 | INFO | Sandbox re-cloned a third time mid-session (HEAD → baseline, worktree intact, origin at `58ee504`); recovered with `fetch` + `reset FETCH_HEAD` — the diff then showed exactly this phase's 6 files | Resolved; recipe validated again |

No other CRITICAL/HIGH findings.

## 3. Files inspected

- `Include/QSMC/QSMC_SvpZones.mqh` (full — Add/Update/CompactTerminal),
  `QSMC_Types.mqh` (zone enums/struct), `QSMC_SvpAOI.mqh`,
  `QSMC_SvpTemporalOB.mqh` (consumers of zone state/temporal_strength),
  `QSMC_SvpEngine.mqh` (both zone registration sites, exact-text
  extraction)
- Every `QSMC_ZONE_*` comparison in `Include/`, `Indicators/`,
  `Scripts/` — proved all guards are relative before adding `EXPIRED=4`
- `Scripts/QSMC/Test_Zones_Lifecycle.mq5`, `Test_Zones_TemporalOB.mq5`,
  `Test_CapacityEviction.mq5` (call-site compatibility with defaulted
  `expiry`), `Test_EngineReplayDeterminism.mq5` (Snap),
  `Test_MTFContext.mq5` (assertion evolution)
- `tools/audit/qsmc_reference_harness.py` (ZoneBook port, scenarios,
  snapshot format)

## 4. Files modified

| File | Change |
|---|---|
| `Include/QSMC/QSMC_Types.mqh` | `QSMC_ZONE_EXPIRED` state; 6 new `QSMC_Zone` fields |
| `Include/QSMC/QSMC_SvpZones.mqh` | 3 explanation helpers; `Add(expiry=0)`; `Update` with touch history + distinct stamps + expiry branch |
| `Include/QSMC/QSMC_SvpEngine.mqh` | 2 zone registrations pass `available + signal_expiry_bars*period` |
| `Scripts/QSMC/Test_EngineReplayDeterminism.mq5` | Snap zone segment extended |
| `Scripts/QSMC/Test_MTFContext.mq5` | n=400 assertion evolved (F2) |
| `tools/audit/qsmc_reference_harness.py` | ZoneBook ports, text tables, `explain_zone`, `staged_zone_lifecycle`, 2 scenarios / 15 assertions |
| `Scripts/QSMC/Test_ZoneExplanation.mq5` | **new** — MQL5 mirror (text tables, staged lifecycle, engine invariants) |

No silent interface changes: `Add` gained only a defaulted parameter;
`Update` signature unchanged; indicator and decision layers untouched;
no public buffers changed.

## 5. Change explanations

- **Why `EXPIRED=4` after `INVALID=3`?** Every consumer guard is
  relative (`state >= MITIGATED` skips terminals, `< MITIGATED` keeps
  survivors); appending at the end makes all of them correct without
  touching AOI, compaction, or any test.
- **Why not change `Update`'s signature for expiry?** Passing expiry
  through `Add` keeps the per-bar hot path and every existing test call
  site untouched; expiry is immutable zone data, not per-bar input.
- **Why does F1 count as a fix rather than a new feature?** Spec §5
  requires zones to have a lifecycle including expiration; without it the
  registry violated its own capacity contract (a full book of stale
  zones permanently blocks new detections — silent analytical death).
- **Why evolve instead of delete the Phase 1.5 assertion?** The
  assertion's intent (expiry is enforced) remains true and is now tested
  more strongly (window membership) plus its hidden premise (no fresh
  signals) is asserted positively.

## 6. Tests added

- `Scripts/QSMC/Test_ZoneExplanation.mq5` — three groups:
  1. *Text tables*: both kinds, all five states have display text.
  2. *Staged lifecycle with exact stamps*: creation bar ignored →
     first touch (count=1, stamp=200) → second touch mitigates
     (count=2, stamp=300) → explanation content → expiry terminal
     (stamp=600, no touches) → invalidation beats expiry.
  3. *Engine payload invariants* over 4 fixtures (synth 100/400, grind,
     staircase): known kinds, explanations render, stamps ordered after
     availability, `validation == last stamp`, expiry wiring equality,
     all five states observed.
- Harness: `scen_zone_explanation` (10 assertions),
  `scen_zone_timestamps` (5 assertions).

## 7. Tests actually executed

| Suite | Result |
|---|---|
| Harness OLD (Phase 0 baseline) | 18 pass / 19 fail (unchanged) |
| Harness NEW (audited ports) | **37 pass / 0 fail** |
| Harness ENGINE (Phases 1.3–1.6 ports) | **58 pass / 0 fail** (was 42/0; +16 this phase) |
| Harness exit code | **0** |
| Staged zone lifecycle (MQL5 sequence mirrored in Python) | all stamp expectations OK |
| Static check (61 `.mq5`/`.mqh`, balance + placeholder/TODO scan) | **61 files, 0 problems** |
| MQL5 compilation | **BLOCKED** — no MetaEditor/wine/mono (re-checked) |
| MQL5 test execution | **BLOCKED** — `Test_ZoneExplanation.mq5` verified only through its Python mirror |

F1 was verified before/after with the same fixture: pre-change n=400 →
0 active signals (frozen book); post-change → 24 active signals in
bars 376–399, 125 expired zones reclaimed.

## 8. Compilation results

**BLOCKED — explicitly, not "unverified."** The MQL5 toolchain is absent.
All MQL5 evidence is static (relative-guard audit, balance checks,
exact-text extraction) plus executed Python mirrors. No test is claimed
as passed on the MQL5 side.

## 9. Remaining defects

- **BLOCKED:** MQL5 compilation and execution of all 25 test scripts
  (19 Phase 0 + 3 Phase 1.3 + 1 Phase 1.4 + 1 Phase 1.5 + 1 Phase 1.6).
- F3: zone history bounded by capacity compaction (documented).
- Not attempted this phase (scope): zone *kinds* — breaker, inverse FVG,
  void (P2 detection work); M15/M5 frames; dashboard consumption of
  zone events (needs an event log — F3).
- Carried over: MTF context ages within a bar; no M15/M5; scenario
  engine (§6) and H-3 performance still future phases.

## 10. Recommended next phase

**Phase 2 — Dashboard (spec §10, the 12 information groups).** The
foundation (Phases 0, 1.3–1.6) now provides every input the dashboard
needs: decision with higher-timeframe context, MTF snapshot, readiness
census, and full explanation payloads for signals *and* zones — with the
Phase 1.5/1.6 caveat (F1/F3) that the dashboard must render events from
an event log streamed as they occur, not only the end-of-history registry
snapshot. Alternatives: Phase 6 scenario engine (spec §6), or an MQL5
toolchain environment to compile and execute all 25 tests first.
