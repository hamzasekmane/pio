# QSMC v1.70 — Phase 2 Report: Dashboard (the 12 information groups)

**Status: PASS — pending your approval of the 12-group derivation (§1 table).**
MQL5 compilation and MQL5 test execution remain **BLOCKED** (§8); every MQL5
claim below is static/mirror evidence only, never a passed compile.

---

## 1. Architecture report

### What was added

- **`Include/QSMC/QSMC_SvpDashboard.mqh` (new, 217 lines)**
  - `QSMC_DashboardSnapshot` — one flat struct holding the facts for all
    12 groups (plus bounded `string …_lines[8]` arrays for list groups).
  - `namespace QSMC_Dashboard { Build(...); Render(...); }` + text helpers
    (`BiasText`, `EventText`, `SwingKindText`, `RegimeText`, `OutputText`).
  - **Build copies facts only** (engine state, an independent `Decide`
    call, the MTF snapshot, the V170 snapshot, signal/level/zone scans,
    `QSMC_AOI::Nearest` with scale = ATR). **Render formats only.** Both
    are deterministic and replay-stable: same bars ⇒ byte-identical text.
  - No new analysis, no probabilities, no thresholds (spec §8).
- **`CQSMCEngine` additions** (Phase 2 scope: facts the dashboard needs
  but the engine did not yet retain)
  - `m_prev_high_sw` / `m_prev_low_sw` + `m_high_class` / `m_low_class`:
    swing classification (**HH/HL/LH/LL**, closes Phase 0 audit **M-4**
    partially) computed **at the engine, exactly where swings are
    confirmed** — never re-derived downstream.
  - `m_last_structure_event` / `m_last_structure_time`: set at the
    structure-break site.
  - Accessors: `LastConfirmedHigh/Low`, `ActiveHigh/Low`, `HighClass/
    LowClass`, `LastStructureEvent/Time`, `PriorDayHigh/Low`.
- **Indicator wiring**: `Build` + `Render` + `Comment()` run **only inside
  the `did_process` branch (new closed bar)** — never per tick. Version
  bumped to `"1.70-phase2"`, shortname `… Phase 2`. New input
  `AlertOnDecisionChange` (default **false**, opt-in; fires only on a
  decision-state change after the first build).
- **Version note**: `QSMC_VERSION` was still `"1.70-phase1.4"` (missed in
  1.5/1.6); it now reads `"1.70-phase2"`.

### The 12 information groups — derivation for your approval

The spec's verbatim 12-group list is not present in the workspace or in
any commit of the repository's history. Per your **"derive"** decision the
groups below were reconstructed from recorded scope (Phase 0 audit M-1's
rendering list, Phase 1.3's report rendering list, spec §7's five decision
groups, and the engagement scope clauses). **Please approve or correct
this table** — the built dashboard implements exactly it:

| # | Group (as rendered) | Derived from (recorded scope) |
|---|---|---|
| 1 | **Decision Output** | spec §7 decision states (NO_CLEAR/WATCH/BUY_BIAS/SELL_BIAS) + reason |
| 2 | **Market Bias** | engagement scope clause *control* — structure / liquidity / zone / higher-TF biases |
| 3 | **Setup Quality** | spec §7 scoring: per-factor contributions (structure×2 + liquidity + zones + htf) summing to the score |
| 4 | **MTF Context** | Phase 1.4 MTF readiness/unanimity (D1/H4/H1, conflict flag) |
| 5 | **Entry Readiness** | spec §7 readiness census (detected/watching/approaching/touched/waiting/confirmed/active) |
| 6 | **Confirmation** | engagement scope clause *missing confirmations* — signals awaiting confirmation |
| 7 | **Invalidation Risk** | engagement scope clause *invalidation* — active signals + invalidation levels |
| 8 | **Structure** | engagement *strongest levels* + Phase 0 M-1 render list: last BOS/CHoCH/MSS, confirmed swings with **HH/HL/LH/LL** class |
| 9 | **Liquidity & Session Levels** | engagement clause *liquidity*: active sweep levels + PDH/PDL + Asia/London/NY ranges (V170 sessions) |
| 10 | **Strongest AOIs** | engagement clause *strongest AOIs*: nearest-by-existing-AOI-score (scale = ATR) + active zone count |
| 11 | **Signal Triggers & Lifecycle** | engagement clause *triggers* / spec §7 signal states: full explain lines, newest first |
| 12 | **Regime & Volume Profile** | recorded V170 scope: regime enum+ratio, POC/VAH/VAL |

