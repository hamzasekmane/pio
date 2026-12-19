# QSMC v1.70 — Phase 1.3: Foundation Completion (Engine Extraction, Bias Wiring, Decision Layer)

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Predecessor:** Phase 0 audit (`docs/QSMC_v1.70_Phase0_Audit.md`)

**Phase status: PASS WITH CONDITIONS** — all logic-level validation is green (executed reference model), all MQL5 sources are structurally validated, but MetaEditor compilation and MetaTrader test execution remain **BLOCKED** in this environment. No compilation pass is claimed.

---

## 1. Repository architecture report (delta)

Phase 0 left the entire analysis pipeline inside a 7,400-character `OnCalculate` — untestable as a unit, with zone/liquidity evidence hard-wired to `NEUTRAL` at the V170 call site (so `QSMC_Decision::Assemble` provably always returned 0). Phase 1.3 restructures as follows:

```
BEFORE                                    AFTER
──────────────────────────────            ──────────────────────────────────────
Indicators/QSMC_SmcVpEngine.mq5           Indicators/QSMC_SmcVpEngine.mq5
  ├─ data acquisition (CopyRates)           ├─ data acquisition (CopyRates)
  ├─ integrity (CQSMCIntegrity)             ├─ integrity (CQSMCIntegrity)
  ├─ ALL analysis state (8 globals)         ├─ CQSMCEngine  ← new include
  ├─ full per-bar pipeline inline           │    ├─ owns all analysis state
  └─ V170 (neutral biases)                  │    ├─ Process(closed bars)  [exact
                                            │    │   mechanical extraction of the
                                            │    │   Phase 0 pipeline]
                                            │    ├─ structure/zone/liquidity biases
                                            │    └─ Decide() → WATCH reason
                                            ├─ V170 (REAL biases)
                                            └─ LatestDecision = Engine.Decide()
```

* **`CQSMCEngine`** (new, `Include/QSMC/QSMC_SvpEngine.mqh`): owns `CQSMCZones`, `CQSMCSignalRegistry`, `CQSMCLiquidityBook` plus all former indicator globals (`last_processed`, bias, swing levels, PDH/PDL). `Process(r, closed, params)` is a **line-faithful extraction** of the Phase 0 loop — same event order, same expressions, same guards — plus three bias updates (documented below). `Reset()` provides full deterministic reprocessing for integrity rewind.
* **`QSMC_EngineParams`**: swing left/right, period seconds, expiry bars, pre-converted `equal_tolerance`/`approach_distance`/`point`. The indicator converts its inputs exactly as before (`input *_Point`).
* **Decision layer** (`QSMC_SvpDecision.mqh` extended, `Assemble` untouched): `QSMC_DecisionOutput` = `NO_CLEAR_SETUP | WATCH | BUY_BIAS | SELL_BIAS` and `QSMC_DecisionState {output, bias, score, reason}`. `CQSMCEngine::Decide()` uses the pre-existing ±3 confluence threshold (no new arbitrary thresholds) and, on insufficient confluence, explains **exactly** what is pending, in priority order: standing structure level → active signals awaiting confirmation → genuinely nothing pending.
* **Bias wiring (Phase 0 finding M-2)**: `zone_bias` = direction of the most recently *registered* zone event; `liquidity_bias` = direction of the most recent liquidity-derived event (equal-levels, sweep, PDH/PDL rejection); `structure_bias` = existing break bias. All three now feed `QSMC_V170::Evaluate` instead of two `NEUTRAL` constants.
* Version bumped: `QSMC_VERSION = "1.70-phase1.3"`, indicator shortname "…Phase 1.3" (documented, not silent).

**Behavior changes (intentional, documented):**

