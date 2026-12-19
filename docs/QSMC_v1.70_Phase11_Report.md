# QSMC v1.70 — Phase 11 Report: Mutation Campaign #2 (Phase 9/10 paths) + Mirror Audit

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Base:** `0eda992` (Phase 10)
**Scope:** extend the Phase 8 mutation methodology to everything added in Phases 9–10 (`Integrity` L-2 branch, `DayStart`/`server_hour`, `BinIndex`), plus a re-read of the new MQL5 twins.

---

## 1. Architecture

**Mutation campaign #2:** 11 single-anchor injections into the harness (backup/restore, no git), executed per mutation, exit code + failing-check labels recorded, file restored byte-identically.

**Fixture hardening (from campaign findings):**
- L-4 fixture gained a **day1 10:00 bar (high 113)** — `pdh=113` now *requires* first-half and second-half bars of the same server day to group; expected values updated (`pdh 113`, `pdl 98`), MQL5 twin moved to the 5-bar fixture with shifted indices.
- New `nodes_clamp_at_high` (flat top bar, typ == hi → bin `bins` pre-clamp; without the clamp: Python IndexError / MQL5 silent out-of-bounds) in both languages.

## 2. Severity findings

1. **MQL5 mirror field-order bug (fixed):** the Phase 8 addition `db2` called `Bar_(b, o, h, l, c, tv)` with `(h, l, c, o)` values → `high < low`, wrong typical price — the twin would print **FAIL** if ever executed. Corrected to `Bar_(100,101,99,100,…)` form. (All other twins re-audited: order-consistent.)
2. **Coverage gap found by mutation (fixed):** `day_start` 12-hour mutation **survived** the first campaign run — every fixture either aligns exactly to midnight or sits within the first 12 server hours, so no assertion pinned same-day grouping across midday. The morning-bar fixture now catches it (retest: `pdh_pdl_server_boundary` FAILS under mutation).
3. **Lucky pass (fixed):** after extending the L-4 fixture, `mo_get`/`context_evaluate` were still called with `n=4`; `context` passed only because the two-bar average coincidentally equals `317/3` (`(320+314)/2 = 317`). Both calls corrected to `n=5`.

## 3. Files inspected / modified

- **Modified:** `tools/audit/qsmc_reference_harness.py` (L-4 fixture, `nodes_clamp_at_high`, `n=5` fixes), `Scripts/QSMC/Test_V170Subsystems.mq5` (db2 fix + clamp mirror), `Scripts/QSMC/Test_DayBoundary.mq5` (5-bar fixture).
- **Inspected:** all Phase 6–10 `Bar_` call sites for field order (only `db2` wrong).

## 4. Change explanations

Test-fixture and mirror corrections only — no port or product logic changed. Fixture strengthening was driven by mutation evidence, not guesswork: each added bar exists because a specific mutation survived without it.

## 5. Tests added / executed

```
HARNESS exit 0 — OLD 18/19 · NEW 37/0 · ENGINE 179/0   (was 178 → +1 clamp check)
STATIC semantic : 70 files · 228 defs · 1067 call sites · 0 fails
BRACKET static : 70 files · 0 problems
MQL5 suite     : 32 scripts — BLOCKED, not executed, not claimed passed
```

**Mutation campaign #2 — 11/11 as designed (9 CAUGHT, 2 SURVIVED-by-design):**

| mutation | result | failing checks |
|---|---|---|
| L-2 grid check disabled | **CAUGHT** | l2_nonoverlap_grid_break |
| L-2 window-gap loop dead | **CAUGHT** | l2_unseen_window_hole |
| Integrity hash → constant | **CAUGHT** | old_edit_detected |
| `day_start` 24h → 12h | **CAUGHT** *(after fixture fix)* | pdh_pdl_server_boundary |
| `server_hour` 60 → 30 min | **CAUGHT** | context_* (4 checks) |
| `bin_index` floor → ceil | **CAUGHT** | nodes_poc_hvn_lvn, profile_valid_same_poc |
| `bin_index` clamp removed | **CAUGHT** | nodes_clamp_at_high |
| rewind check disabled | **CAUGHT** | rewind_detected |
| gap heuristic never fires | **CAUGHT** | l2_unseen_window_hole, missing_intraday_detected |
| `bin_index` hi≤lo guard | SURVIVED | — (unreachable: both callers guard first — documented) |
| Integrity capacity 96 → 128 | SURVIVED | — (python scenarios don't pin capacity; MQL5 `Test_IntegrityRolling96` pins it in MQL5) |

## 6. Compilation results

**MQL5 compilation: BLOCKED** (no MetaEditor; standing: no re-search). The two corrected twins are static-checked (1067-call sweep, brackets 0) — **not claimed passed**.

## 7. Remaining defects / risks

1. **L-3** open advisory (domain decision — asked of the user this phase).
2. **32-script MetaEditor session** BLOCKED (user decision: wait).
3. Two designed mutation survivors documented above (no action required).

## 8. Recommended next phase

**Phase 12 = the MetaEditor session** when a toolchain exists; L-3 pending the user's answer. No other in-repo work identified.

## 9. Evidence

```
python3 tools/audit/qsmc_reference_harness   → exit 0 — OLD 18/19, NEW 37/0, ENGINE 179/0
python3 tools/audit/mql5_static_check        → 70 files, 1067 calls, 0 fails
mutation campaign #2 (11 injections)         → 9 CAUGHT, 2 designed survivors; day_start retest CAUGHT
```

Commits: `test(phase11)` (fixture/mirror corrections) + `docs(phase11)` (this report, DoD refresh).

## 10. Pending decisions

1. **L-3 input default calibration** — asked this phase (README "Open advisories").
2. MetaEditor session — **wait** for toolchain (unchanged).

---

## Addendum — L-3 verdict (2026-12-19)

**Keep `ApproachDistancePoints=20` as-is** (user decision, option "keep").
Recorded in README advisories, DoD §6.4, and the audit closure matrix
(L-3 → CLOSED, decision: keep). No code change. With this verdict **every
tracked decision is closed**; the only remaining item is the blocked
32-script MetaEditor session (user decision: wait for toolchain).
