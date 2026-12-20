# QSMC v1.70 — independent module-tree and decision-tree engineering review

**Review date:** 2026-12-20. **Source:** `hamzasekmane/pio`, branch `arena/dea643d7-pio`, baseline `519ea1f60ec2106d193b2496254f531e891bb2d1`.

**Review only:** no production file was modified. New artifacts are this report, `tools/audit/tree_review.py`, `tools/audit/tree_review.json`, and two native diagnostic scripts under `Scripts/QSMC/`. Proposed fixes below are **not implemented**.

## 1. Verdict and evidence rules

## **WORKS WITH DEFECTS**

This means that the dependency graph resolves, a real closed-bar engine exists, and the two isolated scalar decision functions execute consistently over their legal finite input domains. It does **not** mean the complete indicator, native tests, chart lifecycle, broker-symbol behavior, or trading usefulness have passed acceptance. Full native operational reliability **CANNOT BE DETERMINED** from this environment.

Five deciding reasons:

1. **VERIFIED — real executable core, not just an architectural diagram.** The indicator closure is 33 files (32 headers + one entry point), with no include cycles/unresolved includes. Actual scalar Tree and Assemble source bodies were compiled in an isolated C++ compatibility adapter and evaluated on all 54 / 81 legal input vectors. This is stronger than a second handwritten Python formula but is **not MetaEditor execution**. Evidence: JSON `graph`, `scalar_source_adapter`, `tree`.
2. **REFUTED — the requested single end-to-end decision-tree architecture does not exist as described.** There is no `CSvpTree`, `Dump`, or `SVP_F_*` layer. `QSMC_Tree::Decide` writes `LatestV170.tree_bias`; the dashboard instead calls `Engine.Decide` / `QSMC_Decision::Assemble`, and signal lifecycle is independent of both. Evidence: `QSMC_SvpTree.mqh:4–7`, `QSMC_SvpV170.mqh:25`, `QSMC_SvpDashboard.mqh:88`, `QSMC_SvpEngine.mqh:113–128,140–189` (paths below use `Include/QSMC/` unless stated otherwise).
3. **VERIFIED — state/data defects can change or suppress output.** Reversed liquidity compaction loses active levels; the same-count gate can skip a new closed bar; historical corrections outside the 96-bar tail can leave old state unlike a fresh replay. Evidence: D01–D03; source predicate evaluation and reproduced model history correction in JSON `reproductions`.
4. **VERIFIED — user-facing numbers and explanations are inconsistent in specific cases.** Invalidation `dist` is a trigger distance and is stale after confirmation; last-event zone/liquidity biases outlive their active objects; the confirmation text is not state-aware. Evidence: D04–D07; controlled and history-derived scenarios recorded below.
5. **UNVERIFIED native acceptance, and REFUTED equivalence of the existing Python port to the full source pipeline.** No MetaTrader/MetaEditor runtime was found by the recorded environment probe. The existing harness passes but its integration fixture uses future dashboard prices, stubs the profile, and the unadapted V170-to-dashboard model raises `KeyError('valid')`. Five of ten source-scalar mutations survive its assertions. Evidence: D10–D11, JSON command logs / mutation records.

### Labels

- **VERIFIED**: the precise stated source fact, finite-domain result, or reproduced result has evidence. A source/model result is not promoted to a native result.
- **REFUTED**: a named hypothesis is contradicted by source/data/scenario evidence.
- **UNVERIFIED**: necessary execution/data are missing. No fabricated timings, PASS lines, symbol digits, or numeric native comparisons are supplied.

`WORKS WITH DEFECTS` is the engineering review verdict, **not approval for live trading**. The user's earlier 0-error/0-warning indicator compile is an external observation of that compiled entry point, not proof that all test scripts compile or that this review's new scripts have run.

### Verdict matrix

| Criterion / hypothesis | Method | Result | Evidence |
|---|---|---|---|
| Includes resolve; dependency graph is acyclic | Parse every `.mqh/.mq5` include, resolve quoted/angle paths, DFS | VERIFIED | JSON `graph.cycles=[]`, `unresolved_includes=[]` |
| Header guards exist, match, and are unique | `#ifndef/#define/#endif` inventory | VERIFIED | JSON `graph.guards`, `duplicate_guards={}` |
| Intended strict layering holds | Explicit review layer policy and edge comparison | REFUTED | Three upward edges, §2 |
| Every included detector/context module contributes to output | Namespace-call inventory + actual field reads | REFUTED | Fund is included but not called in live closure; Tree output does not govern dashboard |
| No executable trading APIs / OnTick | Raw whole tracked-repo grep, then comment/string-stripped scan of all current MQL sources | VERIFIED, scoped to executable MQL | JSON `analysis_only.executable_MQL5_hits=[]`; raw documentary hits retained |
| No literal occurrence anywhere in the repo | Same raw grep | REFUTED as a literal claim | README/docs state “no OrderSend”; Replay.Position is a cursor, not a broker position API |
| One canonical Tree → signal/dashboard path | Trace assignments and reads | REFUTED | V170:25 vs Dashboard:88; Engine:113–128 |
| Scalar tree legal domain terminates/exhausts | Compile actual scalar bodies; enumerate 54 vectors | VERIFIED for stated domain | No uncovered vectors; all three outputs reached |
| Tree directional monotonicity and mirror symmetry | 162 exhaustive increasing pairs; 10,000 seeded random trials; all mirrors | VERIFIED for finite tree domain | Zero counterexamples; not a claim about the whole stateful engine |
| Same history → same full native indicator output | Requires native shell/MTF/chart replay | UNVERIFIED | No native runtime; object names intentionally use a microsecond prefix |
| Same history → same model engine state batch vs one bar at a time | Deep state comparison on 400 bars | VERIFIED model only | JSON `reproductions.replay_equivalence.equal=true` |
| Historical correction handled like a fresh attach | Edit old bar, keep tail/end unchanged, compare states | REFUTED in model; source reset gap verified | JSON `old_history_edit`; Indicator:54–56; Buffer:11–15 |
| Six reported dashboard anomalies understood | Source trace + controlled/model cases | VERIFIED / REFUTED per hypothesis | §5; no live screenshot dataset replay claimed |
| Printed decision path fully explains 20 calls; WAIT gives all failing values | Record 20 cases; inspect rendered fields | REFUTED | No production tree-path renderer; §6 and JSON scenarios |
| Every harness expectation numerically agrees with native MQL5 | Per-expectation inventory | UNVERIFIED for all 216 | JSON `harness_expectations`, native result and numeric comparison null |
| Native 1500 M5-bar XAUUSD/BTCUSD stage timing | New `Benchmark_TreeReview.mq5` | UNVERIFIED | No runtime/feed; `native_benchmarks.*.ms_per_stage=null` |
| No chart leak after removal / timeframe change | Inspect OnInit/OnDeinit and prefix ownership; native test required | UNVERIFIED runtime; cleanup path VERIFIED | Indicator:40–44; Chart:19,37; existing Test_ChartZones |

## 2. Part A — actual module / dependency tree

### 2.1 Scope correction, graph construction, and layers

**VERIFIED:** the baseline has **37 headers, one indicator, and 33 test scripts**. “33 files” describes the indicator's transitive compilation closure, not the whole repository. This review adds `Test_TreeReview.mq5` and `Benchmark_TreeReview.mq5`, bringing the scan to **73 MQL files (37 + 1 + 35)**. Evidence: JSON `counts`, `graph.indicator_closure`, native inventory.

**VERIFIED source inventory:** `python3 tools/audit/tree_review.py` constructs an adjacency list for **all 73 MQL files**, extracts source line evidence for every include, computes closure/cycles, inventories explicit namespace calls, globals, structs/classes, and `ArrayResize` sites. Full results are in JSON; the readable module adjacency and real include Mermaid graph are appended below. Include arrows mean **includes**, not runtime execution.

**VERIFIED under an explicit architectural policy:** layer ranks are Types/Math/Buffer=0; core/data/helpers=1; detectors=2; context=3; confluence/tree/decision=4; narrative/dashboard/chart=5; aggregate orchestration=6; entry/test programs=7. Engine, V170 and Scenario need the additional orchestration layer: forcing V170 into a pure context layer would conceal that it also assembles decisions and narrative. The complete file-to-layer assignment is in JSON and the appendix.

The three upward edges under this policy are:

- `QSMC_SvpLiquidity.mqh:4` includes Session (detector → context, for shared PriorDay).
- `QSMC_SvpDashboard.mqh:6` includes Engine (presentation → mutable orchestrator).
- `QSMC_SvpDashboard.mqh:8` includes V170 (presentation → aggregate orchestrator).

These are **VERIFIED coupling/inversion facts**, not proof of a runtime cycle. All includes resolve; no include cycles or duplicated guards were found.

### 2.2 Included, executed, useful, and dormant are different

**VERIFIED:**

- `QSMC_SvpFund.mqh` is included by V170 at line 18 but `QSMC_Fund::Evaluate` is not called anywhere in the live indicator closure. The optional Fund test in `Test_AdvancedSelfTest.mq5:11` does not wire Fund into the indicator.
- Fast, Metrics, Replay, Scenario and SymbolProxy are **outside** the live indicator closure. They are helper/test facilities, not secretly active stages. Evidence: JSON `graph.outside_indicator_closure` and their test include/call sites.
- Tree, Confluence and Narrative **do run** inside V170:25, but that alone does not make them final decision inputs. Dashboard:163–168 consumes regime/profile, not `tree_bias` or `narrative`. Delta, SMT, auction, Wyckoff, midnight open, time buckets, features and strength mostly remain snapshot diagnostics, not score voters.
- The module Math/Types includes are necessary schema/helper dependencies; “never called” is not a meaningful dead-code verdict for a types header.
- All explicit `QSMC_*::function` call sites have an include path to their provider. There are 29 such calls through **transitive**, rather than direct, includes across source + tests; the locations are in JSON `namespace_calls_via_transitive_includes`. This is hidden include coupling, not an unresolved symbol proof. Example: `Test_AdvancedSelfTest` reaches optional helpers transitively through V170, and the new benchmark intentionally includes the aggregate header for its component diagnostics.

**UNVERIFIED:** general member-call/overload resolution, ABI correctness, and all compilation units' native validity. The regex inventory does not establish those. The existing approximate checker even allows a nonexistent built-in field (§8).

### 2.3 Responsibilities

**VERIFIED source responsibilities (not runtime quality claims):**

- Chart owns `ObjectCreate/ObjectMove/ObjectSet*/ObjectsDeleteAll` (`QSMC_SvpChart.mqh:20–37`). No price detector calls the chart object API. No single production module was found that performs raw price detection **and** scoring **and** chart drawing.
- Engine orchestrates detectors, mutates three registries, latches biases, and implements decision/explanation policy (`QSMC_SvpEngine.mqh:107–189`): several responsibilities are concentrated in one class, though it remains free of chart drawing.
- V170 orchestrates context, three distinct opinion mechanisms, strength and narrative in one long function (`:25`). This makes failure boundaries and independent stage tests harder to inspect.
- Dashboard is not merely a string renderer. Build recomputes Engine.Decide, ATR, readiness, AOI distance/score and collections before Render formats them (`:80–169`). Its comment “already exists — no new analysis” needs that qualification.
- SignalRegistry contains lifecycle transitions **and** text explanations (`:7–51,70–95`). They share the confirmation rule concept but are not dynamically linked; the text can become misleading for a confirmed signal.

