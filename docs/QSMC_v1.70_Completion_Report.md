# QSMC v1.70 — Phase 3 Completion Report (all remaining work + error inventory)

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Base:** `d57ac83` (Phase 2)
**Mode:** user-ordered single uninterrupted pass — "complete the whole system, then collect it and locate the errors."

> **Current-state numbers moved on** (Phases 3–8 completed since this pass):
> authoritative live state is `docs/QSMC_v1.70_Definition_of_Done.md`
> (harness ENGINE 163/0, statics 1020 calls/0 fails, 31-script runbook).
> The figures below are the historical record of this pass as executed.

---

## 1. Architecture & scope of this pass

Phase 3 closes every open item from the Phase 0 audit (§8) and all phase reports, in one batch:

| Item | What was delivered |
|---|---|
| **R1** | `QSMC_ExplainSignal` prints `distance=n/a` for never-updated signals (DBL_MAX) — MQL5 + Python mirror |
| **M-7 / R2** | Prior-day scan extracted to `QSMC_Session::PriorDay`; writes out-params **only on success**. Engine keeps previous PDH/PDL (no ±DBL_MAX/±inf sentinel side-effect); `Session::Build` keeps its sentinel+`prior_day_ready` flag contract; Python engine no longer assigns ±inf on failure |
| **M-5** | `QSMC_Signal` gains `zone_low/zone_high`; FVG/OB registrations store the AOI bounds; touch = bar trades into the bounds (close-at-level rule unchanged). Level-only signals keep `level±equal_tolerance` |
| **M-4a** | `QSMC_TemporalOB::ApplyDecay` wired per engine bar via `CQSMCZones::Decay`, gated on `temporal_half_life_seconds>0` (new param, default 7 days = input `TemporalHalfLifeDays`; zero-init callers keep legacy `strength=1.0`) |
| **H-3** | Indicator gates on `prev_calculated==rates_total`: no new closed bar ⇒ zero `CopyRates`/stamp rebuild/integrity work (static before/after in code comment and §5) |
| **F6** | M15 + M5 join the MTF hierarchy: `QSMC_MTFSnapshot.m15/m5`, `QSMC_MTF::Evaluate5` (3-frame `Evaluate` kept, identical contract), indicator copies both frames, renders show `M15=… M5=…` on both sides, Python `mtf_evaluate(...,m15=,m5=)` optional args |
| **M-1b** | `CQSMCChart::DrawLevel` added; indicator wires zones (active/touched) + live levels + PDH/PDL behind `ShowChartObjects=false` (opt-in, default off, redrawn once per processed bar) |
| **M-2** | Spec-§6 scenario engine: `Include/QSMC/QSMC_SvpScenario.mqh` (`Run` = fresh engine + declarative expectations, no-lookahead by construction) + `Scripts/QSMC/Test_Scenario.mq5` + Python `scenario_run` + harness scenario |
| **M-3** | Target expression deduped into `QSMC_TargetFor` at all **8** register sites (the audit's 6 + equal-level ×2), removing4 degenerate constant comparisons like `(QSMC_BIAS_BEAR==QSMC_BIAS_BULL)`; prior-day scan deduped via `Session::PriorDay` used by `Build` and `Liquidity::PDH_PDL`. (The copies lived in `QSMC_SvpEngine::Process`, not the indicator's OnCalculate — the indicator never computed targets.) |
| **L-5** | Adaptive V170 tail: `max(128, ~2 chart days +12.5%)` bars instead of fixed 128 |
| **SMT peer** | `PeerSymbol=""` input (default off) → peer `CopyRates` → `V170::Evaluate(...,peer_n,...)`; SMT aligns by timestamp so unequal windows are safe; explicit `if/else` (array ternary is a compile risk) |
| **L-3** | Document-only: `ApproachDistancePoints*_Point` conversion verified correct |
| **Integration** | Harness `scen_pipeline_integration`: full indicator-shell contract over synth(160) — causality, as-of monotonicity, render determinism, final-bar render |
| **Carried** | L-2 (~60 lines dead code in V170/spec paths) and L-4 (binning duplication Auction/Regime/Delta) remain **documented limitations**, unchanged |

Dashboard 12-group structure, decision windows, alerts-on-new-bar, and all Phase 0–2 semantics are untouched.

---

## 2. Severity findings — ERROR INVENTORY (the "locate the errors" deliverable)

### 2.1 Found and FIXED in this pass

