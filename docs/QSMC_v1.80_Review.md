# QSMC v1.80 — Phase 1 engineering review and development handoff

**Latest correctness checkpoint:** see `QSMC_v1.80_Correctness_Checkpoint.md` (44 local tests; exact remaining blockers; Phase2 incomplete; native UNVERIFIED). Older checkpoint counts below describe their own historical runs.

**Phase 2 checkpoint:** staged `SAnalysisSnapshot` and live registry/dashboard/chart/narrative routing implemented; liquidity retention, timestamp gate, full-reset and parameter/index guards fixed in isolated commits. **30 local tests pass** (source bridge/host mocks/baseline integrity), NOT native MQL5. See `QSMC_v1.80_Phase2_Log.md` and `review.json.development`. Full v1.80 remains incomplete; no release/version bump.

> **Current decision — 2026-12-20: A APPROVED by the user. Phase 2 authorized.**
> Engine.Decide/Assemble is the sole final analytical authority, including its existing fallback ordering.
> Actual QSMC_Tree remains diagnostic (CSvpTree is not a source API); confirmed triggers remain **NOT SCORED (0)** pending a separately validated and approved model.
> Preserve all existing input names/defaults. SAnalysisSnapshot is one staged evaluation object: registry consumes its shared input during causal transitions; Engine decides once before publication; dashboard/chart/narrative consume the published snapshot without recomputation.
> All older “await confirmation/paused/not started” text below describes the **frozen Phase 1 baseline**, not the current authorization. Implementation progress is tracked in `QSMC_v1.80_Phase2_Log.md` and `review.json.development`; native verification remains UNVERIFIED.
> Before production edits, the source-derived regression suite passed all54 legal vectors, all24 disagreements, and405 full Engine output/bias/score cases (81 fact/HTF combinations ×5 pending-state branches), plus missing/neutral/contradictory context cases. These are limited C++ bridge results, not native MQL5.


**Phase 1 verdict: WORKS WITH DEFECTS**

**Not a v1.80 release. Phase 2/3 are not implemented.** This is the mandatory pre-change audit and an explicit S1 migration-decision stop. No production source or input default was changed. Native checks are not replaced by Python or the limited C++ scalar adapter.

## 1. Executive summary — five deciding reasons

1. VERIFIED: actual includes resolve without cycles; the real scalar Tree/Assemble expressions execute on54/81 legal vectors in a C++ compatibility adapter (not MT5).
2. VERIFIED: source liquidity retention is reversed, a count-only update gate can skip new bars, and deep history corrections need not rebuild state. These S1 defects remain open, not silently marked fixed.
3. VERIFIED: invalidation distance, stale bias votes and confirmation explanations contradict a current-state interpretation. D1–D9 are individually investigated below; VAH field-mapping allegation is REFUTED, not patched gratuitously.
4. VERIFIED: current final Engine decision and auxiliary Tree differ on24/54 legal vectors with HTF neutral. Making one canonical v1.80 scenario is a materially output-changing policy decision, not just moving fields into a struct.
5. UNVERIFIED native acceptance; REFUTED full port equivalence: the existing tools pass, but reference integration reads future prices and bypasses a schema mismatch, compaction differs from source, and5/10 scalar mutations survive old assertions. No native timing or execution is fabricated.

Labels: VERIFIED means the precise source/model/adapter fact was established; REFUTED names a contradicted hypothesis; UNVERIFIED denotes missing runtime/data/intent evidence. Source or model results do not imply native MQL5 passes.

## 2. Initialization, access, baseline, prior work


| Item | Observed result / evidence |
|---|---|
| GitHub access | {"defaultBranchRef":{"name":"master"},"nameWithOwner":"hamzasekmane/pio","url":"https://github.com/hamzasekmane/pio"} |
| Branch | arena/be515489-pio (fixed session branch; requested eng/review-and-dev-v1.80 not created) |
| Baseline | 24f947cb8fd15015758adadda2ee9c1e59ee6346 |
| Production version | QSMC_VERSION "1.70-phase3"; indicator shortname1.70 Phase3; no #property version or SVP_VERSION |
| Local history | 24f947c Merge pull request #3 from hamzasekmane/arena/dea643d7-pio; shallow=true; remote8-commit API output recorded separately |
| Tags | (none returned) |
| Inventory | {'headers': 37, 'indicators': 1, 'scripts': 35} |
| Production modification | git diff -- Include/ Indicators/: empty |
| Initially absent docs | No root CHANGELOG or architecture document at baseline; existing tree review is architectural evidence. New changelog/architecture/DoD clearly distinguish proposal from implementation. |


All source/test/audit/documentation files were inventoried (hashes, line counts, Python AST definitions, documentation headings in `review.json.source_inventory`). This is not a claim that every path has run. The37 headers, one indicator and35 native scripts exceed the outdated32-script count. Existing DoD A–E still contains32; three later diagnostics are additional.

Read and cross-checked README, old DoD, phase0–11 reports, completion/closure matrix, chart notes, independent review, tree report, all production sources, native assertion inventories, and Python utilities. Earlier “all closed/in-repo complete/faithful oracle” statements are historical claims, not fresh acceptance: source compaction contradicts the port; original native tests still have type errors; performance/cleanup/native parity remain open. No prior raw evidence artifact was overwritten.

## 3. Analysis-only identity and safety

`review.json.safety.literal_occurrences` records every matched occurrence in inspected repository text with file, line, column and local context. Documentary negatives, test/search strings, persisted old evidence, and Replay.Position cursor names are distinguished from executable APIs. Only this audit's generated outputs, Git internals and bytecode are excluded to avoid recursive self-ingestion. All MQL sources/tests are scanned after comments/strings are stripped.

**VERIFIED:** no executable OnTick/order/position/execution API hits. **REFUTED literal-absence claim:** documentation and audit patterns mention those names. BUY/SELL in existing enums are analytical bias, not orders. No profitability, win-rate, drawdown or position sizing was evaluated. Existing UI says BUY BIAS/SELL BIAS; proposed UI uses Bullish Scenario/Bearish Scenario and explicit analytical-only labels. Those UI changes have NOT shipped.

## 4. Architecture and dependencies

The graph is parsed from actual include directives. Namespace call/provider relationships use declarations and include closure; class-member resolution is not a substitute for native compilation. Layers are assigned from declared symbols/roles, not inferred from filenames. The required nine layers are used; Engine, V170 and Scenario are composition roots in layer9, not mislabeled pure detectors. Dashboard's includes of aggregate roots and Liquidity's Session dependency are upward coupling under this explicit policy, not include cycles.


| Graph criterion | Result |
|---|---|
| Include cycles | VERIFIED: [] |
| Missing includes | VERIFIED: [] |
| Missing/mismatched guards | VERIFIED: [] |
| Duplicate guards | VERIFIED: {} |
| Explicit namespace calls without include path | VERIFIED: [] |
| Included namespace provider not live-called | ['Include/QSMC/QSMC_SvpFund.mqh'] |
| Header helpers outside live indicator | ['Include/QSMC/QSMC_SvpFast.mqh', 'Include/QSMC/QSMC_SvpMetrics.mqh', 'Include/QSMC/QSMC_SvpReplay.mqh', 'Include/QSMC/QSMC_SvpScenario.mqh', 'Include/QSMC/QSMC_SymbolProxy.mqh'] |
| Hidden direct includes | 29 calls rely on transitive includes; records attached; no claim of missing member overloads being disproven. |


SRP: Engine mixes detection orchestration, lifecycle and decision/explanation policy; V170 computes context, several opinions and narrative; Dashboard.Build queries mutable Engine and recomputes decision/ATR/AOI. Chart owns drawing. No raw detector directly draws rectangles. Include != execute != contribute to the final analytical score. Full actual graph, adjacency/layers, state ownership and proposed snapshot boundary are in `QSMC_v1.80_Architecture.md`.