### 2.4 Shared state, writers/readers and ordering

**VERIFIED source references:** the exhaustive line inventory is JSON `entry_global_references`. Inputs are read-only user settings. None of these globals is a process-wide singleton across separate indicator instances; the terminal's Comment area and chart object namespace are externally shared resources.

| Global / owned state | Writer(s) | Reader(s) / effect | Evidence |
|---|---|---|---|
| `Dummy[]` | Terminal via `SetIndexBuffer` binding; source never fills signal values | DRAW_NONE indicator buffer; not a signal transport | Indicator:15,43; properties:2–5 |
| `Integrity` | Constructor, `Observe`, its internal Reset/SaveTail | Shell reads replay flag; may reset Engine | Indicator:56; Buffer:5–16 |
| `Engine` | Constructor/Reset; Process mutates registries/swings/biases/asof | V170, Decide, Dashboard, chart loops | Indicator:56–142; Engine:49–68,107–189 |
| `LatestV170` | `QSMC_V170::Evaluate` output; only valid cleared on early failure | Dashboard reads sessions/regime/profile | Indicator:99–100,105; V170:25; Dashboard:139–168 |
| `LatestMTF` | Evaluate5 | `LatestDecision`, Dashboard Build | Indicator:80,101,105 |
| `LatestDecision` | Engine.Decide | **No subsequent consumer in this source**; Dashboard recomputes | Indicator:33,101 vs Dashboard:88 |
| `LatestDashboard` | Assignment after successful Build | **No subsequent reader**; Comment/alert use local `dsh` | Indicator:35,106–111 |
| `g_last_dash_output` | Initial -1; set after render | Suppresses first alert; compares output-code changes | Indicator:36,108–111 |
| `NoPeerRates[]` | Never filled: deliberately empty | No-peer V170 branch | Indicator:37,100 |
| `PeerRates[]` | No writes after declaration | **Unused global**; actual peer data are local `pr/peer_tail` | Indicator:38,94–96 |
| `ChartObjects` | Prefix in OnInit; Clear/Draw calls; OnDeinit Clear | Chart object namespace, not decision math | Indicator:39–44,115–142 |
| Engine signal/zone/liquidity arrays, seq IDs, last time | Register/Add/Update/Process/Decay/Reset | readiness, scoring latches, dashboard, drawing | Engine:34–60,113–129; registry modules |

**VERIFIED order dependencies:**

1. Swings are confirmed and levels installed **before** break/sweep evaluation on that bar (Engine:113–120). Moving installation afterward delays recognition. ConfirmSwing's right window limits its read horizon to the processed bar for valid nonnegative parameters (Core:7).
2. Equal-level events write liquidity bias first, sweeps can overwrite it, and PDH/PDL tests write it afterward (Engine:113,120,122). Last matching writer wins. Reordering changes the vote even if event counts remain identical.
3. FVG detection precedes OB detection; OB is the last zone-bias writer if both register successfully (Engine:124–125). This order is policy, not a commutative fact reduction.
4. Detection/Register happens before lifecycle Update. Creation-bar guards prevent self-touch. Moving Update before registration also changes capacity reclamation timing at full registries (Engine:124–128; Zones:45–48; SignalRegistry:64,72).
5. Zone decay precedes Dashboard AOI scoring. Computing Dashboard before decay/Process yields stale geometry/strength/state (Engine:127; Dashboard:158).
6. MTF and V170 are refreshed only after `did_process`; Dashboard must follow both for that bar (Indicator:66–111). Fetch failures are not retried within the same count-gated bar.
7. Decisions and signal lifecycle do not form a feedback loop: registering/confirming signals does not add votes to Assemble (Engine:113–128 vs :146).

These statements are verified from explicit writes and consumers, not an assertion that arbitrary stage permutations have been native-tested.

### 2.5 Ownership and lifecycle

**VERIFIED source:** no heap `new`, file handles, indicator handles, timers, or OnInit-created trading resources are used by the production entry point. The global class constructors run before OnInit; OnInit sets a prefix and binds the terminal-managed Dummy buffer. Registry/tail arrays are owned by those class instances. They are not manually created with `new` in OnInit.

| Resource | Acquisition / ownership | Cleanup path | What is actually established |
|---|---|---|---|
| Dummy indicator buffer | OnInit SetIndexBuffer, terminal ownership | Terminal detachment/reinit | Binding present; native release UNVERIFIED |
| Engine registries (128 signals / 256 zones / 256 liquidity), integrity tail 96 | Constructors `ArrayResize` | Runtime-owned dynamic arrays on instance teardown; Clear resets counts on Engine.Reset | Bounded logical storage VERIFIED; native memory leak/fragmentation UNVERIFIED |
| Local CopyRates/stamps/TF/tail/peer arrays | OnCalculate dynamic arrays | MQL scope teardown | Source lifetime VERIFIED; native allocation cost UNVERIFIED |
| Prefixed rectangles/trend lines | Chart DrawZone/DrawLevel in OnCalculate, **not OnInit** | Clear before redraw; OnDeinit Clear | Intended per-instance prefix/deletion path VERIFIED; actual prefix uniqueness and queue/render/deletion success UNVERIFIED |
| Comment dashboard | OnCalculate Comment | OnDeinit Comment("") | Global chart comment can be overwritten/cleared by another instance; ownership not isolated |

Indicator:40–44 sets `QSMC170_<ChartID>_<GetMicrosecondCount>_` before validation, preventing a rejected input set from using the default broad prefix. Chart:37 guards against empty-prefix deletion. **UNVERIFIED:** zero remaining objects after actual removal/timeframe change; ObjectSet/Move/Clear return statuses are not all checked. `Test_ChartZones.mq5` checks created objects and different-prefix cleanup but does not itself drive a real indicator timeframe reinitialization or prove that two actual OnInit calls generate different prefixes. ChartID plus a microsecond counter is an ownership naming strategy, not an executed uniqueness proof here. This review does not mark that lifecycle test as passed.

### 2.6 One-bar dataflow and structs

**VERIFIED exact source call order (successful processing path):**

```mermaid
flowchart TD
  A[OnCalculate] --> B{enough bars and count gate passes?}
  B -->|no| RET[return without processing]
  B -->|yes| C[CopyRates chronological; drop forming bar]
  C --> D[QSMC_BarStamp array -> Integrity.Observe]
  D --> E{replay requested?}
  E -->|yes| RESET[Engine.Reset]
  RESET --> F[Engine.Process]
  E -->|no| F
  F --> F1[ConfirmSwing / ClassifySwing; add equal levels]
  F1 --> F2[EvaluateBreaks / register structure]
  F2 --> F3[LiquidityBook.Process / register sweeps]
  F3 --> F4[PriorDay PDH-PDL / register rejection]
  F4 --> F5[DetectFVG then DetectOB / add zones + signals]
  F5 --> F6[Zones.Update then Decay then Signals.Update]
  F6 --> F7[commit last_processed]
  F7 --> G{did_process?}
  G -->|yes| H[Copy 5 closed TF windows -> MTF.Evaluate5]
  H --> I[copy closed tail + optional peer -> V170.Evaluate]
  I --> J[Engine.Decide -> LatestDecision unused]
  J --> K[Dashboard.Build calls Engine.Decide again]
  K --> L[Dashboard.Render -> Comment / optional Alert]
  G -->|no| DRAW[optional chart clear / retained history / live AOIs / active liquidity / PDH-PDL]
  L --> DRAW
  DRAW --> END[ChartRedraw / return rates_total]
```

V170's **source order at line 25** is: ATR_SMA → Session.Build → Regime.Detect → Auction.Classify → Wyckoff.Detect → Delta.Estimate → optional SMT.Compare/explicit no-peer clear → TimeCycles.Build → Nodes.Build → VolumeProfile.Build → Decision.Assemble(HTF=NEUTRAL) → MO.Get → Context.Evaluate → SmcX.Extract → Confluence.Evaluate → Tree.Decide → Strong.Score → Narrative.Build → valid=true. Several stage return values are ignored; global valid does not mean all subcontexts are ready.

| Transition / I/O | Struct(s) and fields |
|---|---|
| Chart input → source snapshot | `MqlRates[]` OHLC/time/tick/real volume/spread; `QSMC_BarStamp[]` same mapped fields; `QSMC_EngineParams` eight controls |
| Swing/core → engine | `QSMC_Swing`; `QSMC_StructureEvidence` containing high/low/selected `QSMC_Structure` |
| Engine collections | `QSMC_LiquidityLevel`, `QSMC_Zone`, `QSMC_Signal`; lifecycle timestamps and IDs |
| Multi-frame aggregation | `QSMC_MTFLevel` ×5 → `QSMC_MTFSnapshot` (bias/conflict/asof) |
| V170 context | `QSMC_SessionLevels`, `QSMC_WyckoffResult`, `QSMC_DeltaResult`, `QSMC_SMTResult`, `QSMC_TimeBucket[24]`, `QSMC_NodeResult`, `QSMC_VolumeProfile`, `QSMC_MOResult`, `QSMC_ContextResult`, `QSMC_Features` |
| Scalar opinions | `QSMC_Confluence`, `QSMC_TreeInput` → tree bias/score; `QSMC_DecisionState`; `QSMC_V170Snapshot` aggregates context and opinions |
| Dashboard inputs/output | Engine, `QSMC_MTFSnapshot`, `QSMC_V170Snapshot`, closed tail, ATRPeriod → `QSMC_DashboardSnapshot`, including `QSMC_Readiness`, `QSMC_AOIResult` fields → text |
| Dormant/test facilities | `QSMC_FundSnapshot/Result`, `QSMC_Health`, `QSMC_ScenarioStep/Expectation/Result`; not production-bar inputs |

Evidence: Types:20–29, Engine:15,25, Dashboard:16–45, V170:23, MTF:10–13; the **complete per-file struct/class inventory** is JSON `module_source_inventory`.

### 2.7 Determinism and validity boundaries

