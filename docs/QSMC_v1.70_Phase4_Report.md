# QSMC v1.70 — Phase 4 Report: Static Semantic Validation (MetaEditor substitute)

**Date:** 2026-12-19 · **Branch:** `arena/1748f7ba-pio` · **Base:** `698f21c` (Phase 3)
**Why this phase:** the Completion Report recommended "Phase 4 = MetaEditor validation"; the MQL5 toolchain remains **BLOCKED** (three prior checks, not re-searched per standing instruction). This phase delivers the strongest available substitute: a semantic checker for the exact bug classes that bracket-balance cannot see and that have actually bitten this project (wrong argument counts, wrong struct fields, undefined namespaced symbols).

---

## 1. Architecture

New tool: **`tools/audit/mql5_static_check.py`** (pure stdlib Python, runs over all `.mqh`/`.mq5`).

```
strip comments/strings
   ├─ definition tables: functions (min..max arity, incl. defaults),
   │    namespace-scoped defs, struct/class fields, include guards, includes
   └─ usage sites
        ├─ 1. arity: every resolvable call must fit some definition
        │        (same-file definition wins; else global; else ambiguous→skip)
        ├─ 2. namespaced calls: QSMC_X::Y must exist inside namespace X
        ├─ 3. field chains: var.field resolved via NEAREST preceding
        │        declaration against struct/class/MqlRates/MqlDateTime fields
        ├─ 4. duplicate definitions (name+arity) surfaced
        └─ 5. include hygiene: guards present, every #include resolves
exit code = number of FAIL lines
```

Design decisions:
- **Custom return types** (`QSMC_Bias StructureBias()`, `QSMC_SwingKind …`) are first-class — omitting them hid half the definitions on the first run.
- **Nearest-preceding-declaration** for variable types: short names (`r`, `i`, `p`, `x`) are redeclared across functions; last-wins global maps mis-attribute earlier scopes.
- **Angle brackets are not depth-tracked**: MQL5 has no templates and `>` is comparison/shift (`>=`, `>>`, `o.atr>0?…`); counting them corrupted argument splitting (found by the `Nearest`/`Expect` false failures).
- **Ambiguity policy**: same bare name with different signatures across classes (`Get`, `Add`, `Update`, `StructureBias`) is checked against the same-file definition first, then any global variant; genuine ambiguity is listed as SKIP (113), never silently passed as FAIL or OK.

## 2. Severity findings

**Checker result on the committed tree: 65 files · 213 definitions · 814 call sites arity-checked · 0 FAIL.**

**Mutation validation (inject → detect → revert):**

| # | Injected bug | Detected? |
|---|---|---|
| 1 | Dropped argument from `QSMC_Dashboard::Build(...)` call | **YES** (FAIL arity) |
| 2 | Typo'd struct field `x.zone_loww` | **YES** (FAIL field) |
| 3 | Undefined `QSMC_Session::PriorDayX` | **YES** (FAIL namespaced) |
| 4 | Dropped `zone_high` from `Register(...)` (absorbed by default param) | **No — arity-valid by design** |

Mutation 4 is the honest scope boundary: a wrong-but-defaulted argument compiles and only changes *behaviour*; catching that class is the Python harness's job (the M-5 bounds behaviour is exactly what `scen_*` pins). A second boundary: E1-class *semantic* misuse (`Process(r,i,p)` with a loop index where a closed-count is required) is arity-correct — it stays covered by code review and, ultimately, by running the tests in MetaEditor.

**No new product defects found**: the 0-FAIL run means every call site in the repo (indicator, includes, all 27 tests) matches its definition's arity, every struct/class field access resolves, every `Ns::Fn` exists, and all includes/guards are sound.

## 3. Files inspected / modified

- **Added:** `tools/audit/mql5_static_check.py`.
- **Inspected (all 65 `.mqh/.mq5`):** every definition and call site, transitively, by the checker; deep-dives on `Test_Dashboard` `Expect`, `QSMC_AOI::Nearest`, engine `Get/Add` ambiguity during false-positive triage.
- **Modified:** none — the committed product tree needed no fixes (mutations reverted via `git checkout`; worktree clean except the new checker).

## 4. Change explanations

Product code unchanged; this phase is tooling + evidence. False positives fixed were in the *checker* (three iterations: custom return types, same-file preference, angle-bracket depth, nearest-declaration scoping) — each fix is documented in the tool's docstring/comments.

## 5. Tests added / executed

- **Mutation suite** (§2): 3/4 injected structural bugs detected; #4 correctly out of scope.
- **Python reference harness (re-run, exit 0):** `OLD 18/19 · NEW 37/0 · ENGINE 80/0` — unchanged, confirming Phase 3 behaviour intact.
- **Bracket static:** 65 files, 0 problems.
- **Semantic static:** 65 files, 814 calls, 0 fails.
- **MQL5 suite (27 scripts): still BLOCKED — not executed, not claimed passed.**

## 6. Compilation results

**MQL5 compilation: BLOCKED** (no MetaEditor in this environment; standing instruction: do not re-search). Phase 4 raises static confidence from "balanced brackets" to "arity/field/symbol/include-correct", but **nothing here is a compile or an MQL5 test pass.**

## 7. Remaining defects / risks

1. Semantic-contract misuse with correct arity (E1 class) — review + eventual MetaEditor run only.
2. Defaulted-argument behavioural mistakes (mutation 4) — harness territory; MQL5-side behaviour unexecuted.
3. 113 ambiguous-name skips are informational; if a future definition changes one variant, the skip list should be re-read.
4. L-2 / L-4 documented limitations unchanged; Phase 2's 12-group table still awaits user approval.

## 8. Recommended next phase

**Phase 5 = live soak + acceptance:** (a) user verdict on the Phase 2 12-group derivation table (Render-only rework if corrected); (b) when a MetaEditor environment exists, run the 27-test suite with `Test_Scenario`/`Test_Dashboard` first; (c) optional product work: SMT peer divergence scenario (spec §8) and a default-off chart soak. The static checker should be re-run after every future edit batch (it is exit-code driven: `python3 tools/audit/mql5_static_check.py`).

## 9. Evidence

```
python3 tools/audit/mql5_static_check.py   → files=65 defs=213 arity-checked=814 fails=0
mutation 1..3                               → detected (1 FAIL each); mutation 4 → arity-valid (documented boundary)
python3 tools/audit/qsmc_reference_harness → exit 0 — OLD 18/19, NEW 37/0, ENGINE 80/0
bracket static                              → 65 files, 0 problems
```

Commits: `test(phase4)` (checker) + `docs(phase4)` (this report).
