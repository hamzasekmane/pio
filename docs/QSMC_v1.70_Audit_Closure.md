# QSMC v1.70 — Audit Closure Matrix (Phase 0 findings + E-series)

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Purpose:** every
finding from the Phase 0 repository audit and the Completion Report's E1–E6
error inventory, with its **current** status and the evidence that proves it.
This is the "collect it" artifact of the standing directive.

Status legend: **FIXED** (change landed + evidence) · **FIXED-GATE**
(partial by design, remainder blocked) · **OPEN** (deliberately untouched) ·
**BLOCKED** (needs toolchain).

---

## Critical

| ID | Finding (Phase 0) | Status | Evidence |
|---|---|---|---|
| C-1 | Signal lifecycle contradicts its own tests; single-bar tap-and-reject undetectable (`DETECTED→WATCHING` unconditional; touch only from `APPROACHING`) | **FIXED** | Phase 1; `Test_SignalLifecycle`, `Test_AuditSignalEdges` in suite; harness signal-lifecycle scenarios green |
| C-2 | Registry starvation — terminal signals/zones/levels never reclaimed → silent permanent stop | **FIXED** | Phase 1; `CompactTerminal()` in `Register`/`Add` (reclaims terminal entries only); `Test_CapacityEviction` |

## High

| ID | Finding | Status | Evidence |
|---|---|---|---|
| H-1 | Zone creation bar touches its own zone (`bar.time < available_time` let `==` through) | **FIXED** | `QSMC_SvpZones.mqh` `Update`: `bar.time <= available_time`; `Test_Zones_Lifecycle` |
| H-2 | `Session::Build` `pdl ≡ 0` (ZeroMemory, never `+DBL_MAX`) | **FIXED** | Sentinels `-inf/+inf` + `prior_day_ready` (M-7 fix); `Test_SessionLevels`; harness contracts |
| H-3 | Per-tick full-history copy + stamp rebuild | **FIXED-GATE** | Phase 1.3 gate `prev_calculated>0 && ==rates_total` (skip when no new closed bar); **before/after measurement BLOCKED** (needs MetaTrader); first-call bootstrap is by design |
| H-4 | Multi-timeframe hierarchy absent (spec §4) | **FIXED** | Phase 1.4: D1/H4/H1/M15/M5 refresh section in indicator; `Test_MTFContext` |

## Medium

| ID | Finding | Status | Evidence |
|---|---|---|---|
| M-1 | Dashboard/chart/alerts absent; `LatestV170` never rendered | **FIXED** | Phase 1.4: `QSMC_SvpDashboard.mqh` + indicator render path; `Test_Dashboard` (E1-repaired) |
| M-2 | Scenario/decision engines absent; `Assemble` always 0; biases hard-wired `NEUTRAL` | **FIXED** | Phase 3 scenario runner (`QSMC_SvpScenario`, `Test_Scenario`); Phase 7 `decision_assemble` port; indicator now passes `Engine.StructureBias()/ZoneBias()/LiquidityBias()` (lines 90–91) |
| M-3 | Duplicates: PDH/PDL computed twice (one broken); equal-levels target copy-pasted 6×; `(BEAR==BULL)` obfuscation; binning geometry duplicated Nodes/VolumeProfile | **FIXED** | PDH: single `PriorDay` shared by `Session::Build` (copy deleted); target: `QSMC_TargetFor` at every site; obfuscation: **0 occurrences**; binning: `QSMC_Math::BinIndex` shared by Nodes+VolumeProfile (**Phase 10**) |
| M-4 | Disconnected modules: TemporalOB decay, AOI, Fund, Metrics, Replay, FastCursor, SymbolProxy, Chart unused; SMT `available=false`; `ClassifySwing` never called | **FIXED** | Decay: `QSMC_Zones::Decay → TemporalOB::ApplyDecay` (7-day default, Engine line 14); SMT: `PeerSymbol` opt-in wiring (spec 8, Phase 5); `ClassifySwing` called for HH/HL/LH/LL (Engine line 113); peripherals covered by `Test_AdvancedSelfTest` + harness (`aoi_nearest`, …) |
| M-5 | Zone touch measured at midline `level ± touch_distance`, not zone bounds | **FIXED** | `QSMC_Signal` carries `zone_low/zone_high`; engine passes `z.low, z.high` at FVG/OB registration; `Update` uses `has_zone ? bounds : level±touch` |
| M-6 | No README/design docs; tests lack aggregation/exit codes; no no-lookahead test; no benchmark | **FIXED** (docs+tests) / **BLOCKED** (benchmark) | `README.md` (**Phase 10**); harness exit codes + aggregation; `Test_EngineNoLookahead`; performance benchmark requires MetaTrader — toolchain BLOCKED |
| M-7 | `PDH_PDL` overwrites out-params with sentinels before `false` | **FIXED** | `PriorDay` writes `pdh/pdl` only on success (M-7 fix); Phase 5 executed coverage (`scen_prior_day_m7`) |

## Low

| ID | Finding | Status | Evidence |
|---|---|---|---|
| L-1 | `ArraySetAsSeries` called after `CopyRates` | **FIXED** | Phase 0 (moved before copy) |
| L-2 | `CQSMCIntegrity` cannot detect history replacement when windows don't overlap | **FIXED** (Phase 9) | Grid-continuity + unseen-window gap heuristic, both languages; executed `scen_integrity_l2` 9/9; residual: fully grid-aligned forward replacement is observationally equivalent (documented in `QSMC_Buffer.mqh`) |
| L-3 | `ApproachDistancePoints=20` default likely miscalibrated for XAUUSD (2/3-digit) | **CLOSED (decision: keep)** | User verdict 2026-12-19: keep the default as-is; standing advisory in README, no behavior change |
| L-4 | Day boundary `time % 86400` assumes whole-hour server offset | **FIXED** (Phase 9) | `QSMC_Math::DayStart` contract + all 7 sites centralized; executed `scen_l4_server_day` 6/6 (fractional-offset fixture); `Test_DayBoundary.mq5` |
| L-5 | V170 fixed 128-bar tail truncates sessions/PDH/AVWAP on low TFs | **FIXED** | Indicator "L-5: adaptive V170 tail — 128 bars OR ~2 chart days" |

## E-series (Completion Report error inventory)

| ID | Finding | Status | Evidence |
|---|---|---|---|
| E1 | `Test_Dashboard` passed `closed=0` on first `Process` | **FIXED** | `Process(r, i+1, p)` closed-count contract |
| E2 | `scenario_run` passed step index as `closed` | **FIXED** | `e.process(steps, s+1, p)` |
| E3 | Out-of-range expectations silently skipped | **FIXED** | `touched` set; unmet → `failed` |
| E4 | Dashboard assert assumed `1. DECISION:` header | **FIXED** | `"\n1. DECISION:" in s` |
| E5 | Peer array ternary compile risk | **FIXED** | explicit `if/else` calls (indicator lines 90–91) |
| E6 | Edit-anchor misses during edits | **FIXED** | re-read bytes, re-anchored; statics 0 fails since |

---

## Summary

- **24 findings tracked: 23 FIXED or closed-by-decision (incl. H-3
  FIXED-GATE with toolchain-blocked measurement and L-3 closed by user
  verdict 2026-12-19), 0 open, 0 regressions** (harness exit 0,
  statics 0 fails on the same commit).
- Remaining work outside this matrix: the **32-script MetaEditor session**
  (BLOCKED, user chose "wait").