1. V170 confluence/tree/decision outputs now reflect real zone/liquidity evidence (before: always neutral inputs, `Decision::Assemble` always 0).
2. `LatestDecision` is computed each processed batch (rendered when the dashboard lands — same dormant-consumer pattern as `LatestV170`).
3. Nothing else changed: event order, expressions (including the original target-math quirks), guards, and public interfaces are byte-faithful to Phase 0. Style cleanup of the `(QSMC_BIAS_BEAR==QSMC_BIAS_BULL)` constant-comparisons is deliberately deferred (mechanical-move discipline).

## 2. Findings raised this phase

| Sev | Finding | Status |
|---|---|---|
| HIGH (test-design) | The synthetic fixture initially produced **identical extreme prices at reversal bars**, so `ConfirmSwing`'s strict `>=` rejected every swing high — silently disabling structure breaks, equal-highs events, and BUY-BIAS wiring in the test series. Discovered only because the executed harness refused to confirm the expected outcome. | **FIXED** — padding is now body-direction dependent (up bars +0.20/−0.15, down bars +0.15/−0.20); documented in `synth()` and mirrored in all three MQL5 tests. |
| MEDIUM | WATCH-priority window mis-specified during test design (160 bars already include the rally). | Fixed: pure-ranging window is bars `[0,88)`. |
| INFO | `Decide()` reports score/bias honestly: a lone bullish structure (score 2) yields `NO_CLEAR_SETUP`/`WATCH`, never `BUY_BIAS` — bias ≠ setup ≠ entry, per spec §7. | By design, asserted by tests. |

## 3. Exact files inspected

All 53 MQL5 files present after Phase 0 (33 headers, 1 indicator, 19 test scripts), plus the Phase 0 audit report and harness.

## 4. Exact files modified & explanations

| File | Change |
|---|---|
| `Include/QSMC/QSMC_SvpEngine.mqh` | **New.** Deterministic pipeline extracted from `OnCalculate`; adds bias tracking (`m_zone_bias`, `m_liq_bias`) at the exact event sites; adds `Decide()`; `Reset()` for replay. |
| `Include/QSMC/QSMC_SvpDecision.mqh` | Added `QSMC_DecisionOutput` enum + `QSMC_DecisionState` struct. `Assemble` untouched (existing tests depend on it). |
| `Indicators/QSMC_SmcVpEngine.mq5` | Reduced to data-acquisition shell: CopyRates → stamps → integrity → `Engine.Process` → V170 with real biases → `LatestDecision`. All 8 analysis globals removed (owned by engine now). |
| `Include/QSMC/QSMC_Types.mqh` | Version → `1.70-phase1.3`. |
| `Scripts/QSMC/Test_EngineReplayDeterminism.mq5` | **New** — batch vs 10-bar-chunked vs fresh/reset reprocess must produce byte-identical state snapshots (signals, zones, levels, biases, decision). |
| `Scripts/QSMC/Test_EngineNoLookahead.mq5` | **New** — processes bar-by-bar; after every bar asserts: no `available_time`/`event_time`/`touch/confirmation/termination/last_update`/`validation`/`transition` time exceeds the processed bar, and a signal registered at bar `t` is still `DETECTED` (creation-candle guard). |
| `Scripts/QSMC/Test_EngineDecision.mq5` | **New** — `NO_CLEAR_SETUP` (5 quiet bars), `WATCH` with exact reason (ranging window 0–87), `BUY_BIAS` with all three biases wired bull (full 400-bar rally), plus pipeline-activity sanity. |
| `tools/audit/qsmc_reference_harness.py` | Added faithful Python ports: `confirm_swing`, `break_at`/`evaluate_breaks`, `classify_sweep`, `pdh_pdl`, `detect_fvg`/`detect_ob`, `LiquidityBook.process`, full `Engine.process/decide`, `synth()` recipe, `engine_snapshot()`; 3 engine scenarios; `Bar` gained `open` (OB detector), zone/liquidity ports gained `validation_time`/`transition_time` fields. |

## 5. Tests added

3 MQL5 scripts (above) + 3 harness engine scenarios (replay determinism, no-lookahead, decision outputs) — 13 new assertions total in the harness engine section.

