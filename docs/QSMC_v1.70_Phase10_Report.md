# QSMC v1.70 — Phase 10 Report: Audit Closure Matrix + M-3/README Completion

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Base:** `5ff1832` (Phase 9)
**Scope:** continuation of the standing directive ("complete the whole system, then collect it and locate the errors"): a fresh evidence sweep of **every** Phase 0 finding (C/H/M/L) plus the E1–E6 inventory, closing what was still open — M-3's remaining half (binning duplication) and M-6's documentation half (README) — and publishing the closure matrix.

---

## 1. Architecture

**Audit closure sweep:** each finding re-verified against current bytes (grep/read), not memory — the sweep *corrected several stale assumptions*: M-2 (real biases now wired at indicator lines 90–91), M-4 (decay/SMT-peer/ClassifySwing all wired), M-5 (zone bounds in registry + engine), H-1 (`bar.time <= available_time`), L-5 (adaptive tail) were already fixed in earlier phases; E1–E6 all fixed.

**M-3 closure — `QSMC_Math::BinIndex(p, lo, hi, bins)`:** the equal-width bin geometry (`floor((p−lo)/(hi−lo)·bins)`, clamped) was copy-pasted in `QSMC_SvpNodes` and `QSMC_SvpVolumeProfile`; both now call one helper (MQL5 + Python mirror `bin_index()`), so the two profiles cannot drift apart. Behaviour-identical — pinned by the existing executed POC checks.

**M-6 closure — `README.md`:** what the system is, layout, the two evidence commands with current numbers, the BLOCKED-toolchain standing note with the DoD runbook pointer, report index, and the open advisories (L-3, H-3 measurement, L-2 residual).

**`docs/QSMC_v1.70_Audit_Closure.md`:** 24-row matrix (C-1..2, H-1..4, M-1..7, L-1..5, E1..E6) with status + evidence per row.

## 2. Severity findings

1. **No new product defects.** The sweep's finding is the opposite: most Phase 0 items were already closed by Phases 1–9; only M-3's binning duplication and M-6's README were genuinely still open (both fixed this phase), plus L-3 (open by choice — trading parameter) and H-3 measurement (blocked).
2. **Stale-label risk (documentation):** the Completion Report's reused L-2/L-4 labels were corrected in Phase 9; this matrix is now the single authoritative status source and is linked from the README.

## 3. Files inspected / modified

- **Inspected:** all Phase 0 finding sites (`SvpZones::Update`, `SvpEngine` lines 113/124–125, indicator lines 90–91, `SignalRegistry`, `SvpNodes`, `SvpVolumeProfile`, inputs, README absence).
- **Modified:** `QSMC_Math.mqh` (+BinIndex), `QSMC_SvpNodes.mqh`, `QSMC_SvpVolumeProfile.mqh` (include + call), harness (`bin_index` helper, both ports).
- **Added:** `README.md`, `docs/QSMC_v1.70_Audit_Closure.md`, this report.

## 4. Change explanations

BinIndex is a pure refactor (identical formula, identical clamps) — chosen over leaving two copies precisely because M-3 flagged the drift risk; existing executed POC/value-area checks prove no behaviour moved. README states the no-execution reality of the MQL5 suite explicitly so the document cannot be misread as a claim of passing tests.

## 5. Tests added / executed

```
HARNESS exit 0 — OLD 18/19 · NEW 37/0 · ENGINE 178/0   (bin refactor: no movement)
STATIC semantic : 70 files · 228 defs · 1063 call sites · 0 fails
BRACKET static : 70 files · 0 problems
MQL5 suite     : 32 scripts — BLOCKED, not executed, not claimed passed
```

No new scenario was needed: the refactor's proof is that every pre-existing nodes/profile expectation (Phase 6 `nodes_*`, `volume_profile_*`, Phase 7 composite POC) still passes unchanged — the same regression discipline as the Phase 8 mutation campaign.

## 6. Compilation results

**MQL5 compilation: BLOCKED** (no MetaEditor; standing: no re-search). Product edits (3 includes) static-checked at 1063 call sites, 0 fails.

## 7. Remaining defects / risks

1. **L-3 OPEN** — `ApproachDistancePoints=20` default: trading-parameter advisory, needs your domain decision (README "Open advisories").
2. **H-3 measurement BLOCKED** — gate is in; before/after timing needs MetaTrader.
3. **32-script MetaEditor session BLOCKED** — user decision: wait (DoD §3).
4. L-2 documented residual (grid-aligned forward replacement) unchanged.

## 8. Recommended next phase

No in-repo work remains after this closure. **Next = Phase 11: the MetaEditor session** when a toolchain exists (Groups A→E, then the four sign-offs), plus the optional L-3 domain call. Until then the project is stable at the numbers above.

## 9. Evidence

```
python3 tools/audit/qsmc_reference_harness   → exit 0 — OLD 18/19, NEW 37/0, ENGINE 178/0
python3 tools/audit/mql5_static_check        → 70 files, 1063 calls, 0 fails
docs/QSMC_v1.70_Audit_Closure.md             → 24 findings: 22 FIXED, 1 OPEN (L-3), 1 BLOCKED-measurement (H-3)
README.md                                    → present (M-6 documentation half)
```

Commits: `test(phase10)` (BinIndex both languages) + `docs(phase10)` (README, closure matrix, this report, DoD refresh).

## 10. Pending decisions (unchanged + one new advisory)

1. ~~Phase 2 12-group table~~ — ✅ approved (Phase 9).
2. ~~L-2 / L-4~~ — ✅ implemented (Phase 9).
3. MetaEditor session — **wait** for toolchain (user decision).
4. **L-3 input default calibration** — new: domain decision on `ApproachDistancePoints` (open advisory, not touched).
