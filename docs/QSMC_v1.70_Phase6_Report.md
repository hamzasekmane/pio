# QSMC v1.70 — Phase 6 Report: V170 Subsystem Ports (executed coverage)

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Base:** `6fb7013` (Phase 5)
**Scope:** Phase 5's recommended next step — port the remaining pure-logic `QSMC_V170::Evaluate` subsystems to the Python reference harness so spec-8 behaviour is *executed* evidence instead of MQL5-only source reading.

---

## 1. Architecture

**14 ports added** to `tools/audit/qsmc_reference_harness.py`, each a faithful line-for-line mirror with the MQL5 `bool` return preserved as an `ok` flag and out-struct zeros kept on the false path:

| Port | MQL5 source | Notes |
|---|---|---|
| `auction_classify` | `QSMC_Auction::Classify` | AMT proxy: window range vs mean TR + close outside prior range |
| `wyckoff_detect` | `QSMC_Wyckoff::Detect` | heuristic phases A–E, spring/upthrust/range-position |
| `delta_estimate` | `QSMC_Delta::Estimate` | tick-volume proxy; **faithfully keeps** the original adding every bar to *both* `estimated_delta` and `cumulative_delta` |
| `time_cycles_build/get` | `QSMC_TimeCycles::Build/Get` | 24 broker-server hour buckets |
| `nodes_build` | `QSMC_Nodes::Build` | HVN == POC exactly as the MQL5 original |
| `mo_get` | `QSMC_MO::Get` | first open of the current server day |
| `context_evaluate` + `in_window` | `QSMC_Context::Evaluate/InWindow` | kill-zone flag + anchored VWAP (tick-volume weighted) |
| `smcx_extract` | `QSMC_SmcX::Extract` | causal latest-bar features; percentile over the *prior* `min(50,n-1)` bars |
| `confluence_evaluate` | `QSMC_ConfluenceMatrix::Evaluate` | weight-normalized vote, tie → NEUTRAL |
| `narrative_build` | `QSMC_Narrative::Build` | exact string composition |
| `fund_evaluate` | `QSMC_Fund::Evaluate` | caller-supplied observations, stale/absent guards, COT clamp |
| `strong_score/is_strong` | `QSMC_Strong::Score/IsStrong` | bounded heuristic |
| `volume_profile_build` | `QSMC_VolumeProfileEngine::Build` | POC + value-area expansion toward larger adjacent bin |
| `tree_decide` | `QSMC_Tree::Decide` | fixed score tree |

Supporting change: `Bar` gained `tick_volume` (default **1**, matching the MQL5 tests' `volume=1`); additive, no existing scenario reads it, so no prior result moved.

Dashboard scenarios keep their synthetic V170 dict on purpose (they pin *rendering*, not subsystem math); the real subsystem values are pinned by the new scenario.

## 2. Severity findings

1. **Fixture expectation error (fixed, not a code bug):** I initially asserted the zero-range delta bar would still add its tick volume to the denominator (`100/233…`). The MQL5 original `continue`s *before* `total +=`, so the bar contributes nothing at all — the port was right, the expectation was wrong. Corrected to `100/230` on both sides with a comment, because this is exactly the kind of subtle contract a future "helpful" refactor could silently change.
2. No product defects found: every port matches its MQL5 source on hand-computable inputs (§5).

## 3. Files inspected / modified

- **Inspected (all 14 sources, verbatim):** `QSMC_SvpAuction/Wyckoff/Delta/TimeCycles/Nodes/MO/Ctx/SmcX/Confluence/Narrative/Fund/Strong/VolumeProfile/Tree.mqh` + `QSMC_Math::TrueRange`.
- **Modified:** `tools/audit/qsmc_reference_harness.py` (Bar.tick_volume, 14 ports, `scen_v170_subsystems`, registration).
- **Added:** `Scripts/QSMC/Test_V170Subsystems.mq5` (mirror, 45 checks).

## 4. Change explanations

No production `.mqh`/indicator change. The harness Bar extension is additive with a legacy-compatible default. Ports deliberately preserve original quirks (double accumulation in Delta, `hvn == poc` in Nodes) rather than "fixing" them — behaviour changes are spec decisions, not port decisions.

## 5. Tests added / executed

```
HARNESS exit 0 — OLD 18/19 · NEW 37/0 · ENGINE 141/0   (was 97 → +45)
  scen_v170_subsystems 45/45 PASS:
    auction 5 · wyckoff 8 · delta 3 · timecycles 2 · nodes 2 · mo 2 ·
    context 3 · smcx 2 · confluence 3 · narrative 2 · fund 3 · strong 3 ·
    volume_profile 2 · tree 4
STATIC semantic : 68 files · 222 defs · 991 call sites · 0 fails
BRACKET static : 68 files · 0 problems
MQL5 suite     : 30 scripts — BLOCKED, not executed, not claimed passed
```

Every expectation is hand-derived from the source formulas (e.g. auction `range_atr = 4.5/2.75`, Wyckoff `rp = (close−lo)/span`, profile `VAL = 97+2·1.5`, confluence `score = 1/3`, tree `score = 4`), not copied from port output — the port and the assertion are independent calculations.

## 6. Compilation results

**MQL5 compilation: BLOCKED** (no MetaEditor; standing instruction: no re-search). `Test_V170Subsystems.mq5` is static-checked (991-call arity sweep green) and mirror values are executed in Python — **not claimed as passed MQL5 tests.**

## 7. Remaining defects / risks

1. All 30 MQL5 scripts still await a real MetaEditor run.
2. V170's *composite* (`QSMC_V170::Evaluate` wiring, ATR feeding, SMT peer window in the indicator) remains MQL5-only — subsystems are covered individually; the assembly line is covered statically.
3. Quirks preserved on purpose (Delta double-count, Nodes `hvn==poc`) — flag to the user if spec expects different semantics.
4. L-2 / L-4 and the pending Phase 2 12-group verdict unchanged.

## 8. Recommended next phase

**Phase 7 = acceptance & wrap-up:** (a) user verdict on the Phase 2 12-group derivation table (Render-only rework); (b) a consolidated "definition of done" checklist across Phases 0–6 for the eventual MetaEditor session (which 30 tests to run first, in what order); (c) optional: port the V170 composite wiring itself so `v170_build()` exists end-to-end. After that the project is limited only by the blocked toolchain.

## 9. Evidence

```
python3 tools/audit/qsmc_reference_harness   → exit 0 — OLD 18/19, NEW 37/0, ENGINE 141/0
python3 tools/audit/mql5_static_check        → 68 files, 991 calls, 0 fails
bracket static                               → 68 files, 0 problems
```

Commits: `test(phase6)` (ports + scenario + MQL5 twin) + `docs(phase6)` (this report).
