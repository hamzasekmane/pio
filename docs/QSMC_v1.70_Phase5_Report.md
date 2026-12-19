# QSMC v1.70 — Phase 5 Report: SMT Peer Divergence + Prior-Day (M-7) Executed Coverage

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Base:** `1aba14a` (Phase 4)
**Scope:** the two gaps the Phase 3/4 reports flagged as executable without MetaEditor — spec §8 SMT peer-divergence was "lightly specified, no scenario test", and the Phase 3 M-7/PriorDay fix had no *executed* pin (only the unrun `Test_SessionLevels` happy path).

---

## 1. Architecture

- **Python port** `smt_compare(primary, peer, lookback)` in `tools/audit/qsmc_reference_harness.py` — line-for-line mirror of `QSMC_SMT::Compare` (time-align by exact timestamp, close-to-close returns, opposite signs = divergence, every guard → `available=False`).
- **Scenario `scen_smt_divergence`** (11 checks): bullish + bearish divergence with exact-change oracles computed independently in the test, event_time contract, and all five unavailability guards (no peer, timestamp mismatch, peer shorter than lookback, primary ≤ lookback, zero anchor close).
- **Scenario `scen_prior_day_m7`** (6 checks): two-phase engine run over a crafted day-1/day-2 pair —
  - Phase A (day 1 only): engine `pdh/pdl == 0.0` (**no sentinels written** — the M-7 contract), no PDH/PDL signals, `session_build` → `prior_day_ready=False` with its documented ±inf Build sentinels.
  - Phase B (day 2 + one sweep): engine PDH/PDL equals an **independently computed** oracle (`max/min` over day-1 bars), the sweep (high 103 > 102, close 101 < 102) registers exactly one **BEAR `DETECT_PDH`** signal, liquidity bias ends BEAR, session flag flips True with oracle PDH.
- **MQL5 twins (BLOCKED, mirror-verified):** `Scripts/QSMC/Test_SMT.mq5` (29-script suite) and `Scripts/QSMC/Test_PriorDay.mq5`, including direct `QSMC_Session::PriorDay` units proving failed scans leave out-params untouched (`n<2` and no-prior-day cases).

## 2. Severity findings

Two craft-level findings during development (both fixed, no product defect):

1. **SMT "time mismatch" craft error:** shifting the peer by +300 s still overlaps the window and legitimately aligns at another index — a same-length shift is *not* a mismatch. The guard test now shifts a full day (`+86400`), which genuinely cannot align. Worth remembering: `Compare` aligns by *timestamp presence*, not by index.
2. **PDH-signal dedup collision (real engine semantics, correctly mirrored):** with the day-1 spike high (102) confirming as a swing, the liquidity level *is* the PDH — the registry's stable-identity dedup `(event_time, direction, level, available_time)` keeps the first writer (sweep-rejection) and the later `DETECT_PDH` registration returns the same id. Both MQL5 and Python behave identically (by design: same time+direction+level = same trade idea). The fixture now puts a second bar at the max so no swing can confirm at 102, letting the `DETECT_PDH` path execute for real. Documented so no future test "fixes" the engine instead of the fixture.

No new product defects: the ports and the MQL5 originals agree on every checked path.

## 3. Files inspected / modified

- **Modified:** `tools/audit/qsmc_reference_harness.py` (smt port + 2 scenarios + registrations).
- **Added:** `Scripts/QSMC/Test_SMT.mq5`, `Scripts/QSMC/Test_PriorDay.mq5`.
- **Inspected:** `Include/QSMC/QSMC_SvpSMT.mqh` (full), `QSMC_Session::Build`/`PriorDay`, engine PDH/PDL block (both languages), `Test_SessionLevels.mq5` (prior-day happy path already pinned there; this phase adds the failure contract + signal path).

## 4. Change explanations

Product (`.mqh`/indicator) untouched — pure test/port additions. The harness gained `smt_compare` as a faithful port; scenario fixtures encode the two findings above verbatim (comments in both languages).

## 5. Tests added / executed

```
HARNESS exit 0 — OLD 18/19 · NEW 37/0 · ENGINE 97/0   (was 80 → +11 SMT, +6 prior-day)
  SMT:  available_aligned, bullish, bearish, primary/peer_change exact,
        event_time, 5× unavailability guards ............. 11/11 PASS
  M-7:  phaseA keeps 0.0 + no signals + session flag False,
        phaseB oracle PDH/PDL + BEAR DETECT_PDH + session True .... 6/6 PASS
STATIC semantic: 67 files · 219 defs · 864 call sites · 0 fails
BRACKET static : 67 files · 0 problems
MQL5 suite     : 29 scripts — BLOCKED, not executed, not claimed passed
```

## 6. Compilation results

**MQL5 compilation: BLOCKED** (no MetaEditor; standing instruction: no re-search). `Test_SMT.mq5` and `Test_PriorDay.mq5` are static-checked (arity/fields/namespaces/includes all green) and mirror values come from the executed Python scenarios — **they are not claimed as passed tests.**

## 7. Remaining defects / risks

1. All 29 MQL5 scripts still await a real MetaEditor run (Phase 4 report's list stands; add these two).
2. SMT peer wiring in the indicator (`PeerSymbol`) is static-checked but has no MQL5 execution; the Python port covers `Compare` only, not the indicator's `CopyRates` window.
3. The PDH-vs-liquidity-level dedup interaction (§2.2) is now understood and documented — if spec ever demands *two* signals for the same (time, direction, level), that is a registry-identity change, not a fixture change.
4. L-2 / L-4 limitations and the pending Phase 2 12-group user verdict are unchanged.

## 8. Recommended next phase

**Phase 6 = remaining spec-§8 V170 subsystem coverage** (auction/Wyckoff/delta/time-cycles/nodes/MO/context are MQL5-only today — port the pure-logic ones to the harness the way SMT was ported, scenario by scenario), **or** stop for the user's verdict on the Phase 2 12-group table (Render-only rework if corrected) and the eventual MetaEditor run. The semantic checker should keep gating every batch: `python3 tools/audit/mql5_static_check.py`.

## 9. Evidence

```
python3 tools/audit/qsmc_reference_harness   → exit 0 — OLD 18/19, NEW 37/0, ENGINE 97/0
python3 tools/audit/mql5_static_check        → 67 files, 864 calls, 0 fails
bracket static                               → 67 files, 0 problems
```

Commits: `test(phase5)` (port + scenarios + 2 MQL5 tests) + `docs(phase5)` (this report).