## 6. Tests actually executed

| Suite | Executed | Result |
|---|---|---|
| Reference harness — Phase 0 scenarios (OLD vs NEW) | **YES** | OLD 18/19 fail · NEW **37 pass / 0 fail** (unchanged — regression clean) |
| Reference harness — engine scenarios (NEW logic, mirrors MQL5 engine line-for-line) | **YES** | **9 pass / 0 fail** (replay: batch==chunked==reset; no-lookahead over all 400 bars; NO_CLEAR/WATCH/BUY decision outputs; all three biases wired) |
| Static structural validation, all 57 MQL5 files (brackets, guards, `#endif`) | **YES** | **0 problems** |
| Regression greps (indicator free of legacy state; V170 wired to real biases; version bump) | **YES** | 12/12 pass |
| 22 MQL5 test scripts (15 original + 4 Phase 0 + 3 Phase 1.3) | **NO — BLOCKED** | not executed |
| MetaEditor compilation | **NO — BLOCKED** | not executed |

The synthetic recipe was debugged *through* the harness: the first fixture attempt failed to produce BUY BIAS, which exposed the equal-extreme flaw (§2) before any MQL5 test encoded the wrong expectation.

## 7. Compilation results

**BLOCKED** — no MetaEditor/MetaTrader/Wine in this environment (re-verified this phase). Required: compile the indicator + all 22 scripts in MetaEditor, run scripts in MetaTrader, archive logs.

## 8. Remaining defects and limitations

Unchanged from Phase 0 and still open: H-3 per-tick full-history copy (Priority 4, needs measurement), H-4 MTF hierarchy, M-1 dashboard, M-3 duplicates, M-4 disconnected modules (TemporalOB decay, SMT peer, `ClassifySwing`), M-5 zone-bound touch, M-6 docs/harness aggregation, M-7 sentinel side-effect, L-2…L-5. Additionally: `LatestDecision`/`LatestV170` are computed but not yet rendered; bias updates are "most recent event" heuristics (documented, deterministic, non-probabilistic) and will be revisited when the confluence engine is redesigned; the reference model must stay in sync with MQL5 until MetaTrader execution exists.

## 9. Recommended next phase (Phase 1.4)

1. ** Unblock the compile gate** (Windows/MetaTrader or CI with MetaEditor): compile everything, run all 22 scripts, archive logs, fix failures — no new features until green.
2. **Multi-timeframe foundation (spec §4 / H-4)**: D1/H4/H1 context via closed-bar-only `CopyRates` on higher timeframes, feeding higher-TF bias into `QSMC_Decision::Assemble`'s currently-neutral `higher_tf` slot; separate bias vs entry-readiness in outputs.
3. **Dashboard (spec §8)**: render `LatestDecision` + engine state (session, regime, D1…M15 context, BSL/SSL, PDH/PDL, AOIs with distance, POC/VAH/VAL, signal lifecycle, WATCH reason) — the data now exists behind stable accessors.
4. Performance measurement baseline for H-3 before touching the copy path.

## 10. Final statuses

| Item | Status |
|---|---|
| Engine extraction (faithful, behavior-preserving) | **PASS** (executed reference model + static validation) |
| Zone/liquidity bias wiring (M-2) | **PASS** (executed: all three biases verified wired) |
| Decision layer with exact WATCH reasons (spec §7) | **PASS** (executed: NO_CLEAR / WATCH / BUY outputs) |
| Deterministic replay (batch == incremental == reset) | **PASS** (executed in reference model) |
| No-lookahead full pipeline | **PASS** (executed in reference model, all 400 bars) |
| New MQL5 tests added | **PASS** |
| MQL5 compilation | **BLOCKED** |
| MQL5 test execution (22 scripts) | **BLOCKED** |
| **Phase 1.3 overall** | **PASS WITH CONDITIONS** |