### Execution/dataflow/determinism

Successful path: OnCalculate count gate -> chronological CopyRates (forming bar excluded) -> BarStamp/Integrity -> possible Engine.Reset -> Engine.Process [swing, break, sweep, PDH/PDL, FVG, OB, zone lifecycle/decay, signal lifecycle] -> MTF five-frame acquisition/evaluation -> V170 context/confluence/Tree/narrative -> Engine.Decide (unused cached global) -> Dashboard.Build calls Decide again -> Comment/alert -> clear/redraw chart subset.

Structures: MqlRates, QSMC_BarStamp, QSMC_EngineParams, QSMC_Swing, QSMC_StructureEvidence/Structure, QSMC_Zone, QSMC_LiquidityLevel, QSMC_Signal, QSMC_MTFLevel/MTFSnapshot, QSMC_V170Snapshot and all session/regime/auction/Wyckoff/delta/SMT/hour/node/profile/MO/context/feature/confluence results, QSMC_DecisionState, QSMC_Readiness, QSMC_AOIResult, QSMC_DashboardSnapshot. SAnalysisSnapshot does not yet exist.

VERIFIED source order dependencies: liquidity vote writers are equal-level then sweeps then PDH/PDL; zone writer is FVG then OB, last match wins. Registration precedes lifecycle; guards prevent self-touch. Decay precedes AOI scoring. Context must precede Dashboard. Registry/zone IDs persist within replay; integer/float exact level equality participates in dedup. Strict pivot ties are rejected; profile ties select first bin. Chronological ordering is a caller contract, not comprehensively validated. Dynamic arrays are scoped/owned but native allocation/cleanup is unverified.

Model engine deep-state batch vs every prefix on400 bars: VERIFIED equal for that fixture. Same full native history/shell/render output: UNVERIFIED; prefix names intentionally use microsecond counters, _Digits affects formatting, MTF acquisition uses terminal-current windows. Full replay equivalence is REFUTED for deep corrections by reproduced current logic, not assumed from green model replay. Raw-price NaN guards/input bounds are insufficient; no universal native malformed-data pass is claimed.

## 5. Object lifecycle

Global objects are constructed before OnInit; OnInit sets ChartID/microsecond prefix, validates only two drawing counts, and binds Dummy DRAW_NONE buffer. Engine owns bounded registries, Integrity tail96; no new/delete, indicator handles, timers, trade resources or files are created in the production entry. OnCalculate creates arrays and chart objects; it deletes owned objects before redraw. OnDeinit calls prefix Clear and Comment("").

VERIFIED intended cleanup paths, not runtime cleanup: native removal/timeframe/input-change/multi-instance/multi-chart tests are UNVERIFIED. ChartID differs across charts; a microsecond-based prefix is not a formal same-chart instance uniqueness proof. Comment is shared and can be overwritten/cleared by other instances. Several chart API results are ignored. No claim of zero orphans or no accidental deletion has been experimentally established. Existing Test_ChartZones checks different-prefix ownership, not complete indicator reinitialization.

## 6. Decision tree/facts and migration decision

There is no CSvpTree, Dump or SVP_F_* fact layer in the current MQL sources; absent-name scan is attached. Actual tree: QSMC_Tree::Decide(QSMC_TreeInput,int&), four fields. V170 sets its four local inputs before calling it. Last directional votes are initialized by Engine.ResetState; expansion compares Detect output with EXPANSION. Unavailable/neutral/stale are not separately typed.

`base=2*structure+zone+liquidity`; Tree adds sign(base) in expansion then thresholds±2. Assemble uses `2*structure+liquidity+zone+HTF`, thresholds±3. Final Engine.Decide uses Assemble then WATCH/NO_CLEAR fallbacks. Normalized confluence drives stored narrative; Tree output does not drive Dashboard or Registry. Historical report Phase1.4 calls Assemble the prior decision authority; retaining it is the compatibility recommendation, not silently promoting the auxiliary Tree because of the requested class name.


| Structural test | Executed result / scope |
|---|---|
| Finite domain | 54 Tree /81 Assemble actual scalar source vectors in C++ adapter, not native MQL5 |
| Termination/defaults | One result each, uncovered0, reachable outputs3; bool predicates and final return exhaustive for legal domain |
| Paths/depth | 6 feasible complete predicate paths, max depth5 including sign ternaries;3 return sites. Threshold-only post-score depth2.12 syntactic expanded paths,6 arithmetically infeasible; no dead whole node/leaf |
| Symmetry/monotonicity | All54 mirrors,162 increasing pairs,10,000 random trials seed170;0 counterexamples. Expansion is not a directional bullish fact. Invalid enum/NaN outside legal scalar domain. |
| Sensitivity | ±20% one threshold at a time: lowering magnitude0 flips; +10/+20% Tree each side8/54 flips, Assemble each side7/81; vectors attached |
| 20 explanations | Recorded20 Engine model/scalar snapshots, not native shell runs. No production printed Tree path. WAIT level reasons omit full failed score path; generic pending-count reason omits exact measured confirmation values. |
| Facts | See review.json.facts: producer, unit/range, default, failure/staleness/NaN limitations, initialization evidence and first Tree read. No fabricated SVP_F identifiers. |


### S1 migration blocker MIG-AUTHORITY — confirmation required before Phase 2

Current separate opinions can be legitimate context-versus-decision distinctions. The verified current discrepancy was previously ranked S2. The **S1 migration risk** is choosing one as the required authoritative v1.80 scenario without specifying which analytical meaning to preserve; this is not a claim that either scalar formula is mathematically incorrect.

With `(structure=0,zone=+1,liquidity=+1,expanding=false,HTF=0)`, Tree=BULL(score2), Assemble=0(score2), Engine with pending state=WATCH. Promoting the Tree changes24/54 legal cases even before choosing HTF integration. Rendering a single authoritative scenario/path/score cannot conceal that choice.

**Recommended A:** retain final Engine.Decide/Assemble threshold±3 with HTF. Tree/confluence remain explicitly labeled diagnostics, confirmed triggers NOT SCORED (weight0). A shared snapshot carries historical context separately from current eligible evidence and one price/freshness policy.

**Alternative B:** promote Tree±2+regime bonus to authority. This deliberately changes analytical calls and needs a new HTF policy and acceptance vectors.

Per the mission's S1 architectural-decision stop rule, production Phase2/3 is paused for confirmation of A or B. This is NOT a request to enable trading or to obtain credentials. Preserving14 inputs/defaults is already agreed; whether the new ATR mode becomes default must be explicit, not inferred from input values.

## 7. D1–D9 and additional defects — evidence/backlog


### D1 — S2/S4 — VERIFIED — Partial chart rendering, not complete absence of renderer


**Evidence:** `Indicators/QSMC_SmcVpEngine.mq5:25`, `Include/QSMC/QSMC_SvpChart.mqh:22`, `Indicators/QSMC_SmcVpEngine.mq5:131`


**Reproduction:** Source has live/historical OB/FVG rectangles and active levels/PDH/PDL, but no profile/session/scenario/structure drawing call path. Native pixels unverified.


**Root cause:** Rendering covers only a subset; ShowChartObjects is already true. No active zone may legitimately exist.


**Minimal proposed fix (NOT implemented):** Render supported snapshot fields incrementally; annotate unsupported derived classifications rather than inventing them.


**Regression / red-green work:** Extend Test_ChartZones with snapshot-object manifest and native visual/lifecycle checks. Complete-no-renderer hypothesis REFUTED. Before-fix evidence exists; no after-fix pass is claimed.


### D2 — S2 — VERIFIED — Last-event bias can persist with empty eligible sets