| Property | Status / evidence |
|---|---|
| Pure scalar Tree/Assemble have no clock/state/allocation dependency | VERIFIED source bodies + 54/81-vector adapter |
| Engine batch vs exact one-prefix-at-a-time final state on synth 400 | VERIFIED in model, deep fields compared; native UNVERIFIED |
| Complete rendered string / object identity reproducible byte-for-byte | REFUTED as stated: object prefix uses microseconds; `_Digits` affects strings. Meaningful geometry can still be stable after normalizing ownership names; native UNVERIFIED |
| Production input ordering | VERIFIED caller sets `ArraySetAsSeries(r,false)`; no random sort. Caller contract is chronological bars; Process itself does not validate all timestamps/count bounds |
| Floating comparison policy | VERIFIED: Core strict `>=/<=` rejects tied pivots; equal-level tolerance is configurable; Register dedup uses exact `level==level`; bin tie chooses first/lower index; see Core:7–8, Registry:64, Nodes:7, VolumeProfile:7 |
| Locals used as four tree inputs set first on success | VERIFIED V170:25 assignments; globals/engine constructor initialize biases. No `SVP_F_*` facts exist |
| Every public struct member always initialized | UNVERIFIED as a universal claim. DetectFVG/OB fill only the output fields consumed by Engine.Add, not all lifecycle members. Dashboard fills counts and used string slots, not every unused array slot |
| Failed context safe to render | REFUTED as a general contract: Evaluate clears only valid before early return; caller/Build do not gate on valid (D09) |
| NaN / invalid enum / invalid dimensions safely rejected | UNVERIFIED native behavior; VERIFIED absence of `MathIsValidNumber` guards and comprehensive input validation. Scalar proof covers legal enums only; NaN is not a legal enum fact |
| Real broker history/platform replay equivalence | UNVERIFIED; source same-count/reset defects preclude a universal pass |

### 2.8 Cost and allocation review — not substituted timings

**VERIFIED static upper-bound assessment** from loops/call sites, **not measured milliseconds**. Symbols: H=loaded chart history, T=V170 tail (612 M5 bars at defaults), K=MTF window (120 closed/frame), W=swing/lookback width, Z≤256/S≤128/L≤256 registries, B=histogram bins (32), C=chart objects, E=scenario expectations. Bounds treat user-supplied window sizes as variable. Fixed-capacity terms remain important constants. All module rows below run **zero times on an ordinary skipped tick**; only the shell gate runs O(1). This optimization can also incorrectly skip new bars (D02).

| Module (QSMC_ prefix omitted) | Work when invoked / live cadence | Allocation / source evidence |
|---|---|---|
| Types | schema only | none, Types:1–30 |
| Math | ATR O(period); Percentile O(n log n); helpers O(1) | Percentile temp n at Math:18; not live-called by V170; ATR:17 |
| Buffer | usual Observe O(96); nonoverlap path can scan H; ring Push O(1) | tail 96 at :9; ring Init at :17 |
| SignalRegistry | Register/dedup/compact O(S); Update O(S) per processed bar | preallocate128 at :62; no per-bar resize |
| SvpCore | ConfirmSwing O(W), break/classification O(1) | no allocation; :7–12 |
| SvpLiquidity | book Add O(L), each Process O(1), whole book O(L); PriorDay worst O(H) | book256 at :17; Session scan :13–22 |
| SvpZones | FVG O(1), OB O(W); Add/Update O(Z) | preallocate256 :38; detect :52–54 |
| SvpTemporalOB | AgeWeight/Apply O(1); Engine decay loop O(Z) | no resize :7; Zones:42 loops over **all retained** zones |
| SvpEngine | new-bar call O(H+W+L+Z+S), including scan to first unprocessed; initial batch worst O(H²+H(W+L+Z+S)) | no own resize :107–132; subarrays owned; repeated PriorDay can bound closer to bars/day on regular M5 data |
| SvpSession | Build/PriorDay worst O(T) per call | no allocation :13–26 |
| SvpMTF | five frames O(5KW) per processed chart bar | local lv[5], no resize :19–93 |
| SvpRegime | O(recent+baseline), defaults8+32 | no allocation :7 |
| SvpAuction | O(window), default 20 | no allocation :7 |
| SvpWyckoff | O(window), default 40 | no allocation :8 |
| SvpDelta | O(count), default 20 | no allocation :6 |
| SvpSMT | O(peer length) scan when enabled; lookback return arithmetic O(1) | no allocation :6; live peer CopyRates is in shell |
| SvpTimeCycles | O(T+24) | ArrayResize24 :6; passed fixed hours[24] behavior not independently native-verified |
| SvpNodes | O(T+B) | histogram B :7 |
| SvpVolumeProfile | O(T+B), value-area expansion ≤B−1 | histogram B :7 |
| SvpMO | O(T) backward scan | no allocation :6 |
| SvpCtx | O(T) anchored VWAP scan | no allocation :6 |
| SvpSmcX | O(min(50,T)) | temp ranges ≤50 :7 |
| SvpConfluence | O(fact count), fixed 3 live | no allocation :7; arrays allocated by V170 |
| SvpTree | O(1) | no allocation :7 |
| SvpDecision | O(1) Assemble; Engine.Decide fallback may scan S | no allocation :10; Engine:140–189 |
| SvpStrong | O(1) | no allocation :7 |
| SvpNarrative | O(output characters) | string concatenation :7 |
| SvpAOI | O(Z), nearest by distance then computes score; **not max-score search** | no allocation :7 |
| SvpV170 | O(T+B) with fixed detector windows; excludes optional peer acquisition | two 3-element arrays :25; children allocate as above |
| SvpDashboard | O(S+L+Z+ATRPeriod+text length) | copies Z zones :78; dynamic strings :80–215 |
| SvpChart | O(C) queued object work; synchronous queries/deletes may wait for chart queue | chart resources rather than ArrayResize :20–37; no measured UI bound |
| SvpFund | O(1), not live-called | none :7 |
| SvpFast | FirstUnprocessed O(H), Commit O(1), test-only | none :4 |
| SvpReplay | O(1) Next / O(H) complete traversal, test-only | none :4 |
| SvpMetrics | O(1) counters / O(n) Normalize, test-only | Normalize output n :7 |
| SvpScenario | worst O(H²+HE+H(W+L+Z+S)) via prefixes and expectations, test-only | rates H at :29; touched E at :36 |
| SymbolProxy | O(candidate count), test-only | no own resize :5 |
| Indicator entry | normal skipped tick O(1); processed bar at least O(H), plus engine/MTF/V170/dashboard/chart | CopyRates + stamps H :54–55; five K windows :69–79; tail T :85; optional peer H :94–96 |

**VERIFIED allocation assessment:** the live engine bar loop does not `ArrayResize` its registries per bar; constructors reserve fixed capacities. The shell creates new local arrays on each non-skipped OnCalculate, and V170/Dashboard allocate small or bounded temporaries once per such call. Nodes and VolumeProfile each rebuild their own histogram. Source ArrayResize line lists for every module are in JSON, not inferred from wall-clock timing.

**UNVERIFIED native timing table:**

| Symbol | Required bars | Native digits/point | Acquire / Engine / MTF / V170 / Dashboard / Chart ms |
|---|---:|---|---|
| XAUUSD | 1500 closed M5 | UNVERIFIED | UNVERIFIED (null, not zero) |
| BTCUSD | 1500 closed M5 | UNVERIFIED | UNVERIFIED (null, not zero) |

`Benchmark_TreeReview.mq5` uses `GetMicrosecondCount`, real `CopyRates(symbol,M5,1,1500,...)`, broker point/digits/currency, actual five-frame acquisition, engine bootstrap/prefix replay, V170612, Dashboard Build/Render and selected context component timers. It prints missing history as UNVERIFIED and must be rerun after loading it. It does **not** fabricate chart rendering/removal/per-tick times; those require an actual indicator lifecycle/visual profiling run. No Python timing is presented as MQL5 milliseconds. Single-call microsecond measurements can be noisy; repeated native runs/medians and terminal/build/hardware metadata remain required. The script records terminal build and chart symbol/digits. Dashboard text uses chart `_Digits`; run on each matching symbol chart to validate symbol-specific formatting. Its numeric BENCH_OUTPUT records use explicit precision and must not be confused with a live quote.

### 2.9 Cross-symbol units and constants

**VERIFIED source units; UNVERIFIED broker metadata:** point and digit count are broker properties, not intrinsic facts about “gold” or “bitcoin.” For USD-quoted XAUUSD/BTCUSD, quote-price differences below are USD **per quoted unit**, not position P&L. Contract size, lot size, tick value and spread are not modeled here.

| Constant / policy | Unit and actual use | If point=.01 | If point=.001 | Evidence |
|---|---|---:|---:|---|
| `ApproachDistancePoints=20` | converted by `_Point`, passed to registry proximity | $0.20 | $0.020 | Indicator:20,61; Registry:90–92 |
| `EqualLevelTolerancePoints=10` | converted by `_Point`; also used as touch band and stop offset | $0.10 | $0.010 | Indicator:19,60; Engine:113,120,122,128 |
| `p.point=_Point` | minimum target displacement | $0.01 | $0.001 | Indicator:62; Engine:21 |
| DefaultEngineParams `.10/.20/.01` | fixed **price** defaults for callers that do not override; live entry overrides all three | $0.10 / $0.20 / $0.01 | same defaults, not point-scaled | Engine:16; Indicator:60–62 |
| target multiplier2 | level-based price risk distance ×2, not a native fill-price R multiple | dimensionless | dimensionless | Engine:21 |
| `atr*0.1` Wyckoff tolerance | price, volatility-scaled | depends on ATR | depends on ATR | V170:25 |
| AOI fallback `1.0` | price scale if ATR≤0; fixed one quote-price unit | $1 | $1 | Dashboard:158 |
| Integrity `100000000` | eight-decimal fingerprint quantization, not a price threshold | same | same | Buffer:7 |
| price presence `>0`, invalidation `!=0` sentinels | assumes positive valid prices | same | same | Engine:115–122; Registry:75 |

**VERIFIED inventory completeness within the requested category:** these are the production point/fixed-price controls and assumptions, not a list of every dimensionless numeral. No symbol-specific XAU/BTC price constants are present in the live entry. The JSON `module_source_inventory.numeric_literals` lists all numeric-literal sites for audit, including generic helper clamps.

Other constants are not dollars: swings3/3, ATR14 SMA (not Wilder), expiry24×period seconds (2 elapsed hours on M5, not necessarily 24 traded bars), MTF120/frame, tail `max(128,2*bars/day+bars/day/8)`=612 on M5, decay7 days, sessions[0,8)/[8,13)/[13,21) **server time**, kill-zone[7,10), regime8/32 with .65/1.35 ratios, auction20/2.0, Wyckoff40, delta20/body .2, SMT lookback5, 24 hour buckets, 32 profile bins/70% VA, feature50 ranges, confluence2:1:1, tree±2 plus expansion±1, decision±3 plus HTF vote, capacities96/128/256, eight dashboard lines, 30 historical rectangles and 12-bar extension. Evidence: Indicator inputs/calculation, V170:25, corresponding module loop/threshold lines, Types:4–6, Dashboard:15. Sessions have no timezone/DST conversion layer.

**VERIFIED synthetic smoke test only:** the audit runs 1500 generated M5 bars at XAUUSD-like scale (assumed points .01/.001) and BTCUSD-like scale (assumed points .1/.01). Thus an illustrative gold point .01 means approach $0.20 / tolerance $0.10, while an illustrative bitcoin point .1 means approach $2.00 / tolerance $1.00. These are assumptions, not broker facts. All four model runs produce BUY_BIAS score4 with 24 active zones; raw values are in JSON `synthetic_cross_symbol`. These use the same generated window in three model MTF slots and an explicitly documented `ok→valid` schema bridge. They are **not** broker-history pipeline runs and do not satisfy the requested real cross-symbol acceptance criterion. Actual digits, point, M5 bars and five real TF windows remain UNVERIFIED.