| ID | Sev | Location | Symptom if run | Fix |
|---|---|---|---|---|
| **E1** | **High** | `Scripts/QSMC/Test_Dashboard.mq5` lines 33 & 138 | Loop `for(i=0..n-1) Process(r,i,p)` passes `closed=0` on the first call → engine returns false → test prints `FAIL process stopped at bar 0` **immediately at runtime**. The MQL5 toolchain being blocked hid this; the test was never executable as written | `Process(r,i+1,p)` (closed-count contract; `Test_EngineNoLookahead` already used `i=1..N` correctly) |
| **E2** | Medium | `scenario_run` (this pass, Python) | Initial version passed the step **index** as `closed` → the current bar was never processed (off-by-one), so "after step k" meant "after step k−1" | `e.process(steps, s+1, p)`; probe-derived expectation values regenerated afterwards |
| **E3** | Medium | `scenario_run` (Python) | Expectations with `step` beyond the bar list were **silently skipped** → a mistyped scenario could pass with `failed=0` | `touched` set; untouched expectations counted as failed (`step out of range`) — now mirrors the MQL5 `Run()` behaviour |
| **E4** | Low | `scen_pipeline_integration` assertion | Assumed every render starts with `1. DECISION:`; renders actually start with the `QSMC DASHBOARD asof=…` header → false failure | Check `"\n1. DECISION:" in s`; empty early renders allowed, final bar must render |
| **E5** | Low | `Indicators/QSMC_SmcVpEngine.mq5` (peer wiring) | `peer_n>0?peer_tail:NoPeerRates` — array ternary is a compile risk, unverifiable with the blocked toolchain | explicit `if/else` calls |
| **E6** | Info | Edit anchors (Types/Session/Chart) | First edit batch used remembered signatures (`EngineParams` in wrong file, `Build` with `const int n`, old chart namespace API) → 5 anchor misses; one intermediate state called `PriorDay` before it existed | re-read actual bytes, re-anchored, repaired immediately; final static = 0 problems |

### 2.2 Verified NOT present (regression sweep)

- Degenerate constant comparisons (`QSMC_BIAS_X==QSMC_BIAS_Y` as direction): **none left** in code (only the explanatory comment in the Engine).
- `Process(r,i,…)` closed-count loop bugs: none beyond E1 (`Test_EngineNoLookahead` starts at `i=1` correctly).
- DBL_MAX display leaks: `ExplainSignal` fixed; dashboard `>1.0e300` guards retained as defence-in-depth.
- Include cycles: none (all new includes are one-way, guard-protected).

### 2.3 Documented, not fixed (accepted limitations)

- **L-2** — ~60 lines of dead code in V170/spec-only paths (audit finding; cleanup deferred as non-behavioural).
- **L-4** — similar binning formulas duplicated across Auction/Regime/Delta (refactor deferred; risk > benefit).

> **Label correction (Phase 9):** the L-2/L-4 labels above were reused here
> for different content than the Phase 0 audit's definitions (L-2 =
> `CQSMCIntegrity` non-overlap detection gap; L-4 = `time % 86400` day-boundary
> assumption). The Phase 0 definitions govern; both were implemented in
> Phase 9 (`docs/QSMC_v1.70_Phase9_Report.md`). The dead-code/binning items
> remain what §2.3 describes.
- **MQL5 compilation/tests: BLOCKED** — no MetaEditor/`metaeditor64` in this environment (checked three times across phases; not re-searched). Every MQL5 file in this repo (27 tests + indicator) is **static-checked only**; no MQL5 test is claimed as passed.

---

## 3. Files inspected / modified

**Modified (12):** `Include/QSMC/QSMC_Types.mqh`, `QSMC_SvpEngine.mqh`, `QSMC_SignalRegistry.mqh`, `QSMC_SvpSession.mqh`, `QSMC_SvpLiquidity.mqh`, `QSMC_SvpZones.mqh`, `QSMC_SvpMTF.mqh`, `QSMC_SvpChart.mqh`, `QSMC_SvpDashboard.mqh`, `Indicators/QSMC_SmcVpEngine.mq5`, `Scripts/QSMC/Test_Dashboard.mq5`, `tools/audit/qsmc_reference_harness.py`.
**Added (2):** `Include/QSMC/QSMC_SvpScenario.mqh`, `Scripts/QSMC/Test_Scenario.mq5`.
**Read for audit:** `QSMC_SvpTemporalOB.mqh`, `QSMC_SvpV170.mqh` (peer/SMT path), `QSMC_SvpSMT.mqh`, `QSMC_SvpReplay.mqh`, all phase reports, all existing tests' `Process` call sites.

---

## 4. Change explanations (behavioural impact)

- **Touch semantics (M-5)** — the only intentional signal-behaviour change: FVG/OB signals now touch when price enters the zone bounds instead of `midline±tolerance`. Level-only signals (structure/liquidity/PDH/PDL/equal-level) are byte-identical. Close-at-level confirmation is unchanged, so wick-only pierces remain approaches.
- **Temporal decay (M-4a)** — zone `temporal_strength` now decays from `event_time` with a 7-day half-life (engine default). Only affects AOI score weighting (no test pins engine strength at 1.0; the temporal unit test still calls `ApplyDecay` directly). `half_life<=0` ⇒ exact legacy behaviour.
- **PDH/PDL failure (M-7)** — failed scans leave prior values (initial 0) untouched; dashboard shows `n/a` via its `pdh>0` guard exactly as before. `Session::Build` keeps sentinels **with** its ready-flag (the audited-correct pattern).
- **MTF (F6)** — 3-frame `Evaluate` contract unchanged (M15/M5 explicitly not-ready); `Evaluate5` used by the indicator. Aggregate votes over up to 5 frames with the same unanimity rule.
- **Target dedup (M-3)** — `QSMC_TargetFor` is bit-identical to the 8 replaced copies (the constant comparisons happened to evaluate to the correct signs).
- **Indicator (H-3, L-5, peer, chart)** — per-tick work reduced to zero between new bars; tail window grows on low-TRF charts; peer and chart objects are default-off so existing behaviour is unchanged unless the new inputs are set.
- **Scenario engine (M-2)** — pure addition; `Run` uses `Process(r, s+1, p)` so every read is index-bounded (no-lookahead by construction).