**Evidence:** `Include/QSMC/QSMC_SvpEngine.mqh:120`, `Include/QSMC/QSMC_SvpEngine.mqh:124`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "method": "Python model, mirrored synth(160), 50 flat bars, then outside bar spanning retained liquidity and closing below all retained lows",
  "zones_bias": -1,
  "liquidity_bias": -1,
  "active_zones": 0,
  "active_liquidity": 0,
  "active_signals": 3,
  "decision": {
    "output": 3,
    "bias": -1,
    "score": -4,
    "reason": "bearish confluence (structure+liquidity+zones) score -4"
  }
}

```

**Root cause:** Votes are latches, not functions of current eligible registries.


**Minimal proposed fix (NOT implemented):** Separate explicitly historical context from current eligible evidence in the canonical snapshot, after authority contract is selected.


**Regression / red-green work:** Replay mirrored160+flat50+outside bar; assert policy-specific snapshot freshness/eligibility, no hidden persistent vote. Before-fix evidence exists; no after-fix pass is claimed.


### D3 — S2 — VERIFIED — Invalidation distance is wrong-reference and stale


**Evidence:** `Include/QSMC/QSMC_SignalRegistry.mqh:80`, `Include/QSMC/QSMC_SvpDashboard.mqh:125`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "method": "Controlled fixture: seed biases (+1,-1,-1), register two triggers and advance actual model lifecycle; last_high=14",
  "decision": {
    "output": 1,
    "bias": 0,
    "score": 0,
    "reason": "waiting for close above swing high 14.00"
  },
  "readiness": {
    "detected": 0,
    "watching": 0,
    "approaching": 0,
    "zone_touched": 0,
    "awaiting_confirmation": 0,
    "confirmed_active": 2,
    "active_total": 2
  },
  "last_closed_close": 9,
  "invalidation_lines": [
    "#2 BULL inv=5.00000 dist=1.50000",
    "#1 BULL inv=5.00000 dist=2.50000"
  ],
  "signals": [
    {
      "state": 5,
      "level": 10.0,
      "invalidation": 5,
      "stored_distance": 2.5,
      "current_level_distance": 1.0,
      "current_invalidation_distance": 4,
      "explanation": "#1 BOS CONFIRMED level=10.00000 distance=2.50000 invalidation=5.00000 target=20.00000 detected=90 required: close above level and above prior bar high"
    },
    {
      "state": 5,
      "level": 11.0,
      "invalidation": 5,
      "stored_distance": 1.5,
      "current_level_distance": 2.0,
      "current_invalidation_distance": 4,
      "explanation": "#2 BOS CONFIRMED level=11.00000 distance=1.50000 invalidation=5.00000 target=20.00000 detected=91 required: close above level and above prior bar high"
    }
  ]
}

```

**Root cause:** Dashboard prints trigger distance; confirmed branch skips its update.


**Minimal proposed fix (NOT implemented):** Snapshot stores separately current abs(closed_close-trigger) and abs(closed_close-invalidation), quote-price units, on every evaluation.


**Regression / red-green work:** Levels10/11, invalidation5, confirm12.5, retreat9: trigger distances1/2, invalidation4/4. Existing source outputs2.5/1.5. Before-fix evidence exists; no after-fix pass is claimed.


### D4 — S2 — VERIFIED — Point-based proximity is not digit/volatility invariant


**Evidence:** `Indicators/QSMC_SmcVpEngine.mq5:20`, `Indicators/QSMC_SmcVpEngine.mq5:61`


**Reproduction:** 20 points =0.20 at point.01,0.020 at point.001,2.0 at point.1; ATR equivalents recorded with explicit synthetic metadata.


**Root cause:** Point scales vary; legacy input is a quote-price distance after conversion, not volatility normalization.


**Minimal proposed fix (NOT implemented):** Add explicitly selected ATR mode with finite positive ATR, named multiplier, visible effective distance; retain all14 legacy declarations/defaults and explicit legacy override.


**Regression / red-green work:** Same dimensionless distance under scaled bars; invalid ATR produces unavailable status, never division by zero. No claim that a particular multiplier is calibrated. Before-fix evidence exists; no after-fix pass is claimed.


### D5 — S2 — VERIFIED — CONFIRMED is historical; text is not state-aware


**Evidence:** `Include/QSMC/QSMC_SignalRegistry.mqh:79`, `Include/QSMC/QSMC_SignalRegistry.mqh:51`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "method": "Controlled fixture: seed biases (+1,-1,-1), register two triggers and advance actual model lifecycle; last_high=14",
  "decision": {
    "output": 1,
    "bias": 0,
    "score": 0,
    "reason": "waiting for close above swing high 14.00"
  },
  "readiness": {
    "detected": 0,
    "watching": 0,
    "approaching": 0,
    "zone_touched": 0,
    "awaiting_confirmation": 0,
    "confirmed_active": 2,
    "active_total": 2
  },
  "last_closed_close": 9,
  "invalidation_lines": [
    "#2 BULL inv=5.00000 dist=1.50000",
    "#1 BULL inv=5.00000 dist=2.50000"
  ],
  "signals": [
    {
      "state": 5,
      "level": 10.0,
      "invalidation": 5,
      "stored_distance": 2.5,
      "current_level_distance": 1.0,
      "current_invalidation_distance": 4,
      "explanation": "#1 BOS CONFIRMED level=10.00000 distance=2.50000 invalidation=5.00000 target=20.00000 detected=90 required: close above level and above prior bar high"
    },
    {
      "state": 5,
      "level": 11.0,
      "invalidation": 5,
      "stored_distance": 1.5,
      "current_level_distance": 2.0,
      "current_invalidation_distance": 4,
      "explanation": "#2 BOS CONFIRMED level=11.00000 distance=1.50000 invalidation=5.00000 target=20.00000 detected=91 required: close above level and above prior bar high"
    }
  ]
}

```

**Root cause:** Only invalidation/expiry/target terminate confirmed; current confirmation condition is not rechecked; required text appended to all states.


**Minimal proposed fix (NOT implemented):** Implement explicit retreat revalidation per requested v1.80 contract; show confirmation history separately; required-condition text only in waiting stages. Preserve analytical target-visited history deliberately.


**Regression / red-green work:** Native/model transition fixture confirm then retreat above invalidation; verify transition/writing and no waiting wording while currently confirmed. Never-originally-confirmed allegation REFUTED by fixture. Before-fix evidence exists; no after-fix pass is claimed.


### D6 — S2 — VERIFIED — Confirmed triggers do not vote in existing analytical score


**Evidence:** `Include/QSMC/QSMC_SvpDecision.mqh:10`, `Include/QSMC/QSMC_SvpEngine.mqh:146`


**Reproduction:** Controlled facts structure+1,zone-1,liquidity-1,HTF0 yield score0/WATCH despite two confirmed lifecycle chains.


**Root cause:** Assemble takes four directional votes, not registry counts.


**Minimal proposed fix (NOT implemented):** Recommended compatibility policy: keep trigger score contribution0 and label triggers NOT SCORED; do not fabricate independent evidence by counting correlated trigger events.


**Regression / red-green work:** Keep score unchanged when only trigger count changes; require visible unscored label in snapshot/dashboard. Desired future weighting is a policy question. Before-fix evidence exists; no after-fix pass is claimed.


### D7 — S2 allegation — REFUTED — No incorrect VAH-to-PDH field mapping found


**Evidence:** `Include/QSMC/QSMC_SvpDashboard.mqh:166`, `Include/QSMC/QSMC_SvpVolumeProfile.mqh:7`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "method": "Synthetic profile; previous day high=132, global high=132; top typical-price bin holds >70% volume",
  "pdh_pdl": [
    132,
    100
  ],
  "profile": {
    "ok": true,
    "poc": 131.5,
    "value_area_high": 132.0,
    "value_area_low": 131.0,
    "total_volume": 102.0,
    "bins": 32
  }
}

```

**Root cause:** Independent bin edge can equal the overall/prior-day high; decimal formatting can also hide a difference. Exact user broker history unavailable.


**Minimal proposed fix (NOT implemented):** No arithmetic change. Label independent profile/PDH fields, preserve legitimate equality.


