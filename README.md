# QSMC v1.70 — Smart Money Concepts / Volume Profile (analysis-only)

Deterministic, analysis-only MQL5 indicator + module library: liquidity
levels (equal highs/lows, PDH/PDL), structure breaks (BOS/CHoCH/MSS),
FVG/OB zones with temporal decay, sweep detection, and the V170 context
stack (sessions, regime, auction, Wyckoff, delta proxy, SMT divergence,
time cycles, nodes/volume profile, confluence → tree decision → narrative).
**No `OnTick`, no `OrderSend`, no position management anywhere** — outputs
are chart/dashboard signals only.

## Layout

| Path | Contents |
|---|---|
| `Include/QSMC/` | All logic (`QSMC_Svp*.mqh`, engine, registry, dashboard) |
| `Indicators/QSMC_SmcVpEngine.mq5` | Single chart-window entry point |
| `Scripts/QSMC/` | 32 print-based MQL5 test scripts (`PASS`/`FAIL` lines) |
| `tools/audit/` | Executable evidence: reference harness + semantic checker |
| `docs/` | Phase reports 0–10, Completion Report, Definition of Done, audit closure matrix |

## Evidence (run these; they are the machine-checked half of "done")

```bash
python3 tools/audit/qsmc_reference_harness.py   # exit 0 — OLD 18/19, NEW 37/0, ENGINE 178/0
python3 tools/audit/mql5_static_check.py        # 70 files, 228 defs, 1063 calls, 0 fails
```

The Python harness is a faithful port of the MQL5 logic and is the oracle
for expected values; the static checker signature-checks every call site.

## MQL5 tests — BLOCKED (standing)

No MetaEditor/`metaeditor64` exists in this environment (checked three
times across phases; **not re-searched**). All 32 scripts are
static-checked and mirror-verified against executed Python scenarios —
**none is claimed as passed**. When a toolchain is available, run them in
the order given by `docs/QSMC_v1.70_Definition_of_Done.md` §3 (Groups A→E).

## Status & reports

- `docs/QSMC_v1.70_Definition_of_Done.md` — live status, runbook, sign-offs
- `docs/QSMC_v1.70_Audit_Closure.md` — every Phase 0 / E-series finding with status + evidence
- `docs/QSMC_v1.70_Phase0..Phase10_Report.md` — per-phase history
- `docs/QSMC_v1.70_Completion_Report.md` — the "collect it" pass (E1–E6, all fixed)

User verdicts recorded 2026-12-19: Phase 2 derivation table **approved**;
L-2/L-4 **implemented** (Phase 9); MetaEditor session **waits** for a
toolchain.

## Open advisories (deliberately not touched)

- **L-3** — `ApproachDistancePoints=20` default may be miscalibrated for
  XAUUSD at 2/3-digit pricing (Phase 0). **Decision (2026-12-19): keep the
  default as-is** — recorded as a standing advisory; no behavior change.
- **H-3 measurement** — the per-tick copy is gated (skip when no new closed
  bar), but before/after timing must be measured inside MetaTrader
  (toolchain-blocked).
- **L-2 residual** — a fully grid-aligned forward history replacement is
  observationally equivalent to legitimate advancement (Phase 9, documented
  in `QSMC_Buffer.mqh`).