---

## 5. Tests added / executed

**Executed (Python reference harness, exit 0):**

```
TOTALS      OLD: 18 pass / 19 fail   NEW: 37 pass / 0 fail
ENGINE TOTALS: 80 pass / 0 fail          (was 72 → +4 scenario, +4 integration)
```

New checks, all PASS: `scenario_lifecycle_5of5`, `scenario_tight_full`, `scenario_truncation_no_lookahead`, `scenario_out_of_range_fails`, `integration_causal_timestamps`, `integration_asof_monotonic`, `integration_render_determinism`, `integration_render_nonempty`.

Scenario expectation values (synth(130), probe-verified): step4 → act0/NO_CLEAR; step15 → act7/WATCH (bounds 4–12); step60 → act10/WATCH (8–14); step94 → act11/BUY/CHOCH; step119 → act23/BUY/CHOCH (exact; also holds on `steps[0..119]` alone = the no-lookahead proof); step129 → act23/BUY/CHOCH.

**Static:** 65 `.mqh/.mq5` files, **0 problems** (string/comment-stripped bracket balance).

**MQL5 (BLOCKED — not executed, not claimed passed):** new `Test_Scenario.mq5` (lifecycle 5 expectations + tight truncation + out-of-range guard, values mirror the Python probe); `Test_Dashboard.mq5` repaired (E1). Total suite: 27 test scripts.

**H-3 measurement (static path analysis, stated as required):** before — every tick did `CopyRates(_Symbol,_Period,0,rates_total,…)` + rebuilt `closed` stamps + `Integrity.Observe` → **O(rates_total) work per tick** (e.g. 100k bars ⇒ ~100k element copies × ticks/s). After — the gate returns before any copy while `prev_calculated==rates_total`, so between new bars the indicator does **O(1)** work; the full path runs exactly **once per new closed bar** (plus history reload/period change, when `rates_total` changes).

---

## 6. Compilation results

**MQL5 compilation: BLOCKED.** No MetaEditor toolchain exists in this environment (three prior toolchain checks across phases; not re-run per standing instruction). All MQL5 changes are static-checked (§5) and Python-mirror-verified where behaviour matters. **No MQL5 test or compilation is claimed to have passed.**

Python harness compiled and ran clean (`python3 tools/audit/qsmc_reference_harness.py` → exit 0).

---

## 7. Remaining defects / risks

1. **MQL5 unexecuted** — 27 tests incl. `Test_Scenario`, repaired `Test_Dashboard`, and every Phase 0–2 test await a real MetaEditor run. Highest-risk unverified surfaces: the M-5 bounds touch, `Evaluate5`, chart object wiring, peer `CopyRates`.
2. **L-2 / L-4** — documented limitations (dead code, binning duplication), deliberately not touched.
3. **Phase 2 acceptance** — the 12-group derivation table in `docs/QSMC_v1.70_Phase2_Report.md` still awaits user approval (correction would rework Render only; this pass did not change group semantics — only group 4 now also prints M15/M5).
4. **SMT peer** — wired but only lightly specified (spec §8); no peer-divergence scenario test beyond the `peer_n>0` path existing.

---

## 8. Recommended next phase

**Phase 4 = MetaEditor validation.** When a Windows/MetaEditor environment is available: compile the indicator + 27 tests, run `Test_Scenario`/`Test_Dashboard` first (they carry this pass's new expectations), then the full suite; fix any compile deltas the static check cannot see (arg types, array ternaries — already removed —, struct defaults). After that, the remaining product work is live-chart soak (default-off chart/peer/alerts) and the user's verdict on the Phase 2 12-group table.

---

## 9. Evidence

- Harness: `python3 tools/audit/qsmc_reference_harness.py` → **exit 0** — OLD 18/19, NEW 37/0, **ENGINE 80/0**.
- Static: 65 files, 0 problems.
- Version: `QSMC_VERSION "1.70-phase3"`, indicator shortname `QSMC SMC VP Engine 1.70 Phase 3`.
- Commits: `feat(phase3)` / `test(phase3)` / `docs(phase3)` (see git log).
- Prior reports: `docs/QSMC_v1.70_Phase0_Audit.md` … `Phase2_Report.md`.