**Regression / red-green work:** Three-bar profile fixture: PDH132, VAH132, POC131.5, VAL131; assert separate field provenance. Before-fix evidence exists; no after-fix pass is claimed.


### D8 — S2 — VERIFIED — Closed-price policy exists but freshness/references are inconsistent


**Evidence:** `Include/QSMC/QSMC_SvpDashboard.mqh:84`, `Indicators/QSMC_SmcVpEngine.mq5:54`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "method": "Source dataflow plus controlled different quote, not actual broker replay",
  "dashboard_price": 9,
  "last_closed_close": 9,
  "hypothetical_live_bid": 9.25,
  "live_bid_is_not_an_input": true
}

```

**Root cause:** Main analysis uses last closed close, not live Bid; confirmed distances freeze; HTF bars have different asof; Snapshot.valid is ignored on failure.


**Minimal proposed fix (NOT implemented):** Use last closed chart close as canonical price. Include bar open and availability timestamps, source/digits/point; source-check every consumer and mark missing/stale context.


**Regression / red-green work:** Change hypothetical live Bid without changing closed bars: snapshot analytical results unchanged. Repeated valid then invalid context must not expose old facts as fresh. Before-fix evidence exists; no after-fix pass is claimed.


### D9 — S4 — VERIFIED — Dashboard has no dedicated layout/panel/DPI system


**Evidence:** `Indicators/QSMC_SmcVpEngine.mq5:105`, `Include/QSMC/QSMC_SvpDashboard.mqh:170`


**Reproduction:** Source uses one long Comment string, not OBJ_RECTANGLE_LABEL/OBJ_LABEL panel or OnChartEvent layout. Exact native DPI/pixels UNVERIFIED.


**Root cause:** No background, corner/layout/collapse controls or chart-size measurement path.


**Minimal proposed fix (NOT implemented):** Snapshot-only dashboard view with owned background/labels, DPI-aware sizing, wrapping, concise summary and optional details.


**Regression / red-green work:** Native visual matrix at multiple chart sizes/DPI; object count/ownership/removal checks; source-only tests cannot prove readability. Before-fix evidence exists; no after-fix pass is claimed.


### A1 — S1 — VERIFIED — Liquidity compaction loses active levels


**Evidence:** `Include/QSMC/QSMC_SvpLiquidity.mqh:16`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "method": "Evaluate predicate extracted from actual MQL5 source; no native execution",
  "operator": "!=",
  "cases": [
    {
      "case": "all_active",
      "retained": 0,
      "active_retained": 0,
      "next_add_accepted": true
    },
    {
      "case": "all_terminal",
      "retained": 256,
      "active_retained": 0,
      "next_add_accepted": false
    },
    {
      "case": "mixed",
      "retained": 128,
      "active_retained": 0,
      "next_add_accepted": true
    }
  ],
  "python_port_operator": "==",
  "equivalence": "REFUTED"
}

```

**Root cause:** Source retains !=ACTIVE; port retains ==ACTIVE.


**Minimal proposed fix (NOT implemented):** Retain ACTIVE and test mixed/all-terminal/all-active capacity without changing surviving IDs.


**Regression / red-green work:** Test_CapacityEviction plus Test_TreeReview and source-derived predicate counterexample; native result still unverified. Before-fix evidence exists; no after-fix pass is claimed.


### A2 — S1 — VERIFIED — Count-only gate can suppress new closed bars


**Evidence:** `Indicators/QSMC_SmcVpEngine.mq5:54`


**Reproduction:** rates_total==prev_calculated on two same-size sliding windows, later last closed time: returns before looking at time.


**Root cause:** Count is used as a proxy for last closed timestamp.


**Minimal proposed fix (NOT implemented):** Gate on closed timestamp, history reset and retry state, not count alone.


**Regression / red-green work:** New regression: feed constant-count advancing windows; each new closed bar processed once, ordinary same-bar ticks skipped. Before-fix evidence exists; no after-fix pass is claimed.


### A3 — S1 — VERIFIED — Deep history edit does not force deterministic rebuild


**Evidence:** `Indicators/QSMC_SmcVpEngine.mq5:56`, `Include/QSMC/QSMC_Buffer.mqh:9`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "method": "Edit bar15 high +1000 in 160-bar fixture, tail96 unchanged, same end timestamp",
  "integrity_requested_reset": false,
  "incremental_equals_fresh": false,
  "indicator_prev_calculated_zero_forces_reset": false
}

```

**Root cause:** prev_calculated0 bypasses gate but does not force Engine.Reset; tail96 cannot see edit.


**Minimal proposed fix (NOT implemented):** Honor platform full-recalculation signal, reset dependent context/alerts, compare fresh vs replay state.


**Regression / red-green work:** Edit synth160 bar15 high+1000, leave tail96/end unchanged; current source path/model state differs from a fresh engine. Before-fix evidence exists; no after-fix pass is claimed.


### A4 — S1 — VERIFIED — Negative swing configuration admits an invalid array index


**Evidence:** `Indicators/QSMC_SmcVpEngine.mq5:40`, `Include/QSMC/QSMC_SvpCore.mqh:7`


**Reproduction:** With SwingLeft=-3, SwingRight=3: first pivot=-3, left-bound guard i<left is false, loop compares r[0] to r[-3]. This is a source index derivation, not an observed native crash.


**Root cause:** OnInit validates only the two drawing counts; public engine/core do not comprehensively validate dimensions.


**Minimal proposed fix (NOT implemented):** Validate all inputs and library bounds; return INIT_PARAMETERS_INCORRECT before any array access.


**Regression / red-green work:** Native isolated initialization tests for negative/overflowing bounds; do not run a deliberate out-of-range path as a success test. Before-fix evidence exists; no after-fix pass is claimed.


### A5 — S2 — VERIFIED — SMT return anchors can be misaligned


**Evidence:** `Include/QSMC/QSMC_SvpSMT.mqh:6`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "result": {
    "available": true,
    "bullish_divergence": true,
    "bearish_divergence": false,
    "event_time": 1800,
    "primary_change": -0.09090909090909094,
    "peer_change": 0.050000000000000044
  },
  "primary_anchor_time": 300,
  "peer_anchor_time": 0
}

```

**Root cause:** Only ending timestamps aligned.


**Minimal proposed fix (NOT implemented):** Align start and end timestamps; distinguish missing data/correlation convention.


**Regression / red-green work:** Primary anchor300 vs peer anchor0 ending1800 must not be reported available for an equal-interval return comparison. Before-fix evidence exists; no after-fix pass is claimed.


### A6 — S2 — VERIFIED — Unavailable V170 data may be displayed without validity gate


**Evidence:** `Include/QSMC/QSMC_SvpV170.mqh:25`, `Include/QSMC/QSMC_SvpDashboard.mqh:80`


**Reproduction:** Evaluate early failure only sets valid=false, not all fields; entry and dashboard ignore valid.


**Root cause:** No canonical freshness/validity propagation; old/default subfields remain visible.


**Minimal proposed fix (NOT implemented):** Canonical per-section ready/stale reasons; clear/mark data on failure; bounded retries for external/HTF data.


**Regression / red-green work:** Native valid-then-invalid on same snapshot; dashboard must show unavailable, not prior profile as current. Before-fix evidence exists; no after-fix pass is claimed.


### A7 — S3 — VERIFIED — Green Python evidence does not prove native/full integration


