# QSMC v1.70 — Phase 0: Repository Audit & Foundation Fixes

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` (from `fc8a8ca`) · **Role:** Senior Quantitative Engineer / Full System Audit

**Overall phase status: PASS WITH CONDITIONS** — all foundation defects found in this audit are fixed and statically validated, but MetaEditor compilation and MetaTrader test execution are **BLOCKED** in this environment (no MQL5 toolchain exists here). No compilation or in-terminal test run is claimed.

---

## 1. Repository architecture report

### 1.1 Inventory (as found)

| Area | Count | Notes |
|---|---|---|
| `Include/QSMC/*.mqh` | 33 | All logic lives here |
| `Indicators/*.mq5` | 1 | Single entry point |
| `Scripts/QSMC/*.mq5` | 15 | Print-based test scripts |
| **Total** | **49 files, 443 lines** | Single commit `fc8a8ca`; no README, no CI, no `.gitignore` content |

### 1.2 Entry point & execution flow

**Entry point:** `Indicators/QSMC_SmcVpEngine.mq5` — one chart-window indicator, 1 buffer (`DRAW_NONE`, placeholder), analysis-only. **No `OnTick`, no `OrderSend`/position management anywhere in the repository** (verified by grep) — the analysis-only constraint is intact.

Per `OnCalculate` call:

```
CopyRates(full history) → QSMC_BarStamp[] (closed bars only: closed = copied-1)
  → CQSMCIntegrity.Observe  (FNV-1a hash of retained 96-bar tail vs overlap;
                             rewind / edit / same-day-gap → full state reset + replay)
  → incremental loop over new closed bars only (skips time <= last_processed):
      ConfirmSwing(pivot=i-SwingRight) → Liquidity.Add + equal-levels signal
      close-cross of last swing high/low → EvaluateBreaks (BOS/CHoCH/MSS) → signal
      Liquidity.Process per level (one transition per level) → sweep signal
      PDH_PDL rejection → signal
      DetectFVG / DetectOB → Zones.Add (dedup by kind+event+direction) → signal
      Zones.Update(bar); Signals.Update(bar, prev_bar)
  → (if any bar processed) QSMC_V170::Evaluate(last 128 bars) → LatestV170
```

`LatestV170` (session, regime, auction, Wyckoff, delta proxy, SMT, time cycles, nodes, volume profile, MO, AVWAP context, features, confluence, tree, strength, narrative) is computed into a global and **never read or displayed** — the dashboard does not exist yet.

### 1.3 Module map

| Group | Modules | Wired into indicator? |
|---|---|---|
| Foundation | `QSMC_Types`, `QSMC_Buffer` (Integrity, RingDouble), `QSMC_Math` | yes |
| Structure | `QSMC_SvpCore` (ConfirmSwing, ClassifySwing, BreakAt, EvaluateBreaks) | partially — `ClassifySwing` (HH/HL/LH/LL) never called |
| Liquidity | `QSMC_SvpLiquidity` (PDH_PDL, ClassifySweep, LiquidityBook) | yes |
| Zones | `QSMC_SvpZones`, `QSMC_SvpTemporalOB` | zones yes; **TemporalOB decay never applied** (`temporal_strength` ≡ 1.0) |
| Signals | `QSMC_SignalRegistry` | yes |
| V170 context | Session, Regime, Delta, Auction, Wyckoff, SMT, TimeCycles, Nodes, MO, Ctx, SmcX, Confluence, Narrative, Fund, Strong, VolumeProfile, Decision, Tree | yes (via `QSMC_V170::Evaluate`) — but zone/liquidity biases are passed as `NEUTRAL` constants |
| Peripheral | `QSMC_SvpChart`, `QSMC_SvpAOI`, `QSMC_SvpFast`, `QSMC_SvpMetrics`, `QSMC_SvpReplay`, `QSMC_SymbolProxy` | **no** — test-only / future use |

### 1.4 Tests as found

15 scripts, all `Print("PASS/FAIL …")` style with no aggregation, no exit codes, no harness. They require MetaEditor compilation + MetaTrader execution. **There is no evidence in the repository that any test was ever executed against the current code** — and the audit proves (§4) that the two lifecycle tests *fail* against it.

---

## 2. Critical findings ranked by severity

### CRITICAL

**C-1 — Signal lifecycle contradicts its own tests and cannot detect a single-bar tap-and-reject.**
`CQSMCSignalRegistry::Update` transitioned `DETECTED→WATCHING` unconditionally (one bar of lag), and evaluated zone touch *only* from `APPROACHING`. Consequences, reproduced by the executable reference model (§7):

* Against the repository's **own** `Test_SignalLifecycle` and `Test_AuditSignalEdges`: **10 assertions FAIL** (approach/touch/waiting/confirmation/completion cascade). Those tests were never executed against current code.
* Product-critical scenario — price taps a level once and rejects (the classic SMC entry): the signal strands in `APPROACHING`/`WATCHING` and expires without ever recording `ZONE_TOUCHED`. The engine misses exactly the opportunities it exists to detect.

**C-2 — Registry starvation: the engine silently dies.**
Terminal signals/zones/liquidity levels are never reclaimed. After 128 lifetime signals (M1 XAUUSD: days), or 256 zones/levels, `Register`/`Add` return 0/`false` forever. Zone capacity failure additionally gates FVG/OB signal registration (`if(Detect… && Zones.Add…) Signals.Register`). No error, no log — silent permanent stop. (The *all-active-full-reject* policy itself is enshrined in `Test_AuditLiquidity` and was preserved; only *terminal* entries are now reclaimed.)

### HIGH

**H-1 — Zone creation bar touches its own zone.** `CQSMCZones::Update` skipped only `bar.time < available_time`; the creation bar (`==`) passes, and its range always overlaps the just-created FVG/OB → every zone starts `TOUCHED` and mitigates on the second overlapping bar. Touch history and mitigation timestamps are wrong from birth.
**H-2 — `QSMC_SvpSession::Build` computes `pdl` ≡ 0.** `ZeroMemory` leaves `pdl=0`, never re-initialized to `+DBL_MAX`; `MathMin(0, low) = 0` for any XAUUSD price. (Its sibling `QSMC_Liquidity::PDH_PDL` initializes correctly — the *duplicated* implementation is the broken one.) This value is inside the V170 snapshot and would display as "PDL: 0.00" the moment a dashboard exists.
**H-3 — Per-tick full-history copy.** Every tick: `CopyRates(0, rates_total)` + rebuild of the entire `QSMC_BarStamp[]` (100k+ bars on M1). First tick additionally processes the entire history in one `OnCalculate` (tens of millions of loop iterations across liquidity/zones/signals). Directly violates the spec ("avoid recalculating the entire historical dataset on every tick"). **Not fixed this phase** (Priority 4; must be measured in MetaTrader before/after).
**H-4 — Multi-timeframe intelligence absent.** No D1/H4/H1/M15/M5 context exists; the engine is single-chart-TF (spec §4 requires the full hierarchy and bias-vs-readiness separation).

### MEDIUM

* **M-1** Dashboard, chart visualization, and alerts entirely absent (spec §8); `DRAW_NONE` placeholder buffer; `LatestV170` never rendered.
* **M-2** Scenario engine (spec §6) and decision outputs (spec §7) absent. `QSMC_Decision::Assemble` always returns 0 with current inputs (score ±2 vs ±3 threshold) — dead computation; zone/liquidity biases hard-wired `NEUTRAL` at the `QSMC_V170::Evaluate` call site.
* **M-3** Duplicated/conflicting calculations: PDH/PDL computed twice (one correct, one broken — H-2); price-bin geometry duplicated between `SvpNodes` and `SvpVolumeProfile`; equal-levels target expression copy-pasted 6× in `OnCalculate` with constant enum comparisons (`(QSMC_BIAS_BEAR==QSMC_BIAS_BULL)`).
* **M-4** Disconnected modules: TemporalOB decay, AOI, Fund, Metrics, Replay, FastCursor, SymbolProxy, Chart unused by the indicator; SMT permanently `available=false` (no peer symbol wiring); `ClassifySwing` never called (no HH/HL/LH/LL output).
* **M-5** "Zone touch" is measured at `level ± touch_distance` (FVG/OB **midline**), not zone boundaries — signals store only `level`.
* **M-6** No README/design documentation; tests lack aggregation/exit codes; no `OnCalculate` integration test, no full-pipeline no-lookahead test, no performance benchmark.
* **M-7** `QSMC_Liquidity::PDH_PDL` overwrites caller out-params with sentinels before returning `false` (latent trap for future callers).

### LOW

* **L-1** `ArraySetAsSeries(r,false)` was called **after** `CopyRates` — correct only if the fresh-array default flag is `false`; a default of `true` would silently reverse all chronology. Fixed defensively (moved before the copy).
* **L-2** `CQSMCIntegrity` cannot detect history replacement when old and new windows don't overlap (documented in code); deep edits are now only caught on the next new-bar full observe.
* **L-3** Input defaults likely miscalibrated for XAUUSD: `ApproachDistancePoints=20` → $0.20 at 2-digit pricing (and $0.02 at 3-digit).
* **L-4** Day boundary computed as `time % 86400` assumes a whole-hour server offset from UTC.
* **L-5** V170 evaluates a fixed 128-bar tail: on M1 that is 128 minutes — session levels, PDH/PDL, and midnight-anchored AVWAP are truncated or unavailable on low timeframes.

### INFORMATIONAL

* Delta/Auction/Wyckoff are honestly documented tick-volume/heuristic proxies — **no false order-flow claims found** (spec compliance ✓).
* `HVN == POC` by construction in `SvpNodes` (definitional, redundant output).
* Kill-zone window hardcoded 7–10 server hours.
* Version string `1.70-phase1.2` left unchanged by this phase.
* Equal-levels signal registration proceeds even if `Liquidity.Add` fails on capacity — harmless (signal dedups) but inconsistent.

---

## 3. Exact files inspected

All 49 original files, i.e. every file in the repository:

* `Indicators/QSMC_SmcVpEngine.mq5`
* `Include/QSMC/` (33): `QSMC_Types.mqh`, `QSMC_Buffer.mqh`, `QSMC_Math.mqh`, `QSMC_SignalRegistry.mqh`, `QSMC_SvpCore.mqh`, `QSMC_SvpZones.mqh`, `QSMC_SvpLiquidity.mqh`, `QSMC_SvpTemporalOB.mqh`, `QSMC_SvpSession.mqh`, `QSMC_SvpRegime.mqh`, `QSMC_SvpDelta.mqh`, `QSMC_SvpAuction.mqh`, `QSMC_SvpWyckoff.mqh`, `QSMC_SvpSMT.mqh`, `QSMC_SvpTimeCycles.mqh`, `QSMC_SvpNodes.mqh`, `QSMC_SvpMO.mqh`, `QSMC_SvpCtx.mqh`, `QSMC_SvpSmcX.mqh`, `QSMC_SvpConfluence.mqh`, `QSMC_SvpNarrative.mqh`, `QSMC_SvpFund.mqh`, `QSMC_SvpStrong.mqh`, `QSMC_SvpVolumeProfile.mqh`, `QSMC_SvpDecision.mqh`, `QSMC_SvpTree.mqh`, `QSMC_SvpV170.mqh`, `QSMC_SvpChart.mqh`, `QSMC_SvpAOI.mqh`, `QSMC_SvpFast.mqh`, `QSMC_SvpMetrics.mqh`, `QSMC_SvpReplay.mqh`, `QSMC_SymbolProxy.mqh`
* `Scripts/QSMC/` (15): `Test_ATR`, `Test_AdvancedSelfTest`, `Test_AuditIntegrity`, `Test_AuditLiquidity`, `Test_AuditSignalEdges`, `Test_Core`, `Test_DuplicateBar`, `Test_EngineSwingTiming`, `Test_IntegrityCases`, `Test_IntegrityRolling96`, `Test_Liquidity`, `Test_LiquidityLifecycle`, `Test_Replay_Integrity`, `Test_SignalLifecycle`, `Test_Zones_TemporalOB`

---

## 4. Exact files modified & rationale

| File | Change | Why safe |
|---|---|---|
| `Include/QSMC/QSMC_SignalRegistry.mqh` | (1) `Update`: touch = band overlap **and** close at/beyond level in signal direction; touch wins from `DETECTED`/`WATCHING`; `DETECTED` falls back `APPROACHING` (within approach distance) else `WATCHING`. (2) `CompactTerminal()` + reclaim-on-full in `Register`. | Matches the expectations encoded in the repository's own lifecycle tests (proven by reference model, §7). Only *terminal* entries are evicted; ids of survivors and `seq` monotonicity unchanged → replay-stable identities. |
| `Include/QSMC/QSMC_SvpZones.mqh` | (1) `Update` guard `bar.time<` → `bar.time<=available_time` (creation bar can't touch itself). (2) `CompactTerminal()` (evicts `state>=MITIGATED`) + dedup moved **before** the capacity check in `Add`. | No existing test exercises `Update`; `Test_Zones_TemporalOB` dedup expectations preserved. `AOI::Nearest` already skips `>=MITIGATED` zones, so evicted zones are invisible to all current consumers. |
| `Include/QSMC/QSMC_SvpLiquidity.mqh` | `CompactTerminal()` (evicts `state!=ACTIVE`) + reclaim-on-full in `Add`. | `Test_AuditLiquidity`'s "full registry rejects new levels" assertion still holds for all-active books (verified in harness). |
| `Include/QSMC/QSMC_SvpSession.mqh` | Initialize `pdh=-DBL_MAX, pdl=DBL_MAX` after `ZeroMemory`. | Pure correctness fix; `prior_day_ready` flag semantics unchanged. |
| `Indicators/QSMC_SmcVpEngine.mq5` | Move `ArraySetAsSeries(r,false)` **before** `CopyRates`. | Non-regressive under either default flag; makes chronology explicit. |
| `Scripts/QSMC/Test_SignalWatchTouch.mq5` | **New** — stranded-tap, bearish mirror, wick-only pierce. | — |
| `Scripts/QSMC/Test_Zones_Lifecycle.mq5` | **New** — creation-bar guard, touch, mitigate, invalidation priority. | — |
| `Scripts/QSMC/Test_CapacityEviction.mq5` | **New** — all three registries: reject-when-all-active, recover-when-terminal. | — |
| `Scripts/QSMC/Test_SessionLevels.mq5` | **New** — PDH/PDL + Asia/London session levels. | — |
| `tools/audit/qsmc_reference_harness.py` | **New** — executable Python port of the audited MQL5 logic (evidence tool). | — |

No public struct/enum/interface, indicator buffer, or input parameter was changed. No calculation was duplicated or removed. Analysis-only behavior preserved.

---

## 5. Tests added

1. `Test_SignalWatchTouch.mq5` — 6 assertions (bull tap-and-reject to CONFIRMED; bearish mirror; wick-only pierce must not touch).
2. `Test_Zones_Lifecycle.mq5` — 5 assertions (creation-bar immunity, first-later touch, mitigation, invalidation priority, dedup).
3. `Test_CapacityEviction.mq5` — 7 assertions (signal/zone/liquidity: all-active-full rejects, terminal-full recovers).
4. `Test_SessionLevels.mq5` — 5 assertions (PDH, PDL≠0, Asia, London).
5. Reference harness scenarios — 6 scenarios / 37 assertions covering both existing lifecycle tests, the tap probe, zone lifecycle, capacity, and session levels.

## 6. Tests actually executed

| Suite | Executed? | Result |
|---|---|---|
| `tools/audit/qsmc_reference_harness.py` (faithful Python port of the audited logic) | **YES** | **OLD logic: 18 pass / 19 fail** (incl. 10 failures against the repo's own test scripts) · **NEW logic: 37 pass / 0 fail** |
| Static structural validation of all 53 MQL5 files (brace/paren/bracket balance with comment/string stripping, include guards, trailing `#endif`) | **YES** | 53/53 clean |
| Defect-pattern regression greps (old patterns gone, new guards present) | **YES** | 8/8 pass |
| 19 MQL5 test scripts (15 original + 4 new) | **NO — BLOCKED** | Not executed |
| MetaEditor compilation | **NO — BLOCKED** | Not executed |

The harness is *evidence about the logic*, not a substitute for compiling the MQL5 sources. The MQL5 sources were changed to mirror the harness's NEW logic line-for-line, but **no compilation pass is claimed**.

## 7. Compilation results

**BLOCKED.** No MetaEditor/MetaTrader, Wine, or any MQL5 compiler exists in this environment (verified: `metaeditor`, `wine`, `mono` absent; network restricted to GitHub/npm/PyPI — the MetaQuotes toolchain is not obtainable). Required to unblock: a Windows/MetaTrader environment (or CI runner with MetaEditor) to compile `Indicators/QSMC_SmcVpEngine.mq5` and run the 19 scripts in the Strategy Tester / Experts log.

## 8. Remaining defects and limitations

* **H-3** per-tick full-history copy (deferred to performance phase; must be measured before/after — no performance claim made here).
* **H-4** multi-timeframe hierarchy absent · **M-1** dashboard/alerts absent · **M-2** scenario/decision engines absent (and `Decision::Assemble` provably always 0 with current inputs) · **M-3** duplicated PDH/PDL and binning · **M-4** disconnected modules (TemporalOB decay, SMT peer, swing classification) · **M-5** touch at midline, not zone bounds · **M-6** docs/test-harness gaps · **M-7** sentinel side-effect · **L-2…L-5** as listed.
* The reference model can drift from the MQL5 sources; it must be kept in sync or retired once MetaTrader execution is available.

## 9. Recommended next phase (Phase 1.3 — Foundation Completion)

1. ** Unblock compilation**: run MetaEditor over the repo; run all 19 scripts in MetaTrader; archive the actual logs. Fix any compile/test failures found — do not proceed until this is green.
2. **Full-pipeline no-lookahead test**: an `OnCalculate` integration test feeding synthetic bars through the indicator (deterministic replay twice → identical states; every signal's `available_time ≤ first observable bar`).
3. **Wire zone/liquidity bias** into `QSMC_V170::Evaluate` (removes the always-0 decision dead-end) and add a `WATCH`-reason struct (spec §7).
4. Then Priority 2: MTF context (D1/H4/H1/M15/M5 via `CopyRates` on higher TFs, closed-bar only), zone-bound touch references, TemporalOB decay wiring, PDH/PDL de-duplication.

## 10. Final statuses

| Item | Status |
|---|---|
| Repository audit (understanding, mapping, finding) | **PASS** |
| Foundation correctness fixes (C-1, C-2, H-1, H-2, L-1) | **PASS** (statically validated; reference model green) |
| New tests added | **PASS** |
| New tests executed in MetaTrader | **BLOCKED** |
| MQL5 compilation | **BLOCKED** |
| Performance measurement (H-3) | **BLOCKED** (deferred, Priority 4) |
| Spec §4 MTF / §6 scenarios / §8 dashboard | **FAIL** (not yet implemented — scheduled, not hidden) |
| **Phase 0 overall** | **PASS WITH CONDITIONS** |