Groups 1–5 preserve spec §7's named separations (decision, bias, score,
MTF, readiness) rather than merging them.

### Design decisions (binding for this phase)

- Text dashboard via `Comment()` only — **no chart-object visualization**
  (documented as a follow-up, not a defect).
- AOI score scale = ATR through the existing `QSMC_Math::ATR_SMA`
  (existing score formula, no new metric).
- Alerts opt-in, default off.
- Display-only masking of sentinel distances/values (see §2 D1/D2): the
  core payloads (`ExplainSignal`, `PDH_PDL`) are untouched this phase.

## 2. Severity-ranked findings

Found **during** Phase 2 build (pre-compile, via mirror-verification and
static review) — all fixed in this changeset:

| ID | Sev | Finding | Fix |
|---|---|---|---|
| D1 | HIGH (display) | `QSMC_Registry::ExplainSignal` renders the not-yet-approached `DBL_MAX` distance as a **309-digit number**; group 7/11 would bloat `Comment()` massively | Dashboard masks via `StringReplace` (group 11) and a `>1e300 → n/a` guard (group 7). Core file left untouched — see §9 R1 |
| D2 | HIGH (display) | `QSMC_Liquidity::PDH_PDL` writes `pdh=-DBL_MAX / pdl=DBL_MAX` **before** its failure return; group 9's `pdl>0` guard would render a 309-digit PDL whenever no prior day exists | Guard tightened to `>0 && <1e300 → n/a` (both sides) |
| D3 | HIGH (compile) | Draft defect in the new dashboard: a duplicate malformed `QSMC_AOI::Nearest` call passing an `int` where `QSMC_AOIResult&` is expected | Deleted; the correct local-result call remains |
| D4 | HIGH (compile) | `RegimeText` referenced 7 regime members; the real `enum QSMC_Regime` has 4 (`UNKNOWN/COMPRESSION/BALANCED/EXPANSION`) | Switch rewritten to the real enum |
| D5 | HIGH (compile) | `QSMC_Math::ATR_SMA(rates, start, period, out)` uses start-index semantics; the call passed `start=n`, which always fails (`start+period>n`) | Call corrected to `start = n-period` (mirrors V170) |
| D6 | MED | Group 9's level loop mixed the registry index with the shown-count → double-counting of active levels beyond the 8-line cap | Single-pass count/show/more pattern |
| D7 | MED | Python `session_build` port lacked NY hours and the `*_ready` flags the dashboard needs | Port extended (additive keys; existing assertions unaffected) |

No open HIGH/MED defects were introduced into core analysis logic.

## 3. Files inspected

`QSMC_SvpEngine.mqh`, `QSMC_Types.mqh`, `QSMC_SvpDecision.mqh`,
`QSMC_SvpMTF.mqh`, `QSMC_SvpV170.mqh`, `QSMC_SvpSession.mqh`,
`QSMC_SvpVolumeProfile.mqh`, `QSMC_SvpRegime.mqh`, `QSMC_SvpAOI.mqh`,
`QSMC_Math.mqh` (ATR_SMA), `QSMC_SignalRegistry.mqh` (ExplainSignal),
`QSMC_SvpLiquidity.mqh` (PDH_PDL), `Indicators/QSMC_SmcVpEngine.mq5`,
`tools/audit/qsmc_reference_harness.py`, existing `Scripts/QSMC/*` test
patterns (`Test_SignalExplanation`, `Test_EngineDecision`), Phase 0–1.6
reports.

## 4. Files modified