**Evidence:** `tools/audit/qsmc_reference_harness.py:2311`, `tools/audit/mql5_static_check.py:28`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "future_dashboard": {
    "checks": [
      [
        "integration_causal_timestamps",
        true
      ],
      [
        "integration_asof_monotonic",
        true
      ],
      [
        "integration_render_determinism",
        true
      ],
      [
        "integration_render_nonempty",
        true
      ]
    ],
    "dashboard_calls": 320,
    "future_price_reads": 318,
    "first_counterexample": {
      "engine_last_processed": 1740960000,
      "dashboard_price_time": 1741007700,
      "atr_period_argument": 1
    },
    "cause": "scen_pipeline_integration passes full r and step i+1 as atr_period; build_dashboard uses tail[-1].close. Native indicator instead constructs a closed prefix tail."
  },
  "schema": {
    "exception": "KeyError('valid')",
    "cause": "V170 profile uses ok; dashboard expects valid; existing integration scenario stubs the profile.",
    "status": "REFUTED full model integration"
  }
}

```

**Root cause:** Future dashboard tail + wrong ATR argument; ok/valid schema mismatch hidden by stub; checker permits nonexistent MqlRates.volume.


**Minimal proposed fix (NOT implemented):** Repair fixtures/schema and negative checker tests before relying on them for production fixes; compile all native units.


**Regression / red-green work:** Keep current defect-revealing probes, fix tests FIRST, demonstrate red/green without editing old historical evidence. Before-fix evidence exists; no after-fix pass is claimed.


### A8 — S2 — VERIFIED — Directional explanations can claim a neutral structure contribution


**Evidence:** `Include/QSMC/QSMC_SvpEngine.mqh:150`


**Reproduction:** Executed result attached below; method and limits included.


```json

{
  "facts": {
    "structure": 0,
    "liquidity": 1,
    "zones": 1,
    "higher_tf": 1
  },
  "decision": {
    "output": 2,
    "bias": 1,
    "score": 3,
    "reason": "bullish confluence (structure+liquidity+zones+htf) score 3"
  }
}

```

**Root cause:** Explanation always starts with structure even when structure vote is0; it does not enumerate opposing votes or failed thresholds.


**Minimal proposed fix (NOT implemented):** Build explanation from the canonical signed contribution vector and branch predicates; include0 and opposing contributions, not a hard-coded positive list.


**Regression / red-green work:** Facts S0,L+1,Z+1,H+1 score3: report structure0, never imply bullish structure. Mirror bearish and verify exact WAIT measurements in20 scenarios. Before-fix evidence exists; no after-fix pass is claimed.



## 8. Performance, allocation and cross-symbol analysis

No native execution/timing was available. Targets <50ms recompute and <5ms reevaluate on1500 M5 bars for XAUUSD/BTCUSD remain acceptance requirements, not observed results. Existing Benchmark_TreeReview uses GetMicrosecondCount and actual closed CopyRates plus metadata; it only partially decomposes stages and does not measure real chart queue/removal work. Do not mistake dashboard string rendering for pixel rendering. New substage/native visual instrumentation is still required.

Static bounds (VERIFIED loop assessment, not timings): ordinary skipped tick O(1); processed call copies/stamps H and scans to the first unprocessed bar O(H), then registries boundedS128/Z256/L256, windowsW; bootstrap worst O(H²) from repeated historical scans (regular M5 data often bounded by bars/day). MTF O(5KW), defaultK120. V170 O(T+B), T612 on M5, B32; Nodes/Profile separately build histograms. Histogram expansion≤B, detector windows8/32/20/40, delta20, features≤50. Dashboard O(S+L+Z+ATR+text), copies zones, recomputes decision/ATR/AOI. Chart work O(C) commands with queue costs unmeasured. Constructors preallocate registries/tail; shell/context allocate temporaries per processed call. No repeated registry ArrayResize inside its live per-bar loop. Full earlier per-module cost table is in Tree Review§2.8; no production-source hash changed since that review, and current sources/call paths were re-inventoried here.

Legacy units: ApproachDistancePoints20*point; EqualLevelTolerancePoints10*point also used as touch band/invalidation offset; minimum target displacement1*point; default-engine fixed price0.20/0.10/0.01 are overwritten by entry inputs; target multiplier2 is a dimensionless analytical reference, not a fill or sizing calculation. AOI fallback1.0 is a fixed quote-price scale if ATR unavailable. Wyckoff tolerance0.1*ATR is already relative. Integrity quantization1e8 is a data fingerprint, not a proximity threshold. Positive-price/zero sentinels assume positive valid prices.

All other numeric sites are capacity/time/bar/bin/dimensionless policies: swings3/3, ATR14 SMA, expiry24*period seconds, MTF120, tailmax128/~2.125days, half-life7days, server sessions0–8/8–13/13–21, kill-zone7–10, regime8/32/.65/1.35, auction20/2, Wyckoff40, SMT5, hours24, profile32/.70, feature50, scores2:1:1 and±2/±3,8 dashboard detail lines, historical30, extension12. Current sessions are NOT historical GMT/DST aware. Missing peer returns unavailable; no DXY acquisition/calendars currently exist, so no calendar/tester support or DXY readiness is invented.

**Synthetic examples only, not broker metadata or performance:** USD below means quote-price difference per quoted unit, not account risk. Actual ATRs/point/digits for broker histories are UNVERIFIED. Reference ATR from a scaled1500-bar synthetic series is explicit:


| Symbol label / assumed digits | Point | Synthetic SMA ATR14 | Approach price / ATR | Equal-touch price / ATR |
|---|---|---|---|---|
| XAUUSD / 2 | 0.01 | 2.35000000 | 0.200000 / 0.08510638 | 0.100000 / 0.04255319 |
| XAUUSD / 3 | 0.001 | 2.35000000 | 0.020000 / 0.00851064 | 0.010000 / 0.00425532 |
| BTCUSD / 1 | 0.1 | 58.75000000 | 2.000000 / 0.03404255 | 1.000000 / 0.01702128 |
| BTCUSD / 2 | 0.01 | 58.75000000 | 0.200000 / 0.00340426 | 0.100000 / 0.00170213 |


ATR-relative design (not calibrated/released): an explicit distance-mode selector, named positive ATR multipliers, visible effective units, finite/positive ATR gate, and explicit legacy override. Keep all existing input names/defaults. Do not infer user override by comparing a value to20; choose a mode explicitly. New safe defaults should preserve compatibility until an announced/accepted behavior change. No multiplier is statistically validated by these synthetic examples.

## 9. Native/Python evidence and old18/19

All35 actual MQL scripts, including the32 DoD A–E scripts, are listed below. **None ran or compiled natively here.** Exact native stdout=null, result=UNVERIFIED. Existing native scripts include wrong MqlRates.volume uses and scalar declarations used as arrays; zero-warning indicator compilation previously reported by the user does not prove every test compiles. Corrected built-in schema only in the checker's memory reports24 invalid field accesses, while the unchanged checker reports0. The native runbook must stop on failures and retain logs, not treat Python prints as MQL passes.

OLD18/19 means18 passing and19 failing historical-model assertions, not one failure out of19. Old behavior is deliberately retained; process exit depends on NEW/engine failures, not on OLD staying red. All19 failing names and all216 NEW+engine expectation records/native counterparts are in JSON. They are regression illustrations, not proof source == port.

Additional verification gaps were reproduced: source liquidity retention !=ACTIVE vs Python ==ACTIVE; direct V170-to-dashboard model KeyError('valid') because profile uses ok; current integration stubs profile and passes full future history as tail and step as ATRPeriod, giving318 future dashboard price reads in320 calls while its four checks pass. Integrity port omits real_volume/spread. No numerical native comparison exists without input-matched native logs.

Ten mutations change actual scalar header bodies only inside temporary C++ adapters, and feed results to the existing Python assertions. This is NOT a native MT5 mutation campaign. Five are caught; five non-equivalent survivors expose real assertion gaps. Model Engine.decide duplicates Assemble rather than calling the monkeypatched helper; bearish and boundary coverage is weak. New exhaustive scalar comparison distinguishes all10. Details/counterexamples follow.


| Mutant | Change | Old assertion suite | Changed source scalar vectors |
|---|---|---|---|
| T1 | if(score>=2) -> if(score>2) | CAUGHT | 8 |
| T2 | if(score<=-2) -> if(score<-2) | SURVIVED | 8 |
| T3 | score>0?1: -> score<0?1: | CAUGHT | 22 |
| T4 | score<0?-1: -> score>0?-1: | SURVIVED | 11 |
| T5 | if(x.regime_expanding) -> if(!x.regime_expanding) | CAUGHT | 44 |
| D1 | if(score>=3) -> if(score>3) | CAUGHT | 7 |
| D2 | if(score<=-3) -> if(score<-3) | SURVIVED | 7 |
| D3 | if(score>=3) -> if(score>=2) | SURVIVED | 10 |
| D4 | if(score<=-3) -> if(score<=-2) | SURVIVED | 10 |
| D5 | (int)structure*2 -> (int)structure*(-2) | CAUGHT | 54 |


### Native test matrix (source assertion inventory, NOT native results)


| Group | Test | Intended behavior | Execution/result |
|---|---|---|---|
| A | Scripts/QSMC/Test_Core.mq5 | Core; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| A | Scripts/QSMC/Test_Scenario.mq5 | Scenario; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| A | Scripts/QSMC/Test_EngineDecision.mq5 | EngineDecision; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| A | Scripts/QSMC/Test_EngineNoLookahead.mq5 | EngineNoLookahead; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| A | Scripts/QSMC/Test_EngineReplayDeterminism.mq5 | EngineReplayDeterminism; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| A | Scripts/QSMC/Test_EngineSwingTiming.mq5 | EngineSwingTiming; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| A | Scripts/QSMC/Test_Dashboard.mq5 | Dashboard; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| B | Scripts/QSMC/Test_Liquidity.mq5 | Liquidity; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| B | Scripts/QSMC/Test_LiquidityLifecycle.mq5 | LiquidityLifecycle; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| B | Scripts/QSMC/Test_SessionLevels.mq5 | SessionLevels; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| B | Scripts/QSMC/Test_PriorDay.mq5 | PriorDay; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| B | Scripts/QSMC/Test_SMT.mq5 | SMT; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| B | Scripts/QSMC/Test_ATR.mq5 | ATR; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| B | Scripts/QSMC/Test_MTFContext.mq5 | MTFContext; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| B | Scripts/QSMC/Test_DayBoundary.mq5 | DayBoundary; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| C | Scripts/QSMC/Test_Zones_Lifecycle.mq5 | Zones Lifecycle; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| C | Scripts/QSMC/Test_Zones_TemporalOB.mq5 | Zones TemporalOB; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| C | Scripts/QSMC/Test_ZoneExplanation.mq5 | ZoneExplanation; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| C | Scripts/QSMC/Test_SignalExplanation.mq5 | SignalExplanation; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| C | Scripts/QSMC/Test_SignalLifecycle.mq5 | SignalLifecycle; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| C | Scripts/QSMC/Test_SignalWatchTouch.mq5 | SignalWatchTouch; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| C | Scripts/QSMC/Test_DuplicateBar.mq5 | DuplicateBar; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| D | Scripts/QSMC/Test_IntegrityCases.mq5 | IntegrityCases; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| D | Scripts/QSMC/Test_IntegrityRolling96.mq5 | IntegrityRolling96; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| D | Scripts/QSMC/Test_Replay_Integrity.mq5 | Replay Integrity; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| D | Scripts/QSMC/Test_AuditIntegrity.mq5 | AuditIntegrity; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| D | Scripts/QSMC/Test_AuditLiquidity.mq5 | AuditLiquidity; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| D | Scripts/QSMC/Test_AuditSignalEdges.mq5 | AuditSignalEdges; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| D | Scripts/QSMC/Test_CapacityEviction.mq5 | CapacityEviction; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| D | Scripts/QSMC/Test_AdvancedSelfTest.mq5 | AdvancedSelfTest; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| E | Scripts/QSMC/Test_V170Subsystems.mq5 | V170Subsystems; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| E | Scripts/QSMC/Test_V170Evaluate.mq5 | V170Evaluate; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| additional | Scripts/QSMC/Test_ChartZones.mq5 | ChartZones; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| additional | Scripts/QSMC/Test_TreeReview.mq5 | TreeReview; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |
| additional | Scripts/QSMC/Benchmark_TreeReview.mq5 | TreeReview; source assertions/print literals retained | NOT RUN / UNVERIFIED; stdout=null |


Run instructions: copy repository Include/QSMC into the terminal's MQL5/Include/QSMC; scripts into MQL5/Scripts/QSMC and indicator into MQL5/Indicators. Compile every unit in MetaEditor, save build/version/logs, require0errors/0warnings. Run old DoD GroupsA→E in recorded order and collect actual Experts PASS/FAIL lines. The extra TreeReview script has deliberately defect-revealing assertions; do not count it as passed before fixing them. ChartZones requires an actual chart; Benchmark requires the correct broker symbol names, loaded1500 M5 bars and five real TF windows; rerun after history loads. Check cleanup on remove/reinit/timeframe/input changes with multiple instances and unrelated chart objects. Record data bounds/digits/point/timezone/build/hardware and repeated timing distributions. Detailed per-test run fields are attached in JSON.

### Original evidence commands — verbatim outputs


#### `python3 tools/audit/qsmc_reference_harness.py`


Exit0; Python/audit stdout, NOT native MQL:


```text

