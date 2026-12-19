# QSMC v1.70 — Phase 1.4 Report: Multi-Timeframe Foundation

**Phase:** 1.4 (spec §4 / H-4) — D1/H4/H1 closed-bar context feeding the
`higher_tf` slot of `QSMC_Decision::Assemble`, with higher-timeframe bias,
local direction, and entry readiness kept separate (bias ≠ signal).
**Date:** 2026-12-19
**Status:** **PASS WITH CONDITIONS** (all deliverables executed in Python;
MQL5 compilation and test execution remain BLOCKED — no MQL5 toolchain in
this environment, verified again this phase).

---

## 1. Architecture report

### What was added

| Component | File | Role |
|---|---|---|
| `QSMC_MTF` module (new) | `Include/QSMC/QSMC_SvpMTF.mqh` | Causal structure-only pass per timeframe (`StructureBias`), per-frame readiness (`SetLevel`), and the agreement/conflict aggregator (`Evaluate`) |
| `QSMC_MTFLevel` / `QSMC_MTFSnapshot` | same | `{bias, ready, asof, bars}` per frame; aggregate `{d1,h4,h1,bias,conflict,asof}` |
| `Decide(higher_tf=NEUTRAL)` | `Include/QSMC/QSMC_SvpEngine.mqh` | Fourth `Assemble` slot now fed by MTF context; `+htf` evidence suffix; conflict-WATCH branch |
| `QSMC_Readiness` + `Readiness()` | same | Lifecycle census (detected/watching/approaching/zone_touched/awaiting/confirmed/active) — counts, no thresholds, no scoring |
| Indicator wiring | `Indicators/QSMC_SmcVpEngine.mq5` | `input int MTFContextBars=120`; bounded `CopyRates` of D1/H4/H1 closed bars refreshed **only on `did_process`** (once per new chart bar, never per tick); `LatestMTF`; `LatestDecision=Engine.Decide(LatestMTF.bias)`; shortname → Phase 1.4 |
| Version | `Include/QSMC/QSMC_Types.mqh` | `1.70-phase1.3` → `1.70-phase1.4` |

### Design decisions (binding, per spec §4)

1. **Frames = D1 (major context) / H4 (primary directional) / H1
   (intermediate).** M15/M5 lower-frame context is deferred — documented
   limitation (below).
2. **One calculation, many timeframes.** `StructureBias` reuses
   `QSMC_Core::ConfirmSwing` + `QSMC_Core::EvaluateBreaks` with the chart
   engine's causal rules (strict swing confirmation, close-cross breaks,
   zeroing of consumed levels). Timeframes can therefore never contradict
   each other because of different logic — only because of data.
3. **Readiness gating.** A frame with fewer than `left+right+1` bars is
   `ready=false` and excluded from the aggregate; a ready frame with no
   structural opinion returns NEUTRAL and *abstains* (it does not vote).
4. **Aggregation = unanimity among ready non-neutral frames.** Any
   contradiction sets `conflict=true` and collapses the aggregate to
   NEUTRAL — a bearish D1 vetoes bullish H4/H1 confluence instead of being
   outvoted (major-context-first hierarchy from the spec).
5. **Decision layer: the tally governs.** `higher_tf` feeds
   `QSMC_Decision::Assemble`'s existing fourth slot (±1, no new
   thresholds). BUY/SELL reasons gain `+htf` only when the higher timeframe
   actually aligned. A *contrary* higher timeframe forces a WATCH —
   `"waiting for higher-timeframe agreement: local X vs higher-timeframe
   Y"` — **only when the confluence tally is otherwise inconclusive**
   (score 0 after the ±3 test): a strong local signal is not silently
   suppressed, but the engine never reports a bare level wait while major
   context disagrees. Conflict-WATCH is checked before the level-wait
   chain, so disagreement is reported at the right priority.
6. **`Decide()`'s default argument is `NEUTRAL`**, so every existing test
   and call site behaves exactly as in Phase 1.3.
7. **V170's internal `Assemble` call is untouched** (still NEUTRAL) —
   `Test_AdvancedSelfTest`'s interface and behavior are preserved; V170
   remains the historical context view, the engine `Decide` is the MTF-aware
   one.
8. **Refresh granularity.** MTF context updates once per new chart bar
   (inside `if(did_process)`); `CopyRates` copies `want` bars and drops the
   forming last element — the same closed-bars-only pattern already proven
   on the chart path (`ArraySetAsSeries` before `CopyRates`).

## 2. Severity-ranked findings