## 3. Part B — the decision mechanisms that actually exist

### 3.1 No CSvpTree::Dump or SVP_F facts

**REFUTED requested-name hypotheses:** source scan finds no class named CSvpTree, no Dump implementation, and no `SVP_F_*` declarations or accesses. Therefore no fabricated dump is supplied. The actual `QSMC_TreeInput` has **four fields** and the namespace function is nine source lines including guards (`QSMC_SvpTree.mqh:1–9`). The reconstructed dump below is generated from its scalar source/domain, not output of a nonexistent API.

**VERIFIED formulas:**

```
b = 2*structure_bias + zone_bias + liquidity_bias
q = b + (regime_expanding ? sign(b) : 0)
Tree: q >= 2 → BULL, q <= -2 → BEAR, else NEUTRAL

v = 2*structure_bias + liquidity_bias + zone_bias + higher_tf
Assemble: v >= 3 → +1, v <= -3 → -1, else 0
Engine.Decide: maps verdict to BUY_BIAS/SELL_BIAS;
              otherwise WATCH or NO_CLEAR_SETUP using fallback state.
```

Tree NEUTRAL is **not** the Engine WATCH code. There are no execution BUY/SELL orders here.

```mermaid
flowchart TD
  C[base = 2 structure + zone + liquidity; q = base] --> R{regime expanding?}
  R -->|false| B{q >= 2?}
  R -->|true| P{base > 0?}
  P -->|yes: q = base + 1| B
  P -->|no| N{base < 0?}
  N -->|yes: q = base - 1| B
  N -->|no: q = 0| B
  B -->|yes| BUY[BULL / BUY BIAS]
  B -->|no| S{q <= -2?}
  S -->|yes| SELL[BEAR / SELL BIAS]
  S -->|no| NEUTRAL[NEUTRAL, not a WATCH decision]
```

**VERIFIED output wiring:**

```mermaid
flowchart LR
  ENG[Engine.Process latches structure / zone / liquidity] --> V[V170]
  V --> CF[Confluence normalized sign]
  CF --> N[Narrative stored, not dashboard text]
  V --> T[Tree q threshold2 + regime bonus]
  T --> STORE[tree_bias stored, not consumed by dashboard/signals]
  V --> VD[Assemble threshold3, HTF neutral; V170.decision stored]
  ENG --> ED[Engine.Decide / Assemble threshold3]
  MTF[MTF vote] --> ED
  ED --> DASH[Dashboard decision / Comment / change Alert]
  ENG --> SIG[SignalRegistry events and lifecycle]
  SIG --> READINESS[Dashboard triggers/readiness, NOT Assemble inputs]
```

Evidence: V170:25; Dashboard:88–125; Engine:113–128,146; Indicator:99–111. The normalized confluence also does not consume auction/Wyckoff/delta/SMT facts; its live biases are the same three engine latches.

### 3.2 Enumerated structure and properties

**VERIFIED only for legal inputs** `{−1,0,+1}³ × {false,true}`:

- 54 tree vectors, exactly one return each, with **18 BULL, 18 BEAR, 18 NEUTRAL**; 81 separate Assemble vectors including HTF. Zero uncovered legal vectors. Every condition has both boolean outcomes or an explicit final return. No recursion or unbounded execution exists in these scalar functions.
- Three return sites / distinct outputs; **six reachable complete predicate paths**, maximum **five evaluated predicates** when regime and sign ternaries count as branching. If counting only the final two threshold tests after score preprocessing, depth is two and there are three return paths. These are different counting conventions, not contradictory measurements.
- The syntactically expanded decision DAG gives 12 potential complete paths; six are infeasible: expanded positive base cannot SELL/NEUTRAL; expanded negative cannot BUY/NEUTRAL; expanded zero cannot BUY/SELL. These are arithmetic contradictions along branch paths, **not dead nodes/leaves**. All nodes and three leaves are reachable on some legal input.
- Mirroring all three directional facts preserves score negation and call mirroring: **zero counterexamples**. Increasing a directional fact in order BEAR < NEUTRAL < BULL never decreases the call: **162 exhaustive pairs** and **10,000 random trials (seed170)**, zero counterexamples. Expansion is not a “bullish fact”: it strengthens either sign and is not tested as bullish-monotonic.
- Outside-domain enum casts, NaN raw prices, invalid dimensions, missing data and stale semantic facts are **not covered** by this finite proof. Native floating/ABI behavior remains UNVERIFIED. The scalar tree uses integers after enum inputs; no floating threshold ambiguity exists for the baseline integer facts.

**VERIFIED threshold sensitivity, decisions only, one threshold varied at a time:**

| Threshold | −20% | −10% | baseline | +10% magnitude | +20% magnitude | Denominator |
|---|---:|---:|---:|---:|---:|---:|
| Tree BUY +2 | 0 flips | 0 | 0 | 8 | 8 | 54 |
| Tree SELL −2 | 0 | 0 | 0 | 8 | 8 | 54 |
| Assemble BUY +3 | 0 | 0 | 0 | 7 | 7 | 81 |
| Assemble SELL −3 | 0 | 0 | 0 | 7 | 7 | 81 |

The asymmetry in sensitivity around a threshold is integer quantization: e.g. score≥1.6 still means integer score≥2, but score≥2.2 means score≥3. For negative thresholds, +magnitude means more negative (−2.2/−2.4). Weights/expansion bonus were not varied in this threshold-only experiment. All changed vectors are attached in JSON `tree.threshold_sensitivity`.

### 3.3 Actual facts, producer contracts and failure modes

**VERIFIED source contracts** (machine-readable equivalent: JSON `facts_contract`):

| Fact / consumer | Producer | Range / unit | Default & persistence | Failure, stale/NaN handling |
|---|---|---|---|---|
| structure_bias / Tree, Assemble, Confluence | Engine structure break :118 | enum −1/0/+1; direction | Reset0 :51; until another break/reset | No break preserves last direction; no age flag |
| zone_bias / same | DetectFVG/OB + Zones.Add :124–125 | enum; direction | Reset0 :52; last matching writer | Not cleared by zone expiry/mitigation/invalidation; Add duplicate can return true |
| liquidity_bias / same | equal levels :113; sweeps :120; PDH/PDL :122 | enum; direction | Reset0 :53; last writer | Not active-count dependent; registration failure does not necessarily prevent bias assignment |
| regime_expanding / Tree only | `o.regime==EXPANSION` at V170:25; RegimeDetector:7 | bool; dimensionless | Explicitly assigned before Decide on successful Evaluate | UNKNOWN→false; failed Evaluate leaves prior snapshot fields except valid; no raw-price finite guard |
| higher_tf / Assemble/Engine, **not TreeInput** | MTF.Aggregate :54–71; shell Evaluate5 | enum; direction | aggregate defaults0; V170 hardcodes neutral | Not-ready/neutral/conflict can collapse to same neutral vote; conflict flag is displayed but not a separate veto input |

**VERIFIED no read-before-set of the four local tree inputs on the successful V170 path:** all four assignments precede `QSMC_Tree::Decide(ti,tree_score)` on V170:25. **UNVERIFIED universal validity:** no `MathIsValidNumber` check protects raw rates in these producers. UNKNOWN, true neutral and unavailable data are not separate types. A failed Evaluate may expose previous values because callers ignore valid. No cooldown fields exist in the tree; persistence comes from the engine/snapshots/registries, not a hidden tree state machine.

## 4. Ranked defect register — proposals only

All findings below are **VERIFIED as the specific source/model defect described**. Native replay/pixel/memory manifestations remain UNVERIFIED unless stated otherwise. Severity: S1 wrong/suppressed/lost output, S2 inconsistent/ambiguous output or integration, S3 maintainability/performance/verification, S4 cosmetic. Scope and evidence matter more than labels; none is a claim of demonstrated monetary loss.

The generated register appended in §10 provides, for every D01–D12: severity, file:line, reproduction, root cause, minimal proposed fix, and test. Priority order:

- **S1:** D01 reversed liquidity compaction; D02 same-count update freeze; D03 missed history reset.
- **S2:** D04 incorrect/stale risk distances; D05 latched biases presented as current evidence; D06 tree vs dashboard authority split; D07 misleading explanations; D08 SMT anchor mismatch; D09 ignored snapshot validity.
- **S3:** D10 native test/checker limitations; D11 false confidence from the model integration fixture; D12 architectural coupling/dormant integration.
- **S4:** no isolated cosmetic issue is promoted to a correctness defect here. The historical-vs-live chart styling is deliberate and is not counted as a leak fix verified by runtime.

D06 is a verified wiring discrepancy relative to the requested architecture, not proof that the author intended Tree to be canonical. D05/D07 require policy decisions about persistent context and historical confirmation; the current output semantics must not be guessed.

## 5. Reproducing the six suspicious areas

### 5.1 BEAR zone/liquidity bias with no active objects

**VERIFIED model reproduction with source root cause:** mirror `synth(160)` around price2000 (high'=4000−low, low'=4000−high), append50 flat bars, then an outside bar spanning the remaining book and closing below its retained lows. Result:

```
zone_bias=-1 liquidity_bias=-1
active_zones=0 active_liquidity=0
active_signals=3
decision=SELL_BIAS score=-4
```

The last bar creates fresh sweep signals while consuming levels; this is why active signals need not be zero. Biases are last-event latches, not an aggregation of currently active zones/levels. Root: Engine:113–128 and no expiry reset of m_zone_bias/m_liq_bias. The scenario and exact counts are JSON `reproductions.bear_bias_without_live_objects`. This reproduces coexistence of the reported fields, **not the user's exact broker history**.

### 5.2 INVALIDATION RISK dist is not distance to invalidation

**VERIFIED:** registry Update stores `abs(bar.close−signal.level)` at SignalRegistry:80; Dashboard:125 prints that as invalidation-line `dist`. It never calculates `abs(price−invalidation)` there.

Controlled lifecycle: register two BULL triggers at10/11, invalidation5, target20; touch at11, wait at11.5, confirm at12.5, then close9 with low8. Both remain CONFIRMED because invalidation5 was not touched. Stored distances are2.5/1.5, current trigger distances1/2, current invalidation distances4/4. The confirmed branch continues before refreshing distance (Registry:79–80), adding a **staleness defect** to the labeling defect. All are quote-price units, not points or account-currency risk. Evidence: JSON `two_confirmed_watch_zero`; native diagnostic emits the same fields but has not run.

### 5.3 WATCH score0 with two CONFIRMED triggers

**VERIFIED controlled fixture:** use those two real model lifecycle chains, set engine bias facts `(structure=+1, zone=−1, liquidity=−1, HTF=0)`, and pending swing high14. Result is:

```
score = 2*(+1) + (-1) + (-1) + 0 = 0
confirmed_active = 2
WATCH: waiting for close above swing high 14.00
```

The biases in this fixture are deliberately seeded to isolate score independence; it is not presented as a broker-derived sequence. Source Assemble:10 takes no readiness counts, and Engine.Decide:146 checks confluence before pending signals. **REFUTED:** “two confirmed triggers necessarily imply BUY.” **UNVERIFIED intent:** whether the design should make them vote, gate entry, or merely display historical readiness. Current source comments explicitly separate bias/readiness (Engine:22–24,134–139), supporting separation but not proving that this particular user-facing combination is desirable.