==============================================================================
QSMC v1.70 reference-model harness — OLD (repository) vs NEW (audited)
==============================================================================

--- Test_SignalLifecycle (existing MQL5 test) ---
  stable signal identity                               OLD=PASS NEW=PASS
  same-bar guard (creation candle)                     OLD=PASS NEW=PASS
  approach at first update                             OLD=FAIL NEW=PASS   <-- divergence
  touch at 220                                         OLD=FAIL NEW=PASS   <-- divergence
  no duplicate transition on same bar                  OLD=FAIL NEW=PASS   <-- divergence
  waiting confirmation next bar                        OLD=FAIL NEW=PASS   <-- divergence
  confirmation on later bar                            OLD=FAIL NEW=PASS   <-- divergence
  target completion                                    OLD=FAIL NEW=PASS   <-- divergence
  invalidation distinct from expiry                    OLD=PASS NEW=PASS
  expiry state                                         OLD=PASS NEW=PASS

--- Test_AuditSignalEdges (existing MQL5 test) ---
  approach                                             OLD=FAIL NEW=PASS   <-- divergence
  touch time                                           OLD=FAIL NEW=PASS   <-- divergence
  waiting                                              OLD=FAIL NEW=PASS   <-- divergence
  confirmation time                                    OLD=FAIL NEW=PASS   <-- divergence
  dual-hit chooses invalidation                        OLD=PASS NEW=PASS
  terminal state immutable                             OLD=PASS NEW=PASS

--- Stranded single-bar tap probe (new) ---
  far first update -> WATCHING                         OLD=PASS NEW=PASS
  single-bar tap recorded as ZONE_TOUCHED              OLD=FAIL NEW=PASS   <-- divergence
  bounce bar advances to WAITING_CONFIRMATION          OLD=FAIL NEW=PASS   <-- divergence
  tap-and-reject reaches CONFIRMED                     OLD=FAIL NEW=PASS   <-- divergence

--- Zone creation/lifecycle probe (new) ---
  creation bar must not touch its own zone             OLD=FAIL NEW=PASS   <-- divergence
  first later overlap -> TOUCHED                       OLD=FAIL NEW=PASS   <-- divergence
  second overlap -> MITIGATED                          OLD=PASS NEW=PASS
  close beyond invalidation wins over overlap          OLD=PASS NEW=PASS
  stable zone identity / duplicate suppression         OLD=PASS NEW=PASS