| # | Sev | Finding | Status |
|---|---|---|---|
| F1 | HIGH | First draft of `QSMC_SvpMTF.mqh` contained placeholder garbage (`m_last_low_placeholder`, `if(false){}`) — violates the standing "no empty placeholder modules" rule | **Fixed** — file rewritten in full before any dependent work; a placeholder scan is now part of the static check |
| F2 | MEDIUM | MTF context ages between chart bars (updated only on `did_process`); a fast H1 move mid-bar is seen at the next chart bar, not the tick it happens | Accepted, documented — refresh-per-tick would violate the performance rule (no full recalc per tick) for negligible analytic value |
| F3 | MEDIUM | The acceptance window for liquidity levels is `equal_tolerance × point` = 0.001 for the test's point size; a fixture whose close steps past the window in one jump classifies as reject-then-break, not acceptance | Documented in the `synth_grind` fixture (park at `top-0.25`, single jump to `top+0.0005`); not a code defect — behavior matches `ClassifySweep` by design |
| F4 | LOW | `Test_SvpEngineSelfTest.FillSynth` omits the harness's 118/119 pullback bars | Verified **informational**: both variants produce identical decision outcomes at every tested window (n=5/88/400 → NO_CLEAR/WATCH/BUY score 4); no divergence, no action |
| F5 | LOW | D1 window default is 120 bars (~4 months of D1) — a small structural sample for major context | Configurable via `MTFContextBars`; larger windows are bounded by the once-per-bar refresh; no arbitrary minimum enforced beyond `left+right+1` |
| F6 | LOW | M15/M5 lower-frame context not implemented | Documented limitation (deferred to a later phase; spec's MTF hierarchy lists them but Phase 1.4 scope is D1/H4/H1) |
| F7 | INFO | `Decide` conflict-WATCH requires local structure ≠ NEUTRAL; when local structure is NEUTRAL the level/pending waits are reported instead (no contradiction to report) | By design — a NEUTRAL local frame has no claim to conflict with |
| F8 | INFO | `Readiness()` counts states but applies no thresholds (no "N confirmations = ready") | Deliberate: avoids arbitrary score thresholds per standing constraints; presentation layer will consume raw counts |

No CRITICAL findings this phase.

## 3. Files inspected

- `Include/QSMC/QSMC_Types.mqh`, `QSMC_SvpCore.mqh` (ConfirmSwing /
  EvaluateBreaks / BreakAt signatures and causal semantics),
  `QSMC_SvpDecision.mqh` (Assemble slot weights), `QSMC_SvpEngine.mqh`
  (Process/Decide/Readiness), `QSMC_SvpMTF.mqh` (new, reviewed in full),
  `QSMC_SvpLiquidity.mqh` (sweep classification — acceptance window),
  `QSMC_SvpZones.mqh`, `QSMC_SignalRegistry.mqh`
- `Indicators/QSMC_SmcVpEngine.mq5` (full, after edits)
- `Scripts/QSMC/Test_SvpEngineSelfTest.mq5` (fill parity vs harness),
  `Scripts/QSMC/Test_MTFContext.mq5` (new, reviewed in full)
- `tools/audit/qsmc_reference_harness.py` (ports, fixtures, scenarios)

## 4. Files modified

| File | Change |
|---|---|
| `Include/QSMC/QSMC_SvpMTF.mqh` | **new** — MTF module (rewrite after F1) |
| `Include/QSMC/QSMC_SvpEngine.mqh` | `QSMC_Readiness` struct; `Readiness()`; `Decide(higher_tf=NEUTRAL)` + conflict-WATCH branch + `+htf` suffix |
| `Include/QSMC/QSMC_Types.mqh` | version → `1.70-phase1.4` |
| `Indicators/QSMC_SmcVpEngine.mq5` | MTF include/input/globals; closed-bar D1/H4/H1 refresh on `did_process`; `Decide(LatestMTF.bias)`; shortname Phase 1.4 |
| `tools/audit/qsmc_reference_harness.py` | ports: `structure_bias`, `mtf_set_level`, `mtf_evaluate`, `decide(higher_tf)`, `readiness`; fixtures `stair`, `synth_grind`; 3 scenarios / 18 assertions |
| `Scripts/QSMC/Test_MTFContext.mq5` | **new** — MQL5 mirror of all 18 assertions |

No public interface changed silently: `Decide()` gained an optional
argument (default preserves all call sites), indicator inputs/buffers
unchanged apart from the new `MTFContextBars`.

## 5. Change explanations

- **Why reuse the chart engine's structure rules for every frame?** Spec §4
  requires the hierarchy to be one coherent system; separate MTF logic is
  the classic source of "D1 says X, M1 says not-X because the rules
  differ". Reuse makes contradiction a data property, testable.
- **Why unanimity + veto instead of weighted voting?** Weighted voting
  needs arbitrary weights (forbidden: no arbitrary thresholds). Unanimity
  among *ready* frames with explicit conflict reporting is the minimal
  rule that cannot invent agreement.
- **Why does conflict-WATCH only fire on an inconclusive tally?** The
  tally is the pre-existing, tested decision authority (±3 confluence).
  Overriding a strong local signal with any contrary H4 tick would change
  Phase 1.3 behavior beyond what was asked; forcing WATCH only when the
  engine would otherwise stall on a level wait gives the higher timeframe
  a veto exactly where ambiguity already existed.
- **Why refresh MTF only on `did_process`?** Guarantees the performance
  contract (no per-tick full recalculation) and closed-bar determinism;
  the context is structural (bars), so intra-bar staleness cannot repaint
  anything.
- **Why does `Readiness()` return counts, not a verdict?** Entry readiness
  is a separate information group from bias (spec §7); a boolean "ready"
  would conflate them and reintroduce an arbitrary threshold.

## 6. Tests added

- `Scripts/QSMC/Test_MTFContext.mq5` — 18 expectations in 3 groups:
  structure bias per frame (bull/bear staircase → BULL/BEAR, ranging
  sawtooth → NEUTRAL, 5 bars → not ready, future-bar causality), agreement
  (unanimity, D1-veto conflict, NEUTRAL abstention, not-ready exclusion,
  all-abstain, nothing-ready), decision + readiness (grind fixture state,
  level-wait WATCH, aligned `+htf` BUY, contrary agreement-WATCH,
  bucket partition at n=160, zero-active at n=400, census ≤ registry).
- Harness: `scen_mtf_structure`, `scen_mtf_agreement`,
  `scen_decide_htf_readiness` — same 18 assertions, same fixtures.

## 7. Tests actually executed

| Suite | Result |
|---|---|
| Harness OLD (Phase 0 baseline) | 18 pass / 19 fail (unchanged — expected OLD defects) |
| Harness NEW (audited ports) | **37 pass / 0 fail** |
| Harness ENGINE (Phase 1.3+1.4 ports) | **27 pass / 0 fail** (was 9/0; +18 this phase) |
| Harness exit code | **0** |
| Static check (all `.mq5`/`.mqh`, brace/paren balance + placeholder/TODO scan) | **59 files, 0 problems** |
| MQL5 compilation | **BLOCKED** — no MetaEditor/wine/mono toolchain (re-checked this phase) |
| MQL5 test execution | **BLOCKED** — cannot be run; `Test_MTFContext.mq5` is verified only through its Python mirror |

Divergences caught and fixed during this phase (before reporting):
`confirm_swing` return-key mismatch in the new port; grind fixture
reject-vs-acceptance classification (F3); first-draft placeholder module
(F1). Every fixture claim (staircase → BULL/BEAR, grind state
BULL/BULL/BEAR confluence=2) was verified empirically, not assumed.

## 8. Compilation results

**BLOCKED — explicitly, not "unverified".** `metaeditor`, `wine`,
`wine64`, `mono` are absent from this environment (re-checked this
phase); the MQL5 code cannot be compiled here. All MQL5 evidence above is
static (balance/token checks + full-source eyeball review against
signature-checked calls) plus executed Python mirrors. No test is claimed
as passed on the MQL5 side.

## 9. Remaining defects

- **BLOCKED:** MQL5 compilation and execution of all 23 test scripts
  (19 Phase 0 + 3 Phase 1.3 + 1 Phase 1.4) — requires an MQL5
  environment.
- F2 (MTF context updates once per chart bar) — accepted design trade-off.
- F5/F6 (120-bar D1 default; no M15/M5 frames) — documented limitations.
- Phase 1.3 leftovers unchanged: no dashboard (Phase 2), no scenario
  engine (Phase 6), no H-3 performance work — all later phases.

## 10. Recommended next phase

**Phase 1.5 — Signal-lifecycle completeness (spec §7/§8)**: extend the
engine's signal transitions toward the full
DETECTED→WATCHING→APPROACHING→ZONE_TOUCHED→WAITING_CONFIRMATION→CONFIRMED→COMPLETED
(+INVALIDATED/EXPIRED) contract with per-signal explanation fields
(detection reason, distance, required confirmation, invalidation, target,
transition timestamps) already stubbed in the snapshot format — the
lifecycle states exist and are tested; the *explanation payload* and
confirmation rules (never confirm on the creation candle; touch ≠
confirmation) are the remaining Phase 1 gap. Alternatives if the user
prioritizes otherwise: Phase 2 dashboard (12 info groups) or the MQL5
toolchain issue (compile + run all 23 tests on a Windows/MetaTrader
environment).