### 5.4 CONFIRMED below trigger, still printing “required…”

**VERIFIED current policy:** confirmation is a historical lifecycle stage; it persists until invalidation/expiry/target. A close back below the trigger is not itself an invalidation. The “required: close above level and above prior bar high” text is appended for **every** state (`QSMC_ExplainSignal`, :51), including CONFIRMED. The example in 5.2 prints it while close9 < level10/11. This is a text/state mismatch, not proof that the original confirmation never occurred. Minimal fix is state-aware past/pending wording; changing trading invalidation policy is a separate decision.

### 5.5 VAH equals PDH to the cent

**REFUTED wrong-field hypothesis for current source:** Dashboard:166 reads `v170.volume_profile.value_area_high`; :137 reads Engine.PriorDayHigh. VolumeProfile:7 computes `lo+(right+1)*step` independently; it does not read PDH.

**VERIFIED legitimate equality reproduction:** previous-day bars span100..132, almost all tick volume is at typical price131.5, current-day high131.9. With32 bins, POC131.5, VAL131, VAH132, PDH132. A value-area outer edge can equal the overall high, which can be the prior-day high; rounding can also make distinct values print equally. This does **not** prove which reason caused a specific screenshot equality without its input rates. Evidence: JSON `VAH_equals_PDH` including bar recipe and exact numeric output.

### 5.6 Dashboard price differs from live chart price

**VERIFIED source semantics:** dashboard.price is `tail[tail_n−1].close` (Dashboard:83–84); shell removes the forming bar before copying the tail (Indicator:54,85). Live Bid/Ask is not an input to the scoring/dashboard path. Structure uses closed close-crosses; zone/liquidity/target/invalidation events use the **closed bar's high/low/close**, not a live tick. MTF uses each frame's own latest closed bar.

**REFUTED universal distance consistency:** AOI distance uses current closed `o.price` vs zone bounds, MO.distance is signed closed−midnight-open, unconfirmed signal.distance is absolute last-updated close−trigger, confirmed distance freezes, risk-line dist reuses that trigger distance. Prices are quote-price units but reference points and recency differ. The dashboard asof is a bar **opening timestamp** whose OHLC is only available after its close; it is not a live quote timestamp. Native live-vs-closed numerical comparison for the user's dataset is UNVERIFIED. JSON records a clearly labeled hypothetical live Bid9.25 vs closed9, not an observed quote.

## 6. Explainability and statefulness

### 6.1 Twenty recorded model scenarios

**REFUTED full-path explainability claim:** no code renders a Tree path, branch IDs, or its score in the dashboard. All 20 recorded cases lack a production printed tree path. The final engine reason often gives a useful pending level but not all failed confluence terms/current values. WAIT does **not always** name its failing condition with its measured value: the Engine.Decide fallback template “waiting for confirmation on N active signal(s), confluence score X” (Engine:177–182) does not give each missing confirmation threshold/current close, and some active signals may be at other readiness stages. Level-wait reasons in the 20 sampled cases name the level but still do not print the full failed confluence path.

The 20 cases are ten synth prefix lengths (20–210 bars), each with its price mirror. They are **Engine model snapshots plus direct scalar Tree evaluations**, not full native indicator/MTF/V170 executions; all satisfy V170's minimum 20-bar requirement. Their actual engine reason strings and tree/engine calls appear in the generated appendix and JSON. This is not a fabricated CSvpTree dump. Three further findings are evidenced separately:

- Tree can be BULL/BEAR at score±2 while Engine is WATCH at score±2 (different thresholds).
- Engine WATCH fallback always prefers `m_last_high>0` before low (Engine:167–175); mirroring a history does not necessarily mirror the wording/direction of WAIT. This does **not** contradict the scalar Tree's proven symmetry.
- With structure0, liquidity1, zone1, HTF1, Engine emits `bullish confluence (structure+liquidity+zones+htf) score3`: the unconditional word “structure” falsely implies a directional contribution (Engine:150). JSON `reason_claims_neutral_structure` reproduces it.

### 6.2 What persists and what equivalence was actually tested

**VERIFIED state inventory:** Engine keeps swings/last structure, last three bias votes, PDH/PDL, registry states/timestamps/IDs and m_last_processed; zone temporal_strength is recomputed from event time and asof; expiry is elapsed period-seconds; signal confirmation persists; snapshots and last alert output are global instance state. Tree itself and Assemble are stateless. There is no tree cooldown variable.

**VERIFIED model replay:** full deep observable state (including dictionaries/arrays/strength/distance, not merely the existing rounded snapshot string) is equal after a fresh batch of400 generated bars versus every single growing prefix1..400. This verifies one model trajectory, not all possible histories. The existing harness's replay additionally tests chunks/reset and remains useful supporting evidence.

**REFUTED universal shell replay equivalence:** an older-history edit with unchanged tail/end is missed; same-count advancement is gated out; adding/reloading data may not reset Engine even with prev_calculated0. Acquiring MTF windows relative to wall-clock current rather than a historical replay asof also requires a separate synchronized shell test. **UNVERIFIED:** real attach-vs-live-replay across identical broker snapshots, different terminal max-bars settings, all contexts, rendering and alerts.

## 7. Part C — what is and is not native evidence

### 7.1 Environment and native run status

**UNVERIFIED native tests:** the recorded probe checks PATH commands `metaeditor64`, `metaeditor`, `terminal64`, `terminal`, `wine`, `wine64`, and bounded installation candidates under `/opt`, `/usr/local/bin`, `/home/user`. It returned **exit0, empty stdout/stderr**. This is evidence of absence in the checked locations, not a metaphysical claim about every machine/path. No runtime, Windows terminal, broker feed or user-supplied native execution logs are available to this audit.

The 32 DoD scripts are inventoried in exact Groups A→E order in the appended native matrix. The existing33rd script is Test_ChartZones, outside that older runbook. Two new scripts are additional. **Every one has native_result UNVERIFIED, stdout=null. There are no native PASS/FAIL lines to quote.** The complete Python command stdout is attached verbatim separately, never relabeled as native output.

`Test_TreeReview.mq5` emits all 54 tree and81 Assemble numeric records for later comparison, mirror checks, a capacity regression and confirmed-distance diagnostics. It intentionally asserts the documented capacity/current-distance contracts that the source analysis predicts will fail. This is an unexecuted regression test, **not a claim of observed native failures**. `Benchmark_TreeReview.mq5` is the real-symbol timer/metadata collector described above; it is not imported by production.

### 7.2 Every harness expectation vs MQL5

**VERIFIED inventory; UNVERIFIED numeric parity:** JSON `harness_expectations` contains **all 216 current expectations (37 NEW +179 engine)** individually, their source scenario/line, actual Python PASS/FAIL result, candidate MQL5 twins, exact string-label occurrences where found, `same_scenario_native_executed=false`, and `numeric_comparison=null`. Labels/candidate filenames do not establish fixture identity or native execution. There is no honest numerical output comparison to make without native logs and identical input fixtures. The “Integration: indicator-shell” scenario has no direct dedicated native twin.

**VERIFIED divergences / verification defects found, not hidden by green totals:**

1. Liquidity compaction source retains `!=ACTIVE`, Python `==ACTIVE` (Liquidity:16 vs harness:366). Full source-vs-model parity is REFUTED.
2. `volume_profile_build` returns `ok`; `v170_evaluate` keeps it; `build_dashboard` expects `valid` (harness:2827–2868,2895–2940,1504). Direct unadapted integration raises **`KeyError('valid')`**. Existing integration creates a hand-stubbed profile with `valid=True`, so it cannot catch that error. This is a model integration failure, not the same field-name failure in production's typed struct.
3. Instrumenting the existing integration scenario observes **318 future-price dashboard calls out of320**, while all four integration assertions pass. Its full160-bar `r` is passed as tail and step `i+1` as ATR period; Dashboard uses `tail[-1]`. First engine time1740960000, dashboard price time1741007700, ATRPeriod argument1. The actual native indicator copies a closed tail; this finding refutes the harness's integration evidence, **not a proven lookahead in that native tail copy**.
4. The standalone dashboard model fixture also processes closed counts0..159 but supplies all 160 bars to dashboard construction (harness:2084–2092). It is not a trustworthy end-to-end same-asof oracle.
5. Integrity model omits real volume/spread (its Bar slots do not have them), while native fingerprints include them (Buffer:7; harness Integrity:3220 onward). Volume/spread edit coverage cannot be inferred from that model.
6. Built-in field schema correction in the existing static checker reveals24 invalid `MqlRates.volume` accesses; Scenario:33 and many test fixtures are affected. `QSMC_BarStamp.volume` is valid and must not be replaced indiscriminately. Test_SMT:9 and Test_Scenario:17 additionally declare a single MqlRates reference then use it as an array. These are source-level build blockers in those units, not an observed MetaEditor log for the main indicator.

### 7.3 Ten source-scalar mutations

**VERIFIED limited mutation experiment:** each mutation changes actual Tree/Assemble source text **only in a temporary C++ adapter**, enumerates its numeric results and feeds those results into the existing Python scenario assertions by replacing the two corresponding port functions in memory. No production file or original harness is edited. Thus this tests existing assertion sensitivity to real scalar-source changes, not a native MT5 mutation campaign or mutations of the entire engine.

| Mutation | Source change | Existing harness assertions | New exhaustive oracle |
|---|---|---|---|
| T1 | Tree `>=2` → `>2` | CAUGHT | CAUGHT (8 changed vectors) |
| T2 | Tree `<=-2` → `<-2` | SURVIVED | CAUGHT (8) |
| T3 | expansion positive test `>0` → `<0` | CAUGHT | CAUGHT (22) |
| T4 | expansion negative test `<0` → `>0` | SURVIVED | CAUGHT (11) |
| T5 | expanding flag negated | CAUGHT | CAUGHT (44 output/score vector changes) |
| D1 | Assemble `>=3` → `>3` | CAUGHT | CAUGHT (7) |
| D2 | Assemble `<=-3` → `<-3` | SURVIVED | CAUGHT (7) |
| D3 | Assemble BUY threshold3 →2 | SURVIVED | CAUGHT (10) |
| D4 | Assemble SELL threshold−3 →−2 | SURVIVED | CAUGHT (10) |
| D5 | structure weight+2 →−2 | CAUGHT | CAUGHT (54) |

Existing assertion sensitivity **5/10**, new exhaustive scalar comparison **10/10**. Surviving mutants are **not equivalent** on the legal domain; their counterexample vectors are attached. One reason for weak coverage is that model `Engine.decide` reimplements the score directly instead of calling `decision_assemble`, so monkeypatching Assemble does not exercise the same call boundary as native Engine.Decide. Another is missing bearish/threshold boundary assertions. No mutation result is claimed for original native test execution.

### 7.4 Existing commands and OLD18/19

**VERIFIED executed commands:**