--- Registry capacity starvation probe (new) ---
  all-active full registry rejects (policy preserved)  OLD=PASS NEW=PASS
  all entries reach terminal state                     OLD=PASS NEW=PASS
  registry recovers after terminal entries             OLD=FAIL NEW=PASS   <-- divergence
  all-active full zone registry rejects (policy preserved) OLD=PASS NEW=PASS
  zone registry recovers after terminal entries        OLD=FAIL NEW=PASS   <-- divergence
  all-active full liquidity book rejects (policy preserved) OLD=PASS NEW=PASS
  liquidity book recovers after terminal entries       OLD=FAIL NEW=PASS   <-- divergence

--- Session PDH/PDL probe (new) ---
  prior day high                                       OLD=PASS NEW=PASS
  prior day low (must not be zero)                     OLD=FAIL NEW=PASS   <-- divergence
  prior_day_ready                                      OLD=PASS NEW=PASS
  asia session high/low                                OLD=PASS NEW=PASS
  london session high                                  OLD=PASS NEW=PASS

==============================================================================
TOTALS  OLD: 18 pass / 19 fail   NEW: 37 pass / 0 fail
==============================================================================

--- Engine replay determinism (batch vs chunked vs reset) ---
  batch == chunked incremental (identical state)         PASS
  reprocess (fresh and reset) identical                  PASS
  decision deterministic across runs                     PASS

--- Engine no-lookahead across every bar ---
  no future-dated state at any bar                       PASS

--- Engine decision outputs (NO_CLEAR/WATCH/BUY) ---
  pre-structure window -> NO_CLEAR_SETUP with reason     PASS
  ranging series -> WATCH with exact pending event       PASS
  rally series -> BUY_BIAS                               PASS
  structure+zone+liquidity biases all wired bull         PASS
  nonzero pipeline activity (signals/zones/levels)       PASS

--- MTF structure bias (causal per-frame pass) ---
  bull staircase resolves BULL                           PASS
  bear staircase resolves BEAR                           PASS
  ranging sawtooth has no structural opinion (NEUTRAL)   PASS
  too few bars -> not ready (None)                       PASS
  appending a future bar cannot change the closed-bar result PASS

--- MTF agreement/conflict across D1/H4/H1 ---
  all frames BULL -> unanimous BULL, no conflict         PASS
  D1 BULL vs H4/H1 BEAR -> conflict collapses to NEUTRAL PASS
  NEUTRAL D1 abstains -> H4/H1 BULL                      PASS
  not-ready D1 excluded -> BULL                          PASS
  all frames abstain -> NEUTRAL without conflict         PASS
  nothing ready -> NEUTRAL and evaluate reports not ready PASS

--- Decision higher-TF input + readiness census ---
  grind fixture: inconclusive local confluence (BULL,BEAR,BULL) PASS
  no higher-TF input -> level wait WATCH                 PASS
  aligned higher-TF -> BUY BIAS with +htf evidence       PASS
  contrary higher-TF -> agreement WATCH (never a bare level wait) PASS
  readiness buckets partition the active signals (n=160) PASS
  only fresh-window signals active at n=400 (expiry enforced) PASS
  zone expiry keeps capacity for fresh signals (active > 0) PASS
  census never exceeds the registry size                 PASS

--- Signal explanation payload (spec 7) ---
  every signal carries a detection reason                PASS
  equal level / FVG / OB kinds observed                  PASS
  CHoCH kind observed                                    PASS
  sweep acceptance kind observed                         PASS
  BOS kind observed on the trending staircase            PASS
  sweep rejection kind observed on the wick-pierce fixture PASS
  every detection kind has display text                  PASS
  every lifecycle state has display text                 PASS
  explanation names kind, state and level                PASS
  required confirmation follows signal direction         PASS

--- Signal transition timestamps / confirm rules ---
  event <= available, all transitions strictly after available PASS
  touch < waiting < confirmation <= termination (touch != confirmation) PASS
  current state implies its transition timestamps        PASS
  a confirmed chain exists somewhere in the fixtures     PASS
  touch is never a confirmation (states are distinct stages) PASS

--- Zone explanation payload + staged lifecycle (spec 5/7) ---
  staged: creation bar never touches its own zone        PASS
  staged: first touch stamps touch history               PASS
  staged: second touch mitigates with its own stamp      PASS
  staged: expiry is terminal with its own stamp          PASS
  staged: invalidation beats expiry (conservative order) PASS
  every zone kind has display text                       PASS
  every zone state has display text                      PASS
  explanation names kind, state, geometry and stamps     PASS
  engine zones all carry a known kind                    PASS
  engine explanations render for every zone              PASS

--- Zone transition timestamps + expiry wiring ---
  touch/mitigation/termination stamps ordered after availability PASS
  touch_count and first_touch_time always agree          PASS
  current state implies its stamps (validation == last stamp) PASS
  engine zone expiry == available + signal_expiry_bars*period PASS
  all five zone states observed across fixtures          PASS

--- Dashboard: 12 information groups (Phase 2) ---
  dashboard_build                                        PASS
  dash_12_groups                                         PASS
  dash_decision                                          PASS
  dash_contrib_sum                                       PASS
  dash_mtf                                               PASS
  dash_readiness                                         PASS
  dash_signal_counts                                     PASS
  dash_newest_first                                      PASS
  dash_structure                                         PASS
  dash_levels                                            PASS
  dash_aoi                                               PASS
  dash_regime_vp                                         PASS
  dash_determinism                                       PASS
  dash_asof                                              PASS

--- Scenario engine: spec-6 no-lookahead replay (Phase 3) ---
  scenario_lifecycle_5of5                                PASS
  scenario_tight_full                                    PASS
  scenario_truncation_no_lookahead                       PASS
  scenario_out_of_range_fails                            PASS

--- Integration: indicator-shell pipeline over synth(160) (Phase 3) ---
  integration_causal_timestamps                          PASS
  integration_asof_monotonic                             PASS
  integration_render_determinism                         PASS
  integration_render_nonempty                            PASS

--- SMT peer divergence: spec-8 Compare guards (Phase 5) ---
  smt_available_aligned                                  PASS
  smt_bullish_divergence                                 PASS
  smt_primary_change_exact                               PASS
  smt_peer_change_exact                                  PASS
  smt_event_time_primary_last                            PASS
  smt_bearish_divergence                                 PASS
  smt_unavailable_no_peer                                PASS
  smt_unavailable_time_mismatch                          PASS
  smt_unavailable_short_peer                             PASS
  smt_unavailable_short_primary                          PASS
  smt_unavailable_zero_anchor                            PASS

--- Prior day: M-7 no-sentinel + PDH sweep signal (Phase 5) ---
  m7_phaseA_engine_keeps_zero                            PASS
  m7_phaseA_no_pdh_signals                               PASS
  m7_session_flag_false_no_prior_day                     PASS
  m7_phaseB_engine_pdh_oracle                            PASS
  m7_phaseB_pdh_sweep_signal                             PASS
  m7_session_ready_with_oracle                           PASS

--- V170 subsystems: auction/wyckoff/delta/nodes/profile/tree (Phase 6) ---
  auction_unknown_over_range                             PASS
  auction_balance_within_max                             PASS
  auction_imbalance_up                                   PASS
  auction_imbalance_down                                 PASS
  auction_guard_n_le_window                              PASS
  wyckoff_spring_C_accum                                 PASS
  wyckoff_upthrust_C_dist                                PASS
  wyckoff_up_D_accum                                     PASS
  wyckoff_down_D_dist                                    PASS
  wyckoff_high_range_B_dist                              PASS
  wyckoff_low_range_B_accum                              PASS
  wyckoff_mid_range_A                                    PASS
  wyckoff_guard                                          PASS
  delta_exact_values                                     PASS
  delta_zero_range_bar_skipped                           PASS
  delta_guard_bounds                                     PASS
  timecycles_hour_means                                  PASS
  timecycles_empty_hour                                  PASS
  nodes_single_bin_exact                                 PASS
  nodes_guard                                            PASS
  nodes_hvn_lvn_diverge                                  PASS
  nodes_clamp_at_high                                    PASS
  mo_not_ready_single_day                                PASS
  mo_midnight_open_two_day                               PASS
  context_avwap_and_killzone                             PASS
  context_outside_window                                 PASS
  context_guard                                          PASS
  smcx_features_exact                                    PASS
  smcx_guard                                             PASS
  confluence_weighted_vote                               PASS
  confluence_tie_neutral                                 PASS
  confluence_all_neutral_guard                           PASS
  narrative_full_bull                                    PASS
  narrative_neutral_near_zone                            PASS
  fund_fresh_clamp_and_oi                                PASS
  fund_stale_rejected                                    PASS
  fund_no_data_guard                                     PASS
  strong_clamped_full                                    PASS
  strong_retest_penalty                                  PASS
  strong_threshold                                       PASS
  volume_profile_exact_value_area                        PASS
  volume_profile_guard                                   PASS
  tree_bull_strong                                       PASS
  tree_bull_threshold                                    PASS
  tree_neutral_tie                                       PASS
  tree_bear                                              PASS

