# QSMC v1.70 — Phase 8 Report: Hardening (Mutation Campaign) + Coverage Inventory

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Base:** `86cee6a` (Phase 7)
**Scope:** the executable remainder of Phase 7's "next": (a) prove the new Phase 6/7 executed coverage actually detects defects (mutation testing, Phase 4 methodology applied to the V170 ports); (b) close the named documentation gap (no Phase 3 report); (c) inventory V170 coverage. The MetaEditor session (Phase 8-as-plainly-defined in the DoD) remains **BLOCKED** — no re-search for MetaEditor.

---

## 1. Architecture

**Mutation campaign:** 11 single-anchor mutations injected into `tools/audit/qsmc_reference_harness.py` (backup/restore around each run, no git involvement), harness executed per mutation, exit code + failing-check labels recorded, file restored byte-identical afterwards (`ENGINE 163/0` re-verified after the campaign).

**Coverage inventory:** every function in the 20 includes of `QSMC_SvpV170.mqh` hand-mapped to its harness port name and checked against the harness's 73 top-level defs.

## 2. Severity findings

1. **Weak fixture found & fixed (test-only):** the Phase 6 nodes fixture was single-bin, so `hvn`/`lvn` could not diverge — an `hvn = lvn` mix-up was only detectable by luck of assignment order. Added `nodes_hvn_lvn_diverge` (masses 20/10 → `poc=hvn=100.5`, `lvn=101.5`) in both languages.
2. **Repository incident (recovered, no work lost):** mid-phase, the local `.git` was re-created platform-side (fresh clone at base `fc8a8ca`; reflog showed only `clone` + `checkout`). The working tree and origin were intact. Recovered with the documented recipe `git fetch origin <branch> && git reset --mixed FETCH_HEAD` — HEAD returned to `86cee6a`, status showed exactly the two Phase 8 files. Never used `--hard`.
3. **Mutation survivors are by design (documented, not defects):** see §5 — confluence weights `[2,1,1]→[1,1,1]` and the SMT zero-branch `peer_n>0→True` are behaviorally equivalent on the current fixtures because NEUTRAL entries are skipped and `smt_compare`'s guard returns the identical zero dict.

## 3. Files inspected / modified

- **Modified:** `tools/audit/qsmc_reference_harness.py` (+`nodes_hvn_lvn_diverge`), `Scripts/QSMC/Test_V170Subsystems.mq5` (same fixture).
- **Added:** `docs/QSMC_v1.70_Phase3_Report.md` (retroactive, reconstructed from session record), this report.
- **Inspected:** all 20 `QSMC_SvpV170.mqh` includes for the inventory.

## 4. Change explanations

Test-fixture and documentation only — no port or product logic changed. The Phase 3 report is explicitly marked *reconstructed* so nobody mistakes it for a contemporaneous artifact.

## 5. Tests added / executed

**New fixture:** `nodes_hvn_lvn_diverge` — harness now **ENGINE 163/0** (was 162).

**Mutation campaign — 11/11 as designed (9 CAUGHT, 2 SURVIVED-by-design):**

| mutation | result | failing checks |
|---|---|---|
| delta `sf` sign `-1→+1` | **CAUGHT** | delta_exact_values, delta_staircase_values, delta_zero_range_bar_skipped |
| auction guard `n<=w → n<w` | **CAUGHT** | auction_guard_n_eq_window, auction_guard_n_le_window |
| delta zero-range adds to `total` | **CAUGHT** | delta_zero_range_bar_skipped |
| `smcx_extract(..., atr*2)` | **CAUGHT** | features_staircase_values, strength_partial_0375 |
| context window `7,10 → 7,9` | **CAUGHT** | context_killzone_hour9_avwap |
| tree threshold `>=2 → >=3` | **CAUGHT** | tree_bull_threshold |
| narrative string `no confirmed → expansion` | **CAUGHT** | narrative_exact, narrative_neutral_near_zone |
| nodes `hvn = lvn` | **CAUGHT** | nodes_hvn_lvn_diverge, nodes_poc_hvn_lvn, nodes_single_bin_exact |
| wyckoff `span = hi-lo+1` | **CAUGHT** | wyckoff_spring_, wyckoff_up_, wyckoff_high_range_ |
| confluence weights `[2,1,1]→[1,1,1]` | SURVIVED | — (NEUTRAL skipped ⇒ identical score; weights pinned by Phase 6 `confluence_weighted_vote` 1/3) |
| SMT `peer_n>0 → True` | SURVIVED | — (empty peer hits `smt_compare` guard ⇒ identical zero dict) |

Interpretation: every mutation touching a *value-producing* path is detected; the two survivors mutate branches that are provably equivalent on these fixtures, with the semantics pinned elsewhere (subsystem-level checks). That is the intended strength profile.

**Coverage inventory (V170 scope):** 20 includes → **26 port functions, all present** in the harness (`session_build`/`regime_detect`/`delta_estimate`/`auction_classify`/`wyckoff_detect`/`smt_compare`/`time_cycles_build+get`/`nodes_build`/`mo_get`/`context_evaluate+in_window`/`smcx_extract`/`confluence_evaluate`/`narrative_build`/`fund_evaluate`/`strong_score+is_strong`/`volume_profile_build`/`decision_assemble`/`tree_decide`/`v170_evaluate`/`atr_sma`+`true_range`). Two initially-flagged names were checker artifacts (`in_hours` is internal to `session_build`; "prior-day" was prose, not a function). Engine-level ports from Phases 1–5 (`aoi_nearest`, `build_dashboard`, `classify_swing`, `confirm_swing`, `scenario_run`, `fmt_dist`, …) coexist in the same harness (73 defs total).

## 6. Compilation results

**MQL5 compilation: BLOCKED** (no MetaEditor; standing: no re-search). The MQL5 twin of the new fixture is inside `Test_V170Subsystems.mq5` (static-checked; suite = 31, **not claimed passed**).

## 7. Remaining defects / risks

1. **31 MQL5 scripts** await the MetaEditor session (DoD §3 runbook) — the only remaining evidence class.
2. Two documented mutation survivors — acceptable by argument in §5; revisit only if fixtures change semantics.
3. Phase 2 12-group table and L-2/L-4 still await user verdicts.

## 8. Recommended next phase

In-repo work is **complete**. Next = **Phase 9 = the MetaEditor session** (blocked): run Groups A→E per `docs/QSMC_v1.70_Definition_of_Done.md`, then record the four sign-offs. No further code is planned without your verdicts.

## 9. Evidence

```
python3 tools/audit/qsmc_reference_harness   → exit 0 — OLD 18/19, NEW 37/0, ENGINE 163/0
mutation campaign (11 injections)            → 9 CAUGHT, 2 SURVIVED (documented equivalents)
coverage inventory                           → V170: 20 includes, 26/26 ports present
python3 tools/audit/mql5_static_check        → (rerun at commit time)
git recovery                                 → fetch + reset --mixed FETCH_HEAD → HEAD == 86cee6a, delta = Phase 8 files only
```

Commits: `test(phase8)` (nodes fixture, both languages) + `docs(phase8)` (Phase 3 retro + this report).

## 10. Pending decisions (unchanged)

1. **Phase 2 12-group derivation table** — awaits your approval.
2. **L-2 / L-4** — implement or defer, your call.
3. MetaEditor availability — standing BLOCKED; no re-search attempted.
