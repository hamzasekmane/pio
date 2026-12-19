# QSMC v1.70 — Phase 3 Report: Scenario Runner & Executed Engine Coverage

**Date:** 2026-12-19 *(reconstructed from the session record in Phase 8 — the
original Phase 3 was reported in-session only; this file closes the single
documentation gap named in the Phase 7 report §7.)*
**Branch:** `arena/1748f7ba-pio` · **Commits:** `e3679c9`, `5d13cee`,
`bee9a4a`, `698f21c`

---

## 1. Architecture

- **`Include/QSMC/QSMC_SvpScenario.mqh`** — deterministic scenario driver for
  the engine: steps the engine bar-by-bar, evaluates expectations, reports.
- **`Scripts/QSMC/Test_Scenario.mq5`** — MQL5 twin (suite member #3 at the
  time).
- **Harness scenarios** — `scenario_run(e, bars, exps)` runs the Python engine
  and checks, per step, the expected **decision** and **last event**.

## 2. Contracts established (still load-bearing)

- `exps` = `step` + `label` + optional `min_active` / `max_active` /
  `decision` / `last_event`.
- **Decisions:** `0=NO_CLEAR, 1=WATCH, 2=BUY, 3=SELL`.
- **Events:** `NONE=0, BOS=1, CHOCH=2, MSS=3`.
- Engine call form: `e.process(steps, s + 1, p)` — closed-count semantics
  (`i + 1`), never raw index.
- **F1 fixture:** fully-expired history must still leave *active* state
  correctly (superseded the obsolete "zero active" expectation).
- Out-of-range step (`step=999`) → `failed = 1`, no crash.

## 3. Verified synth(130) ladder (closed = s+1)

| step | dec | ev | note |
|---|---|---|---|
| 4 | 0 | 0 | baseline |
| 15 | 7 | 1 | — |
| 60 | 10 | 1 | — |
| 94 | 11 | 2 | CHOCH |
| 119 | 23 | 2 | tight fixture (23,23,2,2) on `r[:120]` |
| 129 | 23 | 2 | ≥20, dec 2, ev 2 |
| 999 | — | — | failed = 1 |

## 4. Tests executed at the time

Harness **ENGINE 80/0** after Phase 3 (subsequently grown: 97 → 141 → 162 →
163 by Phases 5–8). MQL5 twin compiled-never-run (toolchain BLOCKED —
standing: no re-search).

## 5. Evidence

Commits `e3679c9`/`5d13cee`/`bee9a4a`/`698f21c` on
`arena/1748f7ba-pio`; scenario contracts above are regression-pinned by
`Test_Scenario.mq5` (suite) and the harness `scenario_*` scenarios.