--- V170 composite evaluate end-to-end (Phase 7) ---
  guard_n_19_invalid                                     PASS
  valid_snapshot                                         PASS
  sessions_no_prior_day_sentinels                        PASS
  sessions_london_only_high_low                          PASS
  regime_unknown_small_n                                 PASS
  auction_guard_n_eq_window                              PASS
  wyckoff_guard_window_40                                PASS
  delta_staircase_values                                 PASS
  smt_no_peer_zeroed                                     PASS
  hours_two_buckets                                      PASS
  nodes_poc_hvn_lvn                                      PASS
  profile_valid_same_poc                                 PASS
  decision_assembled                                     PASS
  midnight_not_ready_single_day                          PASS
  context_killzone_hour9_avwap                           PASS
  features_staircase_values                              PASS
  confluence_full_bull                                   PASS
  tree_bull_score_3                                      PASS
  strength_partial_0375                                  PASS
  narrative_exact                                        PASS
  smt_peer_identical_no_divergence                       PASS

--- Integrity non-overlap detection (L-2, Phase 9) ---
  repeated_unchanged                                     PASS
  new_closed_bar                                         PASS
  old_edit_detected                                      PASS
  rewind_detected                                        PASS
  weekend_closure_accepted                               PASS
  missing_intraday_detected                              PASS
  l2_nonoverlap_grid_break                               PASS
  l2_aligned_slide_silent                                PASS
  l2_unseen_window_hole                                  PASS

--- Server-day boundary under fractional offset (L-4, Phase 9) ---
  helper_day_start                                       PASS
  helper_server_hour                                     PASS
  pdh_pdl_server_boundary                                PASS
  session_asia_only                                      PASS
  mo_server_midnight                                     PASS
  context_avwap_excludes_yesterday                       PASS

==============================================================================
ENGINE TOTALS: 179 pass / 0 fail
==============================================================================

```

stderr: (empty)


#### `python3 tools/audit/mql5_static_check.py`


Exit0; Python/audit stdout, NOT native MQL:


```text

files=73  defs=240  arity-checked=1186  ambiguous-skipped=123  fails=0
  SKIP  Include/QSMC/QSMC_SvpDashboard.mqh:88: Decide ambiguous [(0, 1), (2, 2)]
  SKIP  Include/QSMC/QSMC_SvpDashboard.mqh:92: StructureBias ambiguous [(0, 0), (5, 5)]
  SKIP  Include/QSMC/QSMC_SvpDashboard.mqh:96: StructureBias ambiguous [(0, 0), (5, 5)]
  SKIP  Include/QSMC/QSMC_SvpEngine.mqh:84: Get ambiguous [(0, 0), (1, 1), (3, 3)]
  SKIP  Include/QSMC/QSMC_SvpEngine.mqh:85: Get ambiguous [(0, 0), (1, 1), (3, 3)]
  SKIP  Include/QSMC/QSMC_SvpEngine.mqh:86: Get ambiguous [(0, 0), (1, 1), (3, 3)]
  SKIP  Include/QSMC/QSMC_SvpEngine.mqh:93: Get ambiguous [(0, 0), (1, 1), (3, 3)]
  SKIP  Include/QSMC/QSMC_SvpEngine.mqh:113: Add ambiguous [(4, 5), (7, 8)]
  SKIP  Include/QSMC/QSMC_SvpEngine.mqh:120: Get ambiguous [(0, 0), (1, 1), (3, 3)]
  SKIP  Include/QSMC/QSMC_SvpEngine.mqh:124: Add ambiguous [(4, 5), (7, 8)]

```

stderr: (empty)



## 10. Prioritized development / quality gates / open questions

1. **Confirm MIG-AUTHORITY A/B**. RecommendedA preserves existing final analytical policy; prior historical authority is evidence but not permission to silently alter a new release contract.
2. Test-first evidence repairs (type schema/arrays, closed-prefix/schema-consistent integration, native numeric fixtures), then isolated liquidity retention, timestamp/reset and all input/finite/bounds checks. Each independent fix group gets its own successful commit and recorded red/green evidence.
3. Implement SAnalysisSnapshot according to the confirmed contract; separate registry causal state from immutable published view, build once per evaluation and freeze before presentation/journal. Registry uses the same evaluation price/OHLC/identity and publishes its transition state into that builder, not a cyclic reconstruction from UI output. Decide whether this satisfies the requested registry-consumer boundary before changing class ownership.
4. Fix distances, retreat revalidation, evidence age/eligibility, snapshot validity and HTF retries. Confirmed events remain explicitly NOT SCORED unless a separately approved analytical rule replaces that compatibility policy. Suppress initialization/replay/late-history alerts.
5. Snapshot-only incremental chart/dashboard/narrative, unique ownership, capped objects, relevance ordering, background/DPI/corner/collapsible details. Render supported FVG/OB/structure/liquidity/session/profile fields; do not invent Breaker/IFVG/propulsion classification or claim true volume-at-price/delta from OHLC proxies.
6. Optional append-only versioned scenario journal (disabled by safe default), bounded rotation, stable evaluation IDs, schema/performance counters; no excessive tick I/O. Journaling currently absent, not described as implemented.
7. GMT/DST and historical server-offset data contract before changing session meaning; midnight-open price/percent/ATR facts only when ready; calibration is versioned touch/rejection/break/mitigation descriptive counts, not confidence claims. Unsupported classifications remain unavailable until causally specified/tested.
8. Native all-unit compile/test/visual/replay/1500-bar targets. No downgrade of performance thresholds or native gates. Only after closure bump SVP_VERSION/#property version and publish1.80/presets; until then production remains1.70.

Open policy questions: authoritative scenario (A/B); strict registry/snapshot ownership boundary; current evidence vs historical context votes; new ATR default vs explicit opt-in; exact retreat definition; HTF conflict veto vs abstention; broker symbol/timezone/DST history; retained COMPLETED as analytical TARGET_VISITED compatibility state vs replacing enum; unsupported advanced zone semantics. Do not guess a scored confirmation weight or a calibration confidence percentage.

**Status:** Phase1 evidence prepared; production fixes NOT STARTED because of the explicit S1 architecture confirmation gate. Compilation, native tests, chart cleanup/DPI, full shell determinism, canonical snapshot consistency, real-symbol performance are UNVERIFIED/NOT IMPLEMENTED, not passed. All legacy14 input declarations/defaults unchanged. No release/version bump, presets, journal, or advanced detector is falsely claimed.

Commit discipline: this audit/doc set is one independent logical group. Exact successful audit commit/branch/clean status are reported after git operations, not predicted inside this self-referential artifact. No push/PR is claimed. Re-run `python3 tools/audit/review_v180.py` to regenerate current-source evidence; read baseline/hash/phase fields before comparing runs.

See `QSMC_v1.80_Definition_of_Done.md`, `QSMC_v1.80_Architecture.md` and root CHANGELOG for planned—not released—work.