| File | Δ | Kind |
|---|---|---|
| `Include/QSMC/QSMC_SvpDashboard.mqh` | **+217 (new)** | snapshot + Build/Render + text helpers |
| `Include/QSMC/QSMC_SvpEngine.mqh` | +24/−2 | prev-swing classification, structure-event tracking, 9 accessors, ResetState |
| `Include/QSMC/QSMC_Types.mqh` | +1/−1 | `QSMC_VERSION` → `"1.70-phase2"` |
| `Indicators/QSMC_SmcVpEngine.mq5` | +15/−2 | dashboard include, Build+Render+Comment on did_process, opt-in alert, version/shortname |
| `tools/audit/qsmc_reference_harness.py` | +460/−2 | engine mirror (classification/events), `classify_swing`, `atr_sma`, `regime_detect`, `aoi_nearest`, `fmt_dist`, `build_dashboard`/`render_dashboard`, `scen_dashboard`, `session_build` NY/ready extension, zone `temporal_strength` |
| `Scripts/QSMC/Test_Dashboard.mq5` | **+149 (new)** | MQL5 mirror of `scen_dashboard` (unexecuted) |

## 5. Change explanations

- **Engine**: classification must happen where swings flow (the confirm
  sites), because a downstream re-derivation would need the prior-swing
  history the engine already holds; storing HH/HL/LH/LL + the last
  structure event makes group 8 a pure copy.
- **Dashboard Build/Render split**: Build is the only place facts are
  gathered (single audit surface, replay-stable); Render is formatting
  (no access to the engine) — together they guarantee the displayed text
  cannot introduce analysis.
- **Indicator**: `Comment()` only on `did_process` keeps per-tick cost at
  zero (one string build per closed bar); alert default-off keeps the
  indicator silent unless explicitly enabled.
- **Harness**: the Python port mirrors struct field-for-field so the 14
  `scen_dashboard` checks exercise the same assembly logic that
  `Test_Dashboard.mq5` asserts on the MQL5 side; V170's regime/sessions
  are ported (`regime_detect`, NY-extended `session_build`) while the
  volume profile uses a fixed dict in Python (the MQL5 test exercises the
  **real** `QSMC_VolumeProfileEngine` path).
- **Sentinel masking (D1/D2)** is display-only and documented as such;
  the underlying `DBL_MAX`/`±DBL_MAX` semantics of the core functions are
  unchanged so no Phase 1.5/1.6 assertion is invalidated.

## 6. Tests added

- **`Scripts/QSMC/Test_Dashboard.mq5`** (new, 149 lines, 23
  `Expect` assertions): 12-header order; decision vs independent
  `Decide`; contribution sum == score; MTF copy+render; readiness
  field-by-field; active/waiting/invalidation counts vs registry scan;
  newest-first first line; structure vs engine accessors; level count +
  PDH/PDL copy + ASIA/LONDON/NY markers; AOI count + distance sign;
  regime/POC/VAH/VAL rendered from real V170; byte-identical determinism
  across two engines; asof == last bar with no future event times; no
  309-digit `DBL_MAX` anywhere in the render. **Unexecuted (§8),
  mirror-verified against `scen_dashboard`.**
- **Harness `scen_dashboard`** (14 checks): the same invariants in
  Python, registered in `ENGINE_SCENARIOS`.

## 7. Tests actually executed

```
python3 tools/audit/qsmc_reference_harness.py   →  exit 0
  OLD suite:  18 pass / 19 fail   (documented divergence baseline, unchanged)
  NEW suite:  37 pass / 0 fail    (unchanged)
  ENGINE:     72 pass / 0 fail    (was 58; +14 dashboard checks)
    dashboard_build … dash_asof   all PASS (14/14)

static check (all .mq5/.mqh, paren/brace balance + TODO scan):
  63 files, 0 problems   (was 61/0; +Test_Dashboard.mq5, +QSMC_SvpDashboard.mqh)
```

Rendered-output evidence (Python mirror, synth(160)) — 12 groups in
order, values consistent with engine accessors:

