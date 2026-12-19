# QSMC v1.70 — Phase 7 Report: V170 Composite End-to-End + Acceptance Wrap-Up

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Base:** `b1f4925` (Phase 6)
**Scope:** Phase 6's recommended Phase 7 — (a) port `QSMC_V170::Evaluate` (the composite wiring itself) so the *assembly line* is executed evidence, not just its subsystems; (b) close the project with a Definition of Done / MetaEditor runbook.

---

## 1. Architecture

**`v170_evaluate(r, peer, atr_period, structure_bias, zone_bias, liquidity_bias)`** — faithful port of `QSMC_V170::Evaluate`:

- guard `n < max(atr_period+2, 20)` → `{"valid": False}` (MQL5 false path, zero fields);
- `atr_sma(r, n−atr_period, atr_period)` — verified against `QSMC_Math::ATR_SMA` (start-index semantics, divide by `period`);
- wiring calls in MQL5 order: `session_build(r, True)` · `regime_detect(8,32,0.65,1.35)` · `auction_classify(n,20,2.0)` · `wyckoff_detect(n,40,atr*0.1)` · `delta_estimate(n−20,20)` · SMT `compare(...,5)` **or zeroed else-branch** · `time_cycles_build` · `nodes_build(n,32)` · `volume_profile_build(n,32,0.70)` · **`decision_assemble`** (new port) · `mo_get` · `context_evaluate(day_start,7,10)` · `smcx_extract(atr)` · `confluence_evaluate([structure,zone,liquidity],[2,1,1])` · `tree_decide(..., regime==3)` · `strong_score(|return_atr|,0,True)` · `narrative_build(...)`;
- **argument-order trap mirrored carefully:** `Assemble(structure, liquidity, zones, htf)` puts *liquidity before zones*, while the confluence array is `[structure, zone, liquidity]` — both orders exist in the MQL5 source and are reproduced exactly.

`QSMC_Decision::Assemble` was the one composite dependency not yet ported (score = `2*structure + liquidity + zones + htf`, ≥3 → +1, ≤−3 → −1, else 0).

**Verification anchors read this phase:** `QSMC_SvpV170.mqh`, `QSMC_SvpDecision.mqh`, `QSMC_SvpRegime.mqh`, `QSMC_SvpCtx.mqh`, `QSMC_SvpSmcX.mqh`, `QSMC_SvpSession.mqh`, `QSMC_Math.mqh` (ATR_SMA) — confirming the pre-existing harness `regime_detect`/`atr_sma` were already faithful to *these* sources (they use high−low ranges and start-index ATR; the TrueRange/count_slow regime variant is an indicator-side function, not V170's).

## 2. Severity findings

1. **No port defects found this phase.** Every mismatch during bring-up was a **wrong hand-expectation of mine**, corrected against source (all three documented here because they are exactly the contracts a refactor could silently break):
   - `smcx return_atr` is a **single-bar** close-to-close return (`(c[n−1]−c[n−2])/atr`), not a 50-bar move — fixture value 0.5, not 6.5;
   - `range_percentile` = share of prior ranges **≤ current** (all-equal ranges → **1.0**, not 0.0);
   - composite `strength` follows from the above: `0.75·(0.5/3) + 0.25 = 0.375`.
2. Minor API friction (harness-side only): `auction_classify` returns a dict, `Bar` kwarg is `tick_volume` — both fixed at the call sites.

## 3. Files inspected / modified

- **Inspected:** `QSMC_SvpV170/Decision/Regime/Ctx/SmcX/Session.mqh`, `QSMC_Math.mqh`, harness `regime_detect`/`atr_sma`/`session_build`/`smcx_extract`/`confluence_evaluate`/`delta_estimate`/`nodes_build`.
- **Modified:** `tools/audit/qsmc_reference_harness.py` (+`decision_assemble`, +`v170_evaluate`, +`scen_v170_composite`, registration).
- **Added:** `Scripts/QSMC/Test_V170Evaluate.mq5` (21-check mirror; suite → 31).
- **Added:** `docs/QSMC_v1.70_Definition_of_Done.md` (acceptance runbook).

## 4. Change explanations

No production `.mqh`/indicator change — ports and docs only. `v170_evaluate` intentionally returns bare `{"valid": False}` (MQL5 `ZeroMemory`-then-false semantics: callers must not read fields). The scenario's staircase fixture (20 bars, hours 8–9, one day) was designed so every assertion is hand-derivable: ATR = 2.0 exactly, session london 99/120, `poc = 99 + 1.5·21/32 = 99.984375`, avwap = `329/3`, decision `2+0+1+0=3 → +1`.

## 5. Tests added / executed

```
HARNESS exit 0 — OLD 18/19 · NEW 37/0 · ENGINE 162/0   (was 141 → +21)
  scen_v170_composite 21/21 PASS:
    guard/valid · sessions×2 · regime · auction · wyckoff · delta ·
    smt×2 · hours · nodes · profile · decision · midnight · context ·
    features · confluence · tree · strength · narrative
STATIC semantic : 69 files · 224 defs · 1015 call sites · 0 fails
BRACKET static : 69 files · 0 problems
MQL5 suite     : 31 scripts — BLOCKED, not executed, not claimed passed
```

## 6. Compilation results

**MQL5 compilation: BLOCKED** (no MetaEditor; standing instruction: no re-search). `Test_V170Evaluate.mq5` passes the 1015-call arity sweep; its values are executed in Python — **not claimed as passed MQL5 tests**.

## 7. Remaining defects / risks

1. All **31** MQL5 scripts await one real MetaEditor session (ordered runbook: `docs/QSMC_v1.70_Definition_of_Done.md` §3).
2. Phase 3 has no report file (reported in-session only) — the only documentation gap; work itself is committed.
3. Preserved quirks (Delta double-count, `hvn==poc`, single-bar return, kill-zone hour source) are listed in the DoD §5 for explicit sign-off.
4. L-2 / L-4 and the Phase 2 12-group verdict unchanged.

## 8. Recommended next phase

**Phase 8 = the MetaEditor session itself** (blocked until a toolchain exists): run Groups A→E per the DoD runbook, triage any FAIL against the harness oracle, then record the four sign-offs (31/31 PASS, three automated greens, Phase 2 table verdict, quirks acknowledgment). Nothing else is pending in-repo.

## 9. Evidence

```
python3 tools/audit/qsmc_reference_harness   → exit 0 — OLD 18/19, NEW 37/0, ENGINE 162/0
python3 tools/audit/mql5_static_check        → 69 files, 1015 calls, 0 fails
bracket static                               → 69 files, 0 problems
MQL5 suite                                   → 31 scripts (BLOCKED)
```

Commits: `test(phase7)` (composite port + scenario + MQL5 twin) + `docs(phase7)` (runbook + this report).

## 10. Pending decisions (unchanged, restated for sign-off)

1. **Phase 2 12-group derivation table** — awaits your approval (Render-only rework).
2. **L-2 / L-4** — implement or defer, your call.
3. MetaEditor availability — standing BLOCKED; no re-search attempted.