```
python3 tools/audit/qsmc_reference_harness.py
# exit 0; OLD 18 pass / 19 fail; NEW 37 pass / 0 fail
# ENGINE TOTALS: 179 pass / 0 fail

python3 tools/audit/mql5_static_check.py
# exit 0; files=73 defs=240 arity-checked=1186
# ambiguous-skipped=123 fails=0

python3 tools/audit/tree_review.py
# 54 source-scalar tree vectors, 81 source-scalar Assemble vectors
# no include cycles/unresolved includes; existing mutation assertions catch5/10
```

The report's appendices include both existing command outputs verbatim; JSON keeps stdout/stderr/exit codes. **OLD18/19 is not one failing test out of19.** It is **18 passing assertions and19 failing assertions** in six historical scenarios. The 19 OLD-failing assertion names are listed in the appendix and `OLD_failures`. OLD selects intentionally retained pre-audit behavior; NEW selects the proposed/current model. `main` exits based only on NEW and engine failures (harness:3577–3610), not on OLD. This is an intentional historical regression demonstration, **not a hard guard that the OLD side must continue to fail**. It also does not mean current MQL5 is equivalent to NEW, as the compaction counterexample proves.

## 8. Open questions — intended behavior must be decided

These are **UNVERIFIED intentions**, not guessed requirements:

1. Which opinion is canonical: QSMC_Tree, V170.decision, Engine.Decide, or a future integration? Should the dashboard expose all three with distinct names, or consume one?
2. Are zone/liquidity biases explicitly historical context, or supposed to require live eligible evidence? What age/expiry/consumption invalidates a vote?
3. Should a confirmed trigger remain confirmed after a close back across its trigger but before invalidation? If yes, should the dashboard say “confirmed at…” and show current retest state separately?
4. Must MTF conflict veto a setup, or merely abstain? Why do M5/M15 participate as “higher_tf” even on higher chart timeframes?
5. Is WAIT meant to expose a single actionable next event or a complete failed-path proof with all current values? Should mirrored setups mirror WAIT direction preference?
6. Should zones and signals have separate lifetimes? Does “SignalExpiryBars” mean elapsed seconds or counted traded bars? Current semantics are elapsed seconds.
7. Is invalidation risk intended as distance to invalidation, account-currency risk, or only a labeled list of active signals? Which quote (closed close/live Bid/Ask) is authoritative?
8. What are the authoritative broker symbol names, digits/point/contract metadata, timezone/DST policy, and test history snapshots for XAUUSD/BTCUSD?
9. Should optional Fund/SMT/delta/Wyckoff/auction features influence the decision or remain diagnostics? What must “available” mean before a snapshot is accepted?
10. Is nearest AOI by geometric distance the intended meaning of “STRONGEST AOIs,” or should temporal-strength-weighted score govern selection? Current Nearest chooses distance first (AOI:7), not highest score.
11. Are `CSvpTree::Dump` and `SVP_F_*` from another revision/design? If so, which file/commit is the intended reference? They are absent from the current reviewed MQL sources (JSON `commands.requested_names_in_MQL`: grep exit1, empty stdout).

## 9. Prioritized fix / verification plan — NOT implemented here

1. **P0 correctness + honest evidence:** correct active liquidity retention; add native mixed/all-active/all-terminal identity cases; fix test MqlRates fields/array parameters and checker negative controls. Require native compilation of **every** script, not just the indicator.
2. **P0 acquisition/state:** gate on last closed timestamp and rebuild on full recalculation/history replacement; add constant-count windows, deep history edits, reload/reconnect/max-bars cases. Compare all engine state against a fresh engine.
3. **P1 decision contract:** decide authority, fact freshness/availability, MTF conflict and trigger role. Use a single canonical fact snapshot and specify score/neutral/WAIT meanings. Preserve historical context only with explicit labels/ages.
4. **P1 output integrity:** separate live trigger/invalidation distances and refresh confirmed metrics; make confirmation and confluence explanations state-aware and fact-accurate; propagate invalid snapshot status; align both SMT return endpoints.
5. **P1 verification framework:** repair full model integration (`ok/valid`, closed prefixes, ATR parameter), eliminate hand-stub bypasses, compare54/81 native scalar records with the adapter/port, add bearish/threshold tests to kill all ten scalar mutants.
6. **P2 native acceptance:** run DoD A→E plus ChartZones/TreeReview on one identified MetaEditor build/commit; retain exact PASS/FAIL logs and fixture data. Stop on the first unexpected FAIL; distinguish expected defect-revealing probes from acceptance passes.
7. **P2 lifecycle/cross-symbol/performance:** run 1500 actual M5 bars per broker symbol with metadata, five actual TF windows and repeated per-stage timers; test object removal/timeframe changes/multiple instances/Comment collision. Report medians/ranges, CPU/build, bar snapshots and chart queue costs.
8. **P3 architecture:** pass immutable snapshots to Dashboard; remove or clearly mark dormant integration; decide whether histogram calculation should be shared; format one-line functions for inspectability. Optimize after profiling, not by assuming O(1) from a count gate.

No part of this plan adds trading execution. Profitability, risk-adjusted returns and strategy edge are outside the demonstrated evidence.

## 10. Generated evidence appendices

The following sections are rendered from `tools/audit/tree_review.json` after running `tree_review.py`. Full per-vector results, all 216 expectation/native correspondence records, production-source SHA256 provenance, raw commands and graph edges remain in that machine-readable artifact. Its hashes identify the reviewed source files so later runs can detect a different review baseline.


<!-- BEGIN GENERATED TREE REVIEW EVIDENCE -->

### 10.1 File-layer assignment and adjacency list (VERIFIED parsed source)

| Module / entry | Layer | Direct includes |
|---|---|---|
| `Include/QSMC/QSMC_Buffer.mqh` | 0 Types/Math/Buffer | `QSMC_Types.mqh`, `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_Math.mqh` | 0 Types/Math/Buffer | (none) |
| `Include/QSMC/QSMC_SignalRegistry.mqh` | 1 Core data/helpers | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpAOI.mqh` | 4 Confluence/Tree/Decision | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpAuction.mqh` | 2 Detectors | `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpChart.mqh` | 5 Narrative/Dashboard/Chart | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpConfluence.mqh` | 4 Confluence/Tree/Decision | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpCore.mqh` | 1 Core data/helpers | `QSMC_Types.mqh`, `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpCtx.mqh` | 3 Context | (none) |
| `Include/QSMC/QSMC_SvpDashboard.mqh` | 5 Narrative/Dashboard/Chart | `QSMC_Types.mqh`, `QSMC_SignalRegistry.mqh`, `QSMC_SvpZones.mqh`, `QSMC_SvpEngine.mqh`, `QSMC_SvpMTF.mqh`, `QSMC_SvpV170.mqh`, `QSMC_SvpAOI.mqh`, `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpDecision.mqh` | 4 Confluence/Tree/Decision | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpDelta.mqh` | 2 Detectors | (none) |
| `Include/QSMC/QSMC_SvpEngine.mqh` | 6 Aggregate orchestration | `QSMC_Types.mqh`, `QSMC_SvpCore.mqh`, `QSMC_SvpLiquidity.mqh`, `QSMC_SvpZones.mqh`, `QSMC_SignalRegistry.mqh`, `QSMC_SvpDecision.mqh`, `QSMC_SvpTemporalOB.mqh` |
| `Include/QSMC/QSMC_SvpFast.mqh` | 1 Core data/helpers | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpFund.mqh` | 3 Context | (none) |
| `Include/QSMC/QSMC_SvpLiquidity.mqh` | 2 Detectors | `QSMC_Types.mqh`, `QSMC_SvpSession.mqh` |
| `Include/QSMC/QSMC_SvpMO.mqh` | 3 Context | `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpMTF.mqh` | 3 Context | `QSMC_Types.mqh`, `QSMC_SvpCore.mqh` |
| `Include/QSMC/QSMC_SvpMetrics.mqh` | 1 Core data/helpers | (none) |
| `Include/QSMC/QSMC_SvpNarrative.mqh` | 5 Narrative/Dashboard/Chart | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpNodes.mqh` | 2 Detectors | `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpRegime.mqh` | 2 Detectors | `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpReplay.mqh` | 1 Core data/helpers | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpSMT.mqh` | 2 Detectors | (none) |
| `Include/QSMC/QSMC_SvpScenario.mqh` | 6 Aggregate orchestration | `QSMC_Types.mqh`, `QSMC_SvpEngine.mqh` |
| `Include/QSMC/QSMC_SvpSession.mqh` | 3 Context | `QSMC_Types.mqh`, `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpSmcX.mqh` | 2 Detectors | `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpStrong.mqh` | 4 Confluence/Tree/Decision | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpTemporalOB.mqh` | 2 Detectors | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpTimeCycles.mqh` | 3 Context | (none) |
| `Include/QSMC/QSMC_SvpTree.mqh` | 4 Confluence/Tree/Decision | `QSMC_Types.mqh` |
| `Include/QSMC/QSMC_SvpV170.mqh` | 6 Aggregate orchestration | `QSMC_Types.mqh`, `QSMC_Math.mqh`, `QSMC_SvpSession.mqh`, `QSMC_SvpRegime.mqh`, `QSMC_SvpDelta.mqh`, `QSMC_SvpAuction.mqh`, `QSMC_SvpWyckoff.mqh`, `QSMC_SvpSMT.mqh`, `QSMC_SvpTimeCycles.mqh`, `QSMC_SvpNodes.mqh`, `QSMC_SvpMO.mqh`, `QSMC_SvpCtx.mqh`, `QSMC_SvpSmcX.mqh`, `QSMC_SvpConfluence.mqh`, `QSMC_SvpNarrative.mqh`, `QSMC_SvpFund.mqh`, `QSMC_SvpStrong.mqh`, `QSMC_SvpVolumeProfile.mqh`, `QSMC_SvpDecision.mqh`, `QSMC_SvpTree.mqh` |
| `Include/QSMC/QSMC_SvpVolumeProfile.mqh` | 2 Detectors | `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpWyckoff.mqh` | 2 Detectors | `QSMC_Math.mqh` |
| `Include/QSMC/QSMC_SvpZones.mqh` | 2 Detectors | `QSMC_Types.mqh`, `QSMC_SvpTemporalOB.mqh` |
| `Include/QSMC/QSMC_SymbolProxy.mqh` | 1 Core data/helpers | (none) |
| `Include/QSMC/QSMC_Types.mqh` | 0 Types/Math/Buffer | (none) |
| `Indicators/QSMC_SmcVpEngine.mq5` | 7 Entry/test program | `QSMC_Types.mqh`, `QSMC_Buffer.mqh`, `QSMC_SvpEngine.mqh`, `QSMC_SvpMTF.mqh`, `QSMC_SvpDashboard.mqh`, `QSMC_SvpTemporalOB.mqh`, `QSMC_SvpV170.mqh`, `QSMC_Math.mqh`, `QSMC_SvpChart.mqh` |

The full adjacency list also covers all 35 scripts in JSON `graph.adjacency`; test-program includes do not add live indicator stages.

### 10.2 Real indicator include graph (VERIFIED, includes not execution)