```
QSMC DASHBOARD asof=1741007700 price=2142.80000
1. DECISION: BUY BIAS score=5 htf=BULL | bullish confluence (…) score 5
2. MARKET BIAS: structure=BULL liquidity=BULL zones=BULL higher_tf=BULL
3. SETUP QUALITY: score=5 = structure2 + liquidity1 + zones1 + htf1
4. MTF CONTEXT: D1=BULL H4=BULL H1=BULL -> BULL conflict=no
5. ENTRY READINESS: detected=1 watching=23 … active=24
6. CONFIRMATION: waiting=0
7. INVALIDATION RISK: active=24
   #152 BULL inv=2132.65000 dist=4.97500   (dist=inf → n/a when unapproached)
8. STRUCTURE: last=CHoCH @1740983700 swingHigh=2011.00000(LH) swingLow=2000.60000(LL) …
9. LIQUIDITY & SESSION: active=1 | … | PDH=n/a PDL=n/a | ASIA=… LONDON=… NY=…
10. STRONGEST AOIs: active_zones=24 nearest=#139 distance=4.15000 score=0.1710
11. SIGNAL TRIGGERS: active=24
   #153 FVG DETECTED level=2137.82500 distance=n/a invalidation=… required: …
12. REGIME & VOLUME: regime=BALANCED ratio=1.00 | POC=2100.00000 VAH=… VAL=…
```

**Python ↔ MQL5 mirror mapping**: every `scen_dashboard` check has a
same-named `Expect` in `Test_Dashboard.mq5` (14 ↔ 14 assertion groups;
23 `Expect` calls because some Python checks are split in MQL5).

## 8. Compilation results

**BLOCKED.** No MQL5 toolchain exists in this environment (MetaEditor /
wine / mono / mqlc — checked three times in earlier phases; not
re-searched). Therefore:

- `QSMC_SvpDashboard.mqh`, the engine edits, the indicator wiring, and
  `Test_Dashboard.mq5` have **not been compiled**.
- **No MQL5 test has been executed.** The MQL5 claims in §6 are
  mirror-verified structure claims only, never "passed".
- What the static check does cover: 63 files balanced (parens/braces/
  brackets after comment/string stripping), no TODO/FIXME markers.

## 9. Remaining defects

| ID | Sev | Defect | Notes |
|---|---|---|---|
| R1 | MED | `ExplainSignal` renders `DBL_MAX` distance as a 309-digit string (pre-existing, Phase 1.3) | Masked by the dashboard; core fix deferred (would touch Test_SignalExplanation expectations) |
| R2 | LOW | `PDH_PDL` writes `±DBL_MAX` sentinels before its failure return; engine keeps them | Display masks; recommend normalizing at the engine boundary in a later phase |
| R3 | — | **Spec verbatim 12-group list absent from workspace and all git history** | The §1 derivation table awaits your approval; a correction means a rework of Render only (Build facts are group-agnostic) |
| R4 | LOW | No chart-object/visual dashboard | Deliberate scope decision; follow-up candidate |
| R5 | carried | Phase 1.6 conditions F2–F5 | Unchanged; see `docs/QSMC_v1.70_Phase1.6_Report.md` |
| R6 | — | MQL5 compile/execution unverified (§8) | Only an MQL5 toolchain environment closes this |

Repo state at report time: HEAD `d140dd9` == origin, with this Phase 2
changeset uncommitted (4 modified + 2 new); branch re-provisioned once
during the phase and recovered via the standard `fetch` + mixed
`reset FETCH_HEAD` (worktree untouched).

## 10. Recommended next phase

Pick one (in order of my recommendation):

1. **MQL5 toolchain environment** — closes R6 for every future phase
   (compile + run the 26 tests); without it each phase ships on
   mirror evidence alone.
2. **Phase 6: scenario engine** — the next unimplemented spec area
   (staged scenario playback against the engine).
3. **Dashboard follow-ups** (only if you amend §1): chart-object
   visualization (R4), core `ExplainSignal` DBL_MAX fix (R1), or a
   corrected group list.

---

## Addendum — user verdict (2026-12-19)

**Approved as-is** (option "أعتمده كما هو"): the 12-group derivation table
stands, Render-only rework, no product change. This closes the pending item
carried through Phases 4–8 (`Definition of Done` §4.3 / §6.1).
