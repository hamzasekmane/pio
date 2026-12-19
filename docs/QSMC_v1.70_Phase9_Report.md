# QSMC v1.70 — Phase 9 Report: L-2 & L-4 Implemented (user-ordered)

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Base:** `749b154`
**Scope:** user verdicts recorded this session — **Phase 2 12-group table: APPROVED as-is**; **L-2 / L-4: IMPLEMENT**; MetaEditor session: **wait** for toolchain. This phase implements the two Phase 0 audit findings in both languages with executed evidence.

---

## 1. Architecture

**L-4 — server-day boundary (centralized):**
- New `QSMC_Math::DayStart(t) = t − (t % 86400)` with the L-4 contract comment: inputs are SYMBOL/server timestamps, valid for **any whole- or fractional-hour server offset** (the input clock *is* the server clock); never pass `TimeGMT()`/`TimeLocal()` values.
- All **7 raw `time % 86400` sites** across `QSMC_Buffer` (gap day-compare), `QSMC_SvpMO`, `QSMC_SvpV170` (context anchor) and `QSMC_SvpSession` (4 sites) now call `DayStart`; `grep %86400 Include/` is clean outside the helper itself. Python mirrors: `day_start()` / `server_hour()` replace every operational `% 86400` in the harness (fixture constants untouched).

**L-2 — `CQSMCIntegrity` non-overlap branch (was silent):**
The `else` branch ("old endpoint fell outside the new bounded tail") now:
1. **cross-boundary grid continuity** — `dtc = bars[0].time − m_last_time` must be an exact multiple of the expected period; a non-multiple is a splice/rebase, not advancement → `reset_required`;
2. **gap heuristic over the whole unseen window** — the new window's internal gaps were never checked before (the incremental path only checked `prev+1..n`); same exemptions as always (`>1.5×period`, `≤6h`, same `DayStart`).
- **Deliberately preserved:** grid-aligned forward advancement stays silent — `Test_IntegrityRolling96`'s "no false reset when old endpoint falls outside new 96-bar tail" contract is kept (both languages).
- **Documented residual:** a *fully grid-aligned* forward replacement is observationally equivalent to legitimate advancement (no out-of-band evidence exists to separate them); noted in code and §7.

**New executed coverage:** `Integrity` class port (FNV-1a stamps, tail diff, gap heuristic, L-2 branch) — `CQSMCIntegrity` had **zero** harness coverage until now.

## 2. Severity findings

1. **Documentation mislabel (fixed):** the Completion Report §2.3 reused "L-2/L-4" for *dead code / binning duplication* — different content from the Phase 0 audit definitions the user approved. Correction note added in place; Phase 0 labels govern.
2. **Production risk assessment:** the indicator feeds `Observe` the **full history** every run (`CopyRates(0, rates_total)`), so `prev < 0` occurs in production only on history reload/replacement/symbol change — exactly when a conservative reset is correct. The L-2 branch therefore adds detection power with no routine false-reset path; the synthetic sliding-window contract (Rolling96) remains silent by design.
3. No product defect beyond the two audited findings; statics stayed green throughout (0 fails).

## 3. Files inspected / modified

- **Modified (product):** `QSMC_Math.mqh` (+DayStart), `QSMC_Buffer.mqh` (+Math include, L-2 branch, DayStart), `QSMC_SvpMO.mqh`, `QSMC_SvpV170.mqh`, `QSMC_SvpSession.mqh` (DayStart sites + include).
- **Modified (tests):** `Test_IntegrityCases.mq5` (+3 L-2 cases), harness (`day_start`/`server_hour`, `Integrity`, two scenarios, registrations).
- **Added:** `Scripts/QSMC/Test_DayBoundary.mq5` (L-4 twin; suite → 32).
- **Docs:** Phase 2 addendum (approval), Completion Report label correction, this report, DoD refresh.

## 4. Change explanations

- Blanket `prev<0 → reset` was rejected: it would break the project's own Rolling96 contract ("window movement alone is not evidence"). The grid+heuristic split detects the *distinguishable* replacement classes while preserving that contract — both languages behave identically.
- DayStart is a behaviour-preserving consolidation (all call sites computed `t−(t%86400)` before); its value is the single documented contract point that makes the L-4 assumption greppable and testable, not a semantic change.
- Hash parity across languages is intentionally *not* claimed (hashes are only ever compared within one implementation; harness `Bar` lacks volume/spread slots).

## 5. Tests added / executed

```
HARNESS exit 0 — OLD 18/19 · NEW 37/0 · ENGINE 178/0   (was 163 → +15)
  scen_integrity_l2  9/9  (6 MQL5-parity + 3 L-2 branch)
  scen_l4_server_day 6/6  (helpers, pdh/pdl, session, MO, context avwap)
STATIC semantic : 70 files · 227 defs · 1061 call sites · 0 fails
BRACKET static : 70 files · 0 problems
MQL5 suite     : 32 scripts — BLOCKED, not executed, not claimed passed
```

Hand-computed anchors: grid-break `dtc=90 % 60 ≠ 0` → reset; aligned slide `dtc=101×60` → silent; unseen-window 600s same-day hole → reset; `pdh=112` (a UTC-aligned +5:30 boundary would group day2 00:10 with day1 → 115); `midnight_time = D+86400+600`, `distance = 4`; avwap `= 317/3` excluding yesterday's bar.

## 6. Compilation results

**MQL5 compilation: BLOCKED** (no MetaEditor; standing: no re-search). Product edits are static-checked (1061-call arity sweep, brackets) and behaviour-executed in Python — **no MQL5 test is claimed passed.**

## 7. Remaining defects / risks

1. **32 MQL5 scripts** await the MetaEditor session (DoD §3, now including `Test_DayBoundary` in Group B).
2. Residual L-2 limit: fully grid-aligned forward replacement remains equivalent to advancement (documented in `QSMC_Buffer.mqh`).
3. L-3 (input calibration) and L-5 (adaptive tail — already implemented in the indicator as "L-5: adaptive V170 tail") were **not** in this order; untouched.

## 8. Recommended next phase

**Phase 10 = the MetaEditor session** when a toolchain exists (user chose "wait"): Groups A→E per the refreshed DoD runbook, then the four sign-offs. In-repo work is otherwise complete.

## 9. Evidence

```
python3 tools/audit/qsmc_reference_harness   → exit 0 — OLD 18/19, NEW 37/0, ENGINE 178/0
python3 tools/audit/mql5_static_check        → 70 files, 1061 calls, 0 fails
bracket static                               → 70 files, 0 problems
grep %86400 Include/                         → only QSMC_Math::DayStart (+its comment)
MQL5 suite                                   → 32 scripts (BLOCKED)
```

Commits: `test(phase9)` (L-2/L-4 both languages) + `docs(phase9)` (this report, Phase 2 addendum, label correction, DoD refresh).

## 10. Decisions recorded this session (from the user)

1. **Phase 2 12-group derivation table — APPROVED as-is** (Render-only rework) → addendum in `Phase2_Report.md`; DoD exit-criteria item closed.
2. **L-2 / L-4 — IMPLEMENTED** this phase.
3. **MetaEditor evidence — WAIT** for toolchain; runbook remains DoD §3 (now 32 scripts).