```mermaid
flowchart LR
  m0["QSMC_Buffer"]
  m1["QSMC_Math"]
  m2["QSMC_SignalRegistry"]
  m3["QSMC_SvpAOI"]
  m4["QSMC_SvpAuction"]
  m5["QSMC_SvpChart"]
  m6["QSMC_SvpConfluence"]
  m7["QSMC_SvpCore"]
  m8["QSMC_SvpCtx"]
  m9["QSMC_SvpDashboard"]
  m10["QSMC_SvpDecision"]
  m11["QSMC_SvpDelta"]
  m12["QSMC_SvpEngine"]
  m14["QSMC_SvpFund"]
  m15["QSMC_SvpLiquidity"]
  m16["QSMC_SvpMO"]
  m17["QSMC_SvpMTF"]
  m19["QSMC_SvpNarrative"]
  m20["QSMC_SvpNodes"]
  m21["QSMC_SvpRegime"]
  m23["QSMC_SvpSMT"]
  m25["QSMC_SvpSession"]
  m26["QSMC_SvpSmcX"]
  m27["QSMC_SvpStrong"]
  m28["QSMC_SvpTemporalOB"]
  m29["QSMC_SvpTimeCycles"]
  m30["QSMC_SvpTree"]
  m31["QSMC_SvpV170"]
  m32["QSMC_SvpVolumeProfile"]
  m33["QSMC_SvpWyckoff"]
  m34["QSMC_SvpZones"]
  m36["QSMC_Types"]
  m37["QSMC_SmcVpEngine"]
  m0 --> m36
  m0 --> m1
  m2 --> m36
  m3 --> m36
  m4 --> m1
  m5 --> m36
  m6 --> m36
  m7 --> m36
  m7 --> m1
  m9 --> m36
  m9 --> m2
  m9 --> m34
  m9 --> m12
  m9 --> m17
  m9 --> m31
  m9 --> m3
  m9 --> m1
  m10 --> m36
  m12 --> m36
  m12 --> m7
  m12 --> m15
  m12 --> m34
  m12 --> m2
  m12 --> m10
  m12 --> m28
  m15 --> m36
  m15 --> m25
  m16 --> m1
  m17 --> m36
  m17 --> m7
  m19 --> m36
  m20 --> m1
  m21 --> m1
  m25 --> m36
  m25 --> m1
  m26 --> m1
  m27 --> m36
  m28 --> m36
  m30 --> m36
  m31 --> m36
  m31 --> m1
  m31 --> m25
  m31 --> m21
  m31 --> m11
  m31 --> m4
  m31 --> m33
  m31 --> m23
  m31 --> m29
  m31 --> m20
  m31 --> m16
  m31 --> m8
  m31 --> m26
  m31 --> m6
  m31 --> m19
  m31 --> m14
  m31 --> m27
  m31 --> m32
  m31 --> m10
  m31 --> m30
  m32 --> m1
  m33 --> m1
  m34 --> m36
  m34 --> m28
  m37 --> m36
  m37 --> m0
  m37 --> m12
  m37 --> m17
  m37 --> m9
  m37 --> m28
  m37 --> m31
  m37 --> m1
  m37 --> m5
```

### 10.3 Defect details (VERIFIED source/model facts; native execution caveat applies)

#### D01 — S1 — Reversed liquidity compaction deletes active entries

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Include/QSMC/QSMC_SvpLiquidity.mqh:16`.
- **Reproduce:** Fill 256 active levels, then add a distinct level; source predicate keeps zero active levels.
- **Root cause:** Retention uses != ACTIVE; Python port uses == ACTIVE.
- **Minimal fix proposal, not implemented:** Retain ACTIVE entries; add mixed-capacity identity test.
- **Test:** Test_CapacityEviction and Test_TreeReview; native execution pending.

#### D02 — S1 — Same-count history advancement can freeze the indicator

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Indicators/QSMC_SmcVpEngine.mq5:54`.
- **Reproduce:** Present two rolling windows with equal rates_total and later last closed timestamp.
- **Root cause:** Gate equates unchanged count with unchanged closed bar.
- **Minimal fix proposal, not implemented:** Gate on last closed timestamp and explicit history reset.
- **Test:** Native same-count OnCalculate lifecycle test required.

#### D03 — S1 — History correction outside tail does not rebuild engine

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Indicators/QSMC_SmcVpEngine.mq5:56`.
- **Reproduce:** Edit high of bar15 +1000 in synth 160 while last96 unchanged; old state differs from fresh state.
- **Root cause:** prev_calculated==0 does not force engine reset; tail observer cannot see edit.
- **Minimal fix proposal, not implemented:** Honor full recalculation and clear dependent state.
- **Test:** reproductions.old_history_edit plus native history correction replay.

#### D04 — S2 — Risk distance is trigger distance and freezes after confirmation

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Include/QSMC/QSMC_SvpDashboard.mqh:125`.
- **Reproduce:** Register levels10/11 invalidation5; confirm at12.5 then close9. Stored distances2.5/1.5, risk distance4.
- **Root cause:** Dashboard prints x.distance; confirmed branch continues before refreshing it.
- **Minimal fix proposal, not implemented:** Separate current trigger distance and current invalidation distance, label quote units.
- **Test:** Test_TreeReview emits numeric records and expects current distance.

#### D05 — S2 — Historical zone and liquidity biases remain evidence without live objects

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Include/QSMC/QSMC_SvpEngine.mqh:120`.
- **Reproduce:** Mirror synth 160, flat50, then consume retained levels using outside bar; inspect zero live counts.
- **Root cause:** Biases are last-event latches, reset only by later events/reset, not evidence lifecycle.
- **Minimal fix proposal, not implemented:** Define persistent context vs live-setup semantics and display evidence age.
- **Test:** reproductions.bear_bias_without_live_objects; native fixture pending.

#### D06 — S2 — Requested tree is not the dashboard or signal decision path

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Include/QSMC/QSMC_SvpTree.mqh:7`.
- **Reproduce:** Compare facts (structure0,zones1,liquidity1,expansionfalse): tree BUY, engine with HTF0 WATCH.
- **Root cause:** tree_bias is stored but never consumed by Dashboard/engine registry.
- **Minimal fix proposal, not implemented:** Choose canonical decision authority or explicitly label the outputs as distinct.
- **Test:** Exhaustive scalar tables plus call/dataflow inventory.

#### D07 — S2 — Confirmation explanation is not state-aware and confluence reason can invent structure

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Include/QSMC/QSMC_SignalRegistry.mqh:51`.
- **Reproduce:** Confirmed bull remains below trigger above invalidation; required text still demands confirmation. Also structure0/liq1/zone1/htf1 prints structure.
- **Root cause:** Static required string for all states; unconditional structure token in decision reason.
- **Minimal fix proposal, not implemented:** Show confirmation timestamp/history; enumerate only actual contributions and pending tests.
- **Test:** reproductions.two_confirmed_watch_zero and reason_claims_neutral_structure.

#### D08 — S2 — SMT compares returns with different start timestamps

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Include/QSMC/QSMC_SvpSMT.mqh:6`.
- **Reproduce:** Missing peer timestamp300, common end1800, lookback5: anchors300 vs0 yet available=true.
- **Root cause:** Only final timestamp is aligned.
- **Minimal fix proposal, not implemented:** Align both anchors and document missing bars and correlation assumptions.
- **Test:** reproductions.SMT_missing_anchor; native timestamp-hole fixture needed.

#### D09 — S2 — Failed V170 result is consumed without validity check

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Include/QSMC/QSMC_SvpV170.mqh:25`.
- **Reproduce:** Valid snapshot then failing Evaluate (too-short tail/large ATR); fields other than valid remain; dashboard Build accepts snapshot.
- **Root cause:** Evaluate only clears valid on early failure; entry and Dashboard ignore valid.
- **Minimal fix proposal, not implemented:** Clear/validate snapshots and surface unavailable states.
- **Test:** Native repeated-valid-then-invalid snapshot test required.

#### D10 — S3 — Existing tests and static checker do not establish native buildability

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Include/QSMC/QSMC_SvpScenario.mqh:33`.
- **Reproduce:** Correct MqlRates field schema in memory; 24 invalid field uses are reported; two test array params are scalar.
- **Root cause:** Checker permits nonexistent volume and does not enforce array parameter types.
- **Minimal fix proposal, not implemented:** Fix test types and checker negative cases, then compile every native script.
- **Test:** corrected_type_checker_experiment; no native run claimed.

#### D11 — S3 — Reference integration fixture reads future dashboard price and does not integrate V170 schema

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `tools/audit/qsmc_reference_harness.py:2311`.
- **Reproduce:** Instrument dashboard calls: 318/320 use future last bar while assertions pass; unadapted V170 -> dashboard raises KeyError(valid).
- **Root cause:** Full r passed as tail and i+1 as ATR period; integration stubs profile; ok vs valid mismatch.
- **Minimal fix proposal, not implemented:** Use actual closed prefixes and canonical schema, compare native numeric fixtures.
- **Test:** reproductions.existing_integration_fixture_future_price and unadapted_V170_dashboard_model_integration.

#### D12 — S3 — Module layering and presentation have hidden coupling

- **Status:** VERIFIED; native manifestation not claimed as executed.
- **Evidence:** `Include/QSMC/QSMC_SvpDashboard.mqh:6`.
- **Reproduce:** Dashboard includes Engine and V170 and recomputes decision; V170 includes unused Fund.
- **Root cause:** Presentation queries mutable engine rather than a stable data-only snapshot; include != executed.
- **Minimal fix proposal, not implemented:** Define data contracts, remove/deprecate unused integration paths; avoid duplicate decision assembly.
- **Test:** graph.upward_edges_under_review_layer_policy and included_namespace_providers_without_live_calls.

### 10.4 Twenty recorded scenario outputs (VERIFIED Python-model results)

Facts are `(structure,zone,liquidity,expanding)`; higher_tf=0 for Engine decisions. These are model engine snapshots and direct scalar Tree evaluations, not native shell execution. All 20 histories have at least20 bars. Tree and final decision numeric codes are different enums. Tree 0=NEUTRAL; final 0=NO_CLEAR_SETUP,1=WATCH,2=BUY_BIAS,3=SELL_BIAS. None has a production printed Tree branch path.

