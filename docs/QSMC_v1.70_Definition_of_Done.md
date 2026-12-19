# QSMC v1.70 — Definition of Done (acceptance runbook)

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Purpose:** single checklist that defines "done" for v1.70 and orders the eventual MetaEditor session (toolchain currently BLOCKED — no re-search for MetaEditor).

---

## 1. Status matrix (Phases 0–11)

| Phase | Deliverable | Status |
|---|---|---|
| 0 | Repo/toolchain audit (`Phase0_Audit.md`) | ✅ done — toolchain **BLOCKED** (standing) |
| 1 | Harness + ported engine, defect fixes (L-1..L-6) | ✅ done — commits `27966fa`/`b493ad5`/`d140dd9` |
| 2 | Static semantic checker + derivation work | ✅ done — **12-group table awaits user verdict** |
| 3 | `QSMC_SvpScenario` + `Test_Scenario` + engine scenarios | ✅ done — reported in-session (no report file — only doc gap) |
| 4 | `mql5_static_check.py`, mutation-tested | ✅ done — `docs/QSMC_v1.70_Phase4_Report.md` |
| 5 | Spec-8 SMT + M-7 prior-day executed coverage | ✅ done — `docs/QSMC_v1.70_Phase5_Report.md` |
| 6 | 14 pure-logic V170 subsystems ported + 45 checks | ✅ done — `docs/QSMC_v1.70_Phase6_Report.md` |
| 7 | V170 composite `Evaluate` end-to-end + this runbook | ✅ done — `docs/QSMC_v1.70_Phase7_Report.md` |
| 8 | Mutation campaign (9/9 value-path mutations caught), V170 coverage inventory (26/26), retroactive Phase 3 report | ✅ done — `docs/QSMC_v1.70_Phase8_Report.md` |
| 9 | **L-2 + L-4 implemented** (user order); Phase 2 table **approved** (user verdict); `DayStart` centralization; `Integrity` port | ✅ done — `docs/QSMC_v1.70_Phase9_Report.md` |
| 10 | Audit closure matrix (24 findings), M-3 closed (`BinIndex`), README (M-6 docs half) | ✅ done — `docs/QSMC_v1.70_Audit_Closure.md` + `docs/QSMC_v1.70_Phase10_Report.md` |
| 11 | Mutation campaign #2 (9/9 value-path mutations caught), mirror field-order fix, L-4 midday fixture | ✅ done — `docs/QSMC_v1.70_Phase11_Report.md` |

## 2. Automated evidence (already green — rerun anytime)

```
python3 tools/audit/qsmc_reference_harness.py
    → exit 0 — OLD 18/19 · NEW 37/0 · ENGINE 179/0
python3 tools/audit/mql5_static_check.py
    → 70 files · 228 defs · 1067 call sites · 0 fails
bracket balance (regex-stripped)
    → 70 files · 0 problems
mutation campaigns (Phase 8 method; 11 injections each in Phases 8 & 11)
    → 9 + 9 CAUGHT on value paths · 4 documented-equivalent survivors
V170 coverage inventory (Phase 8)
    → 20 includes · 26/26 port functions present in the harness
```

These checks are the machine-checked half of "done". Any nonzero
exit or nonzero `fails` invalidates the claim until re-fixed.

## 3. MetaEditor session runbook (32 scripts, in this order)

MQL5 execution is the only remaining evidence class. When a toolchain is
available: compile each script in MetaEditor (0 errors, 0 warnings),
execute on a chart/strategy tester, and collect the `PASS`/`FAIL` lines
from the Experts journal. **Every script must print only PASS lines and
its `complete` marker; one FAIL stops the session for triage.**

**Group A — core engine (run first; a FAIL here invalidates everything below)**
1. `Test_Core` — baseline engine invariants
2. `Test_Scenario` — scenario runner (F1 fixture, out-of-range step)
3. `Test_EngineDecision` · `Test_EngineNoLookahead` · `Test_EngineReplayDeterminism` · `Test_EngineSwingTiming` — causality & determinism
4. `Test_Dashboard` — render header/order/sentinel rules

