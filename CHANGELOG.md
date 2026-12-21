## System runtime review — flat-candle publication blocker

- Reproduce a concrete `BLOCKED [V170_EVALUATE]` path: valid flat decimal OHLC
  can round outside its singleton price interval in TypicalPrice and poison
  Nodes/Profile, preventing snapshot/dashboard/chart publication.
- Return the exact validated price for zero-range OHLC; retain all nonflat
  arithmetic and invalid-data rejection. No Engine, decision, scoring, Inputs,
  indicator, or dashboard policy changes.
- Add six host tests: exact flat-price arithmetic, profile/context/whole-shell
  recovery, seeded market shapes, independent causal timeframe feeds, optional
  peer recovery and a synthetic MQL5 script counterpart (host-executed only).
- Native compilation/attach remains unverified; the user's actual BLOCKED stage
  has not been supplied. See `docs/QSMC_SYSTEM_RUNTIME_REVIEW.md` for scope,
  red/green evidence, cumulative verification and remaining gates.

## Chart display correction — native attach verification pending

- Fix silent blank-chart handling: checked initialization, immediate operational
  status panel, explicit non-signal buffer setup and visible pipeline rejection
  stages, without replacing the existing dashboard or changing analysis policy.
- Propagate chart create/move/property failures and retry failed presentation on
  the same closed bar; isolate diagnostic/analytical cleanup ownership.
- Preserve all 14 Inputs/defaults, sole Engine decision authority, frozen policy
  and all 41 existing test modules. Add 11 focused host lifecycle/fault tests;
  cumulative result 206 host tests and 179 reference checks pass.
- Previous revision's native 0 errors / 0 warnings is user-reported. This patch
  has NOT been compiled/attached in MT5 here; the user's exact runtime stop still
  needs actual status/Experts evidence. See `docs/QSMC_CHART_DISPLAY_ROOT_CAUSE.md`.

## Post-merge native compilation correction

- Resolve the five reported Registry compiler errors by renaming the reserved
  local `input` identifier; preserve identical wrapper behavior.
- Make the guarded chart end-time conversion to datetime explicit to address
  the reported warning. No change to extension/overflow policy.
- Add focused source/host regressions and a targeted static reserved-keyword
  guard. Native recompilation after the correction remains UNVERIFIED; see
  `docs/QSMC_NATIVE_COMPILE_FEEDBACK.md` for evidence and recompile instructions.

# Engineering continuation — 2026-12-20 · 1.80 RC, NOT production-ready

- Reconstructed a new real content baseline while preserving all surviving work
  and recording unresolved historical commit identities.
- Added mirrored local trigger retreat/retraction/reconfirmation, with stable
  identity, terminal priority and zero additional trigger scoring.
- Added causal normalized acceleration, pressure run, wick and efficiency facts;
  validated them through V170 and the shared analysis snapshot.
- Added independent per-side reference selection and coherent evidence/liquidity/
  tick-volume explanations without changing frozen final policy.
- Bounded live Dashboard output; staged the legacy diagnostic zone-copy helper
  and propagated its allocation failure instead of risking an unchecked write.
- Repaired native fixture rate fields, array signatures/arguments and explicit
  volume/spread initialization without weakening their analytical assertions.
- Added contemporaneous research export, purged chronological reaction labels,
  spread/contact/invalidation handling, descriptive uncertainty and regressions.
- Added source/API inventory, installation/runbook and performance/limitations.
- Native compilation/runtime and real-data usefulness remain UNVERIFIED. This is
  not a complete-product or production-ready release; see final release report.

---

# Changelog

## Unreleased — v1.80 audit and development mission

**Implementation in progress; NOT a v1.80 release. Production version remains v1.70.**

### Direct-API safety continuation (incomplete, native UNVERIFIED)
- Registry pre-mutation validation, stable identities, same-time repaired retries and whole-update arithmetic preflight.
- Percentile prefix/parameter/nonfinite checks and finite-extreme interpolation; unchanged read-only source and legacy0 failure return.
- Zone/liquidity duplicate/stale/raw guards; structure/FVG/OB direct validation; diagnostic rate-prefix validation before output mutation/indexing.
- Latest local suite78 passes;43 native scripts remain UNVERIFIED. Finite-derived/auxiliary/helper/aggregate transactions are still open: see `docs/QSMC_v1.80_Direct_API_Safety.md`. No Phase2 completion, authority/scoring/input-default change or dashboard redesign.

### Phase 2 implementation (source-bridge tested, native UNVERIFIED)

- User approved policy A: existing Engine.Decide/Assemble sole final authority; diagnostic Tree never promoted; confirmed triggers explicitly unscored.
- Locked54 legal vectors,24 disagreement vectors and405 full Engine outcome/bias/score cases before production edits.
- Fixed reversed liquidity-compaction retention with three actual-source red/green regressions and a native counterpart (not run).
- Introduced staged `SAnalysisSnapshot`, one final decision publication, and snapshot-only live dashboard/chart/narrative consumers; registry consumes the same evaluation's input stage.
- Added native policy/snapshot smoke scripts (not run). Existing input names/defaults and Engine policy preserved.
- Fixed closed-timestamp gating for constant-size history windows and full-recalculation rebuilds, with actual-shell host-mock red/green evidence.
- Added initialization/public-API parameter/index safety and widened expiry arithmetic; legacy input declarations/defaults preserved.
- The chart still clears/recreates; panels/DPI, ATR upgrade, journal/calibration and the full v1.80 release are not complete.

### Correctness continuation

- Context is acquired as-of the chart cutoff; incomplete MTF/peer input retries on later calculation events with one-second backoff, without replaying registry transitions or stale alerts.
- Live/aggregate boundaries validate closed history before mutation/publication. Failed/short/zero-ATR context clears stale fields; direct legacy API safety audit remains incomplete.
- Trigger and invalidation distances are separate, ID-bound snapshot references from the same closed price; active registry trigger distance no longer freezes after confirmation.
- Static checker recognizes SAnalysisSnapshot with positive/negative regressions; other known checker limitations remain.
- Earlier checkpoint local suite44 passes; native compilation, all41 native scripts, visual chart behavior and performance remain UNVERIFIED. See the correctness checkpoint for exact blockers; Phase2 is not complete.

### Added (Phase 1 audit only)

- Reproducible current-source audit: `python3 tools/audit/review_v180.py`.
- `docs/QSMC_v1.80_Review.md` and `tools/audit/review.json` with source/command/model/scalar-adapter evidence, D1–D9 findings, test inventory and explicit native limitations.
- `docs/QSMC_v1.80_Architecture.md`: parsed baseline graph/state ownership and separately labeled proposed snapshot boundary.
- `docs/QSMC_v1.80_Definition_of_Done.md`: open regression, native, visual, performance and release gates.

### Status / not implemented

- Verdict: **WORKS WITH DEFECTS**. Existing harness/checker passing does not prove source/native equivalence.
- Phase 1 left production untouched; Phase 2 changes are listed above. All14 existing input names/defaults preserved.
- S1 migration decision resolved by user: A, preserve Engine/Assemble.
- Native compile/test/visual/cleanup and real-symbol timing results remain **UNVERIFIED**; no MetaTrader toolchain was found in this environment.
- Canonical snapshot boundary is implemented in Phase 2; no incremental renderer, panel dashboard, ATR-mode upgrade, new lifecycle semantics, journal, calibration, preset or version bump is claimed.

## Historical v1.70

Earlier implementation and independent review records remain in `docs/` and `tools/audit/tree_review.json`. Treat their phase-completion statements as historical, not as current release acceptance. This changelog does not reconstruct unverified release dates or invent tags.