| # | Bars / mirrored | Facts | Tree call / score | Engine call / score | Engine reason verbatim |
|---|---|---|---|---|---|
| 1 | 20 / False | (0,-1,0,0) | 0 / -1 | 1 / -1 | waiting for close above swing high 2011.00 |
| 2 | 20 / True | (0,1,0,0) | 0 / 1 | 1 / 1 | waiting for close below swing low 1989.00 |
| 3 | 30 / False | (0,1,0,0) | 0 / 1 | 1 / 1 | waiting for close above swing high 2011.00 |
| 4 | 30 / True | (0,-1,0,0) | 0 / -1 | 1 / -1 | waiting for close above swing high 1999.40 |
| 5 | 45 / False | (0,1,1,0) | 1 / 2 | 1 / 2 | waiting for close above swing high 2011.00 |
| 6 | 45 / True | (0,-1,-1,0) | -1 / -2 | 1 / -2 | waiting for close above swing high 1999.40 |
| 7 | 60 / False | (0,1,1,0) | 1 / 2 | 1 / 2 | waiting for close above swing high 2011.00 |
| 8 | 60 / True | (0,-1,-1,0) | -1 / -2 | 1 / -2 | waiting for close above swing high 1999.40 |
| 9 | 88 / False | (0,-1,-1,0) | -1 / -2 | 1 / -2 | waiting for close above swing high 2011.00 |
| 10 | 88 / True | (0,1,1,0) | 1 / 2 | 1 / 2 | waiting for close above swing high 1999.40 |
| 11 | 94 / False | (1,1,1,0) | 1 / 4 | 2 / 4 | bullish confluence (structure+liquidity+zones) score 4 |
| 12 | 94 / True | (-1,-1,-1,0) | -1 / -4 | 3 / -4 | bearish confluence (structure+liquidity+zones) score -4 |
| 13 | 119 / False | (1,1,1,0) | 1 / 4 | 2 / 4 | bullish confluence (structure+liquidity+zones) score 4 |
| 14 | 119 / True | (-1,-1,-1,0) | -1 / -4 | 3 / -4 | bearish confluence (structure+liquidity+zones) score -4 |
| 15 | 129 / False | (1,1,1,0) | 1 / 4 | 2 / 4 | bullish confluence (structure+liquidity+zones) score 4 |
| 16 | 129 / True | (-1,-1,-1,0) | -1 / -4 | 3 / -4 | bearish confluence (structure+liquidity+zones) score -4 |
| 17 | 159 / False | (1,1,1,0) | 1 / 4 | 2 / 4 | bullish confluence (structure+liquidity+zones) score 4 |
| 18 | 159 / True | (-1,-1,-1,0) | -1 / -4 | 3 / -4 | bearish confluence (structure+liquidity+zones) score -4 |
| 19 | 210 / False | (1,1,1,0) | 1 / 4 | 2 / 4 | bullish confluence (structure+liquidity+zones) score 4 |
| 20 | 210 / True | (-1,-1,-1,0) | -1 / -4 | 3 / -4 | bearish confluence (structure+liquidity+zones) score -4 |

### 10.5 Native run matrix (all UNVERIFIED; no PASS/FAIL stdout exists)

| DoD group | Script | Native result | Numeric output comparison |
|---|---|---|---|
| A | `Scripts/QSMC/Test_Core.mq5` | UNVERIFIED | unavailable; stdout=null |
| A | `Scripts/QSMC/Test_Scenario.mq5` | UNVERIFIED | unavailable; stdout=null |
| A | `Scripts/QSMC/Test_EngineDecision.mq5` | UNVERIFIED | unavailable; stdout=null |
| A | `Scripts/QSMC/Test_EngineNoLookahead.mq5` | UNVERIFIED | unavailable; stdout=null |
| A | `Scripts/QSMC/Test_EngineReplayDeterminism.mq5` | UNVERIFIED | unavailable; stdout=null |
| A | `Scripts/QSMC/Test_EngineSwingTiming.mq5` | UNVERIFIED | unavailable; stdout=null |
| A | `Scripts/QSMC/Test_Dashboard.mq5` | UNVERIFIED | unavailable; stdout=null |
| B | `Scripts/QSMC/Test_Liquidity.mq5` | UNVERIFIED | unavailable; stdout=null |
| B | `Scripts/QSMC/Test_LiquidityLifecycle.mq5` | UNVERIFIED | unavailable; stdout=null |
| B | `Scripts/QSMC/Test_SessionLevels.mq5` | UNVERIFIED | unavailable; stdout=null |
| B | `Scripts/QSMC/Test_PriorDay.mq5` | UNVERIFIED | unavailable; stdout=null |
| B | `Scripts/QSMC/Test_SMT.mq5` | UNVERIFIED | unavailable; stdout=null |
| B | `Scripts/QSMC/Test_ATR.mq5` | UNVERIFIED | unavailable; stdout=null |
| B | `Scripts/QSMC/Test_MTFContext.mq5` | UNVERIFIED | unavailable; stdout=null |
| B | `Scripts/QSMC/Test_DayBoundary.mq5` | UNVERIFIED | unavailable; stdout=null |
| C | `Scripts/QSMC/Test_Zones_Lifecycle.mq5` | UNVERIFIED | unavailable; stdout=null |
| C | `Scripts/QSMC/Test_Zones_TemporalOB.mq5` | UNVERIFIED | unavailable; stdout=null |
| C | `Scripts/QSMC/Test_ZoneExplanation.mq5` | UNVERIFIED | unavailable; stdout=null |
| C | `Scripts/QSMC/Test_SignalExplanation.mq5` | UNVERIFIED | unavailable; stdout=null |
| C | `Scripts/QSMC/Test_SignalLifecycle.mq5` | UNVERIFIED | unavailable; stdout=null |
| C | `Scripts/QSMC/Test_SignalWatchTouch.mq5` | UNVERIFIED | unavailable; stdout=null |
| C | `Scripts/QSMC/Test_DuplicateBar.mq5` | UNVERIFIED | unavailable; stdout=null |
| D | `Scripts/QSMC/Test_IntegrityCases.mq5` | UNVERIFIED | unavailable; stdout=null |
| D | `Scripts/QSMC/Test_IntegrityRolling96.mq5` | UNVERIFIED | unavailable; stdout=null |
| D | `Scripts/QSMC/Test_Replay_Integrity.mq5` | UNVERIFIED | unavailable; stdout=null |
| D | `Scripts/QSMC/Test_AuditIntegrity.mq5` | UNVERIFIED | unavailable; stdout=null |
| D | `Scripts/QSMC/Test_AuditLiquidity.mq5` | UNVERIFIED | unavailable; stdout=null |
| D | `Scripts/QSMC/Test_AuditSignalEdges.mq5` | UNVERIFIED | unavailable; stdout=null |
| D | `Scripts/QSMC/Test_CapacityEviction.mq5` | UNVERIFIED | unavailable; stdout=null |
| D | `Scripts/QSMC/Test_AdvancedSelfTest.mq5` | UNVERIFIED | unavailable; stdout=null |
| E | `Scripts/QSMC/Test_V170Subsystems.mq5` | UNVERIFIED | unavailable; stdout=null |
| E | `Scripts/QSMC/Test_V170Evaluate.mq5` | UNVERIFIED | unavailable; stdout=null |
| additional | `Scripts/QSMC/Test_ChartZones.mq5` | UNVERIFIED | unavailable; stdout=null |
| additional | `Scripts/QSMC/Test_TreeReview.mq5` | UNVERIFIED | unavailable; stdout=null |
| additional | `Scripts/QSMC/Benchmark_TreeReview.mq5` | UNVERIFIED | unavailable; stdout=null |

### 10.6 All 19 OLD failures (VERIFIED command/model output)

These are intentionally retained historical behavior failures, not native current-source results.

| Scenario | OLD-failing assertion | NEW |
|---|---|---|
| Test_SignalLifecycle (existing MQL5 test) | approach at first update | PASS |
| Test_SignalLifecycle (existing MQL5 test) | touch at 220 | PASS |
| Test_SignalLifecycle (existing MQL5 test) | no duplicate transition on same bar | PASS |
| Test_SignalLifecycle (existing MQL5 test) | waiting confirmation next bar | PASS |
| Test_SignalLifecycle (existing MQL5 test) | confirmation on later bar | PASS |
| Test_SignalLifecycle (existing MQL5 test) | target completion | PASS |
| Test_AuditSignalEdges (existing MQL5 test) | approach | PASS |
| Test_AuditSignalEdges (existing MQL5 test) | touch time | PASS |
| Test_AuditSignalEdges (existing MQL5 test) | waiting | PASS |
| Test_AuditSignalEdges (existing MQL5 test) | confirmation time | PASS |
| Stranded single-bar tap probe (new) | single-bar tap recorded as ZONE_TOUCHED | PASS |
| Stranded single-bar tap probe (new) | bounce bar advances to WAITING_CONFIRMATION | PASS |
| Stranded single-bar tap probe (new) | tap-and-reject reaches CONFIRMED | PASS |
| Zone creation/lifecycle probe (new) | creation bar must not touch its own zone | PASS |
| Zone creation/lifecycle probe (new) | first later overlap -> TOUCHED | PASS |
| Registry capacity starvation probe (new) | registry recovers after terminal entries | PASS |
| Registry capacity starvation probe (new) | zone registry recovers after terminal entries | PASS |
| Registry capacity starvation probe (new) | liquidity book recovers after terminal entries | PASS |
| Session PDH/PDL probe (new) | prior day low (must not be zero) | PASS |

### 10.7 Verbatim existing evidence-command outputs

#### `python3 tools/audit/qsmc_reference_harness.py`

Exit: `0`. stdout follows verbatim (Python, not MQL5):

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

Exit: `0`. stdout follows verbatim (Python, not MQL5):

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

### 10.8 Trading/API grep and environment probe

**VERIFIED:** raw tracked and whole-worktree grep outputs are attached in JSON `commands.raw_whole_tracked_repo_grep` and `commands.raw_whole_worktree_grep`. The worktree grep excludes `.git`, Python bytecode caches, and the generated JSON itself (to avoid recursively embedding prior evidence). It includes new tests, audit scripts and this report. Literal documentary/audit matches are expected; raw absence is not claimed.

```bash
git grep -n -I -E \b(OnTick|OrderSend|OrderSendAsync|CTrade|Position[A-Za-z]*|PositionsTotal)\b
grep -R -n -I -E --exclude-dir=.git --exclude-dir=__pycache__ --exclude=tree_review.json '\b(OnTick|OrderSend|OrderSendAsync|CTrade|Position[A-Za-z]*|PositionsTotal)\b' .
```

After stripping MQL comments/strings and distinguishing Replay.Position from broker APIs, executable OnTick/OrderSend/OrderSendAsync/CTrade/order/position/history-access scan hits: **0** across all 73 current MQL files. This verifies the analysis-only source constraint, not hypothetical external code absent from the repo.

Toolchain probe, exact command:

```bash
for c in metaeditor64 metaeditor terminal64 terminal wine wine64; do command -v "$c" || true; done; find /opt /usr/local/bin /home/user -maxdepth 4 \( -iname "*metaeditor*" -o -iname "terminal64*" -o -iname "wine*" \) -print 2>/dev/null
```

Exit `0`, stdout empty, stderr empty. Therefore native execution/timings are UNVERIFIED. `g++` is available and is used only for the clearly limited scalar compatibility experiment.

### 10.9 Machine-readable lookup / reproduction

```bash
python3 tools/audit/tree_review.py
python3 -m json.tool tools/audit/tree_review.json > /dev/null
git diff -- Include/ Indicators/   # must be empty for this review
```

Key JSON sections: `production_sha256`, `commands`, `analysis_only`, `graph`, `facts_contract`, `tree`, `mutations`, `harness_expectations`, `OLD_failures`, `native_test_inventory`, `native_benchmarks`, `corrected_type_checker_experiment`, `reproductions`, `findings`. `source_liquidity_compaction` records the source-extracted != predicate counterexamples; `old_history_edit` records the fresh/replay mismatch; no native null result should be interpreted as zero or PASS.