**Group B — liquidity & sessions**
5. `Test_Liquidity` · `Test_LiquidityLifecycle` — levels & expiry
6. `Test_SessionLevels` — session windows/sentinels
7. `Test_PriorDay` — M-7 prior-day scan (Phase 5 fixture: bar 13)
8. `Test_SMT` — spec-8 divergence (`+86400` peer shift, Phase 5)
9. `Test_ATR` · `Test_MTFContext` — math + MTF aggregation
10. `Test_DayBoundary` — L-4 server-day boundary under fractional offset (Phase 9)

**Group C — zones & signals**
10. `Test_Zones_Lifecycle` · `Test_Zones_TemporalOB` — zone states/decay
11. `Test_ZoneExplanation` · `Test_SignalExplanation` — payload contracts
12. `Test_SignalLifecycle` · `Test_SignalWatchTouch` — registry/watch
13. `Test_DuplicateBar` — dedup key behaviour

**Group D — integrity & audit (heaviest; run last before V170)**
14. `Test_IntegrityCases` (incl. +3 L-2 non-overlap cases, Phase 9) · `Test_IntegrityRolling96`
15. `Test_Replay_Integrity` — replay determinism vs integrity rules
16. `Test_AuditIntegrity` · `Test_AuditLiquidity` · `Test_AuditSignalEdges`
17. `Test_CapacityEviction` · `Test_AdvancedSelfTest`

**Group E — V170 (newest code paths)**
18. `Test_V170Subsystems` — 45 checks, 14 subsystems (Phase 6)
19. `Test_V170Evaluate` — 21 checks, composite wiring (Phase 7)

Fail triage: a Group E FAIL with Group A green = V170 wiring; a Group A
FAIL = stop, re-verify against the harness (harness is the oracle for
expected values).

## 4. Exit criteria for "done"

1. **All 32 scripts print PASS-only logs** in one MetaEditor session (Groups A→E, in order).
2. The three automated commands in §2 stay green on the same commit.
3. ✅ **User verdict recorded (2026-12-19): Phase 2 12-group derivation table APPROVED as-is** (Render-only rework) — see `Phase2_Report.md` addendum.
4. Explicit acknowledgment of the preserved quirks in §5 (or a decision ticket to change them — spec change, not a bug fix).

## 5. Preserved quirks (faithful ports — do not silently "fix")

- **Delta double-count:** every bar's delta is added to *both* `estimated_delta` and `cumulative_delta` in `QSMC_Delta::Estimate`.
- **Zero-range delta bars** contribute nothing — not even to the absorption denominator (`continue` runs before `total +=`).
- **Nodes `hvn == poc`** by construction; `lvn` = first minimum-mass bin.
- **V170 composite kill-zone** uses the *last bar's* hour; the anchor only scopes the VWAP.
- **`smcx return_atr`** is a *single-bar* close-to-close return (÷ ATR), and `range_percentile` = share of prior ranges **≤ current** (all-equal → 1.0).
- **PDH level == liquidity level** dedups by first writer (Phase 5 finding) — both languages identical by design.
- **L-2 residual:** a fully grid-aligned forward history replacement remains observationally equivalent to legitimate advancement (Phase 9); all other non-overlap classes are detected.

## 6. Pending user decisions (resolved 2026-12-19)

1. **Phase 2 12-group derivation table** — ✅ **APPROVED as-is** (user verdict; addendum in `Phase2_Report.md`). Render-only rework stands.
2. **L-2 / L-4** — ✅ **IMPLEMENTED** in Phase 9 (`Phase9_Report.md`): `DayStart` centralization + `CQSMCIntegrity` non-overlap branch, both languages, executed evidence.
3. MetaEditor availability — user decision: **WAIT** for toolchain; runbook §3 (32 scripts) is ready. Standing: no re-search.
4. **L-3 input default calibration** (Phase 10, new advisory) — `ApproachDistancePoints=20` may be miscalibrated for XAUUSD at 2/3-digit pricing; trading-parameter domain decision, not touched.
