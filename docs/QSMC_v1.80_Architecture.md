# QSMC v1.80 architecture — audited baseline and proposed contract

**Latest correctness checkpoint:** see `QSMC_v1.80_Correctness_Checkpoint.md` (44 local tests; exact remaining blockers; Phase2 incomplete; native UNVERIFIED). Older checkpoint counts below describe their own historical runs.

**Phase 2 checkpoint:** staged `SAnalysisSnapshot` and live registry/dashboard/chart/narrative routing implemented; liquidity retention, timestamp gate, full-reset and parameter/index guards fixed in isolated commits. **30 local tests pass** (source bridge/host mocks/baseline integrity), NOT native MQL5. See `QSMC_v1.80_Phase2_Log.md` and `review.json.development`. Full v1.80 remains incomplete; no release/version bump.

> **Current decision — 2026-12-20: A APPROVED by the user. Phase 2 authorized.**
> Engine.Decide/Assemble is the sole final analytical authority, including its existing fallback ordering.
> Actual QSMC_Tree remains diagnostic (CSvpTree is not a source API); confirmed triggers remain **NOT SCORED (0)** pending a separately validated and approved model.
> Preserve all existing input names/defaults. SAnalysisSnapshot is one staged evaluation object: registry consumes its shared input during causal transitions; Engine decides once before publication; dashboard/chart/narrative consume the published snapshot without recomputation.
> All older “await confirmation/paused/not started” text below describes the **frozen Phase 1 baseline**, not the current authorization. Implementation progress is tracked in `QSMC_v1.80_Phase2_Log.md` and `review.json.development`; native verification remains UNVERIFIED.
> Before production edits, the source-derived regression suite passed all54 legal vectors, all24 disagreements, and405 full Engine output/bias/score cases (81 fact/HTF combinations ×5 pending-state branches), plus missing/neutral/contradictory context cases. These are limited C++ bridge results, not native MQL5.


**Status: Phase1. v1.70 production unchanged. No SAnalysisSnapshot implementation exists yet.** Actual graphs below are parsed from source; the proposed diagram is explicitly not implemented. Refer to review.json for source hashes, all include edges, namespace-call providers, global references and private class-field occurrences.

## Actual include graph (includes, NOT execution arrows)

Layer assignment is based on declared classes/namespaces/function roles. Composition roots Engine/V170/Scenario occupy9; no extra unofficial layer is inserted. Layering is a review policy; upward edges are coupling, not runtime cycle proof.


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


## Actual adjacency and layers


| File | Layer | Direct includes |
|---|---|---|
| Include/QSMC/QSMC_Buffer.mqh | 1 Types / Math / Buffer | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_Math.mqh | 1 Types / Math / Buffer | (none) |
| Include/QSMC/QSMC_SignalRegistry.mqh | 2 Core Data | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpAOI.mqh | 5 Confluence | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpAuction.mqh | 3 Detection | Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpChart.mqh | 8 Dashboard / Chart | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpConfluence.mqh | 5 Confluence | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpCore.mqh | 3 Detection | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpCtx.mqh | 4 Market Context | (none) |
| Include/QSMC/QSMC_SvpDashboard.mqh | 8 Dashboard / Chart | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_SignalRegistry.mqh, Include/QSMC/QSMC_SvpZones.mqh, Include/QSMC/QSMC_SvpEngine.mqh, Include/QSMC/QSMC_SvpMTF.mqh, Include/QSMC/QSMC_SvpV170.mqh, Include/QSMC/QSMC_SvpAOI.mqh, Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpDecision.mqh | 6 Tree / Decision | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpDelta.mqh | 3 Detection | (none) |
| Include/QSMC/QSMC_SvpEngine.mqh | 9 Entry Point / composition root | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_SvpCore.mqh, Include/QSMC/QSMC_SvpLiquidity.mqh, Include/QSMC/QSMC_SvpZones.mqh, Include/QSMC/QSMC_SignalRegistry.mqh, Include/QSMC/QSMC_SvpDecision.mqh, Include/QSMC/QSMC_SvpTemporalOB.mqh |
| Include/QSMC/QSMC_SvpFast.mqh | 2 Core Data | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpFund.mqh | 4 Market Context | (none) |
| Include/QSMC/QSMC_SvpLiquidity.mqh | 3 Detection | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_SvpSession.mqh |
| Include/QSMC/QSMC_SvpMO.mqh | 4 Market Context | Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpMTF.mqh | 4 Market Context | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_SvpCore.mqh |
| Include/QSMC/QSMC_SvpMetrics.mqh | 2 Core Data | (none) |
| Include/QSMC/QSMC_SvpNarrative.mqh | 7 Narrative | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpNodes.mqh | 3 Detection | Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpRegime.mqh | 3 Detection | Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpReplay.mqh | 2 Core Data | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpSMT.mqh | 3 Detection | (none) |
| Include/QSMC/QSMC_SvpScenario.mqh | 9 Entry Point / composition root | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_SvpEngine.mqh |
| Include/QSMC/QSMC_SvpSession.mqh | 4 Market Context | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpSmcX.mqh | 3 Detection | Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpStrong.mqh | 5 Confluence | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpTemporalOB.mqh | 3 Detection | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpTimeCycles.mqh | 4 Market Context | (none) |
| Include/QSMC/QSMC_SvpTree.mqh | 6 Tree / Decision | Include/QSMC/QSMC_Types.mqh |
| Include/QSMC/QSMC_SvpV170.mqh | 9 Entry Point / composition root | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_Math.mqh, Include/QSMC/QSMC_SvpSession.mqh, Include/QSMC/QSMC_SvpRegime.mqh, Include/QSMC/QSMC_SvpDelta.mqh, Include/QSMC/QSMC_SvpAuction.mqh, Include/QSMC/QSMC_SvpWyckoff.mqh, Include/QSMC/QSMC_SvpSMT.mqh, Include/QSMC/QSMC_SvpTimeCycles.mqh, Include/QSMC/QSMC_SvpNodes.mqh, Include/QSMC/QSMC_SvpMO.mqh, Include/QSMC/QSMC_SvpCtx.mqh, Include/QSMC/QSMC_SvpSmcX.mqh, Include/QSMC/QSMC_SvpConfluence.mqh, Include/QSMC/QSMC_SvpNarrative.mqh, Include/QSMC/QSMC_SvpFund.mqh, Include/QSMC/QSMC_SvpStrong.mqh, Include/QSMC/QSMC_SvpVolumeProfile.mqh, Include/QSMC/QSMC_SvpDecision.mqh, Include/QSMC/QSMC_SvpTree.mqh |
| Include/QSMC/QSMC_SvpVolumeProfile.mqh | 3 Detection | Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpWyckoff.mqh | 3 Detection | Include/QSMC/QSMC_Math.mqh |
| Include/QSMC/QSMC_SvpZones.mqh | 3 Detection | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_SvpTemporalOB.mqh |
| Include/QSMC/QSMC_SymbolProxy.mqh | 4 Market Context | (none) |
| Include/QSMC/QSMC_Types.mqh | 1 Types / Math / Buffer | (none) |
| Indicators/QSMC_SmcVpEngine.mq5 | 9 Entry Point / composition root | Include/QSMC/QSMC_Types.mqh, Include/QSMC/QSMC_Buffer.mqh, Include/QSMC/QSMC_SvpEngine.mqh, Include/QSMC/QSMC_SvpMTF.mqh, Include/QSMC/QSMC_SvpDashboard.mqh, Include/QSMC/QSMC_SvpTemporalOB.mqh, Include/QSMC/QSMC_SvpV170.mqh, Include/QSMC/QSMC_Math.mqh, Include/QSMC/QSMC_SvpChart.mqh |


Full script adjacency is attached in JSON.


| Upward include | Evidence |
|---|---|
| Include/QSMC/QSMC_SvpDashboard.mqh -> Include/QSMC/QSMC_SvpEngine.mqh | Include/QSMC/QSMC_SvpDashboard.mqh:6 |
| Include/QSMC/QSMC_SvpDashboard.mqh -> Include/QSMC/QSMC_SvpV170.mqh | Include/QSMC/QSMC_SvpDashboard.mqh:8 |
| Include/QSMC/QSMC_SvpLiquidity.mqh -> Include/QSMC/QSMC_SvpSession.mqh | Include/QSMC/QSMC_SvpLiquidity.mqh:4 |


## Shared mutable state: writers, readers, initialization

Engine's constructor ResetState initializes three votes, swings, break history, PDH/PDL, last_processed and clears owned registries. Registry constructors preallocate arrays/count/seq. Integrity owns tail96/capacity/last_time/ready. State persistence is intentional but vote eligibility is not equivalent to live counts. JSON class_state records storage fields and every lexical occurrence; it is not claimed to be full alias/SSA analysis.


| State | Writer / owner | Reader / assumption |
|---|---|---|
| Engine private state | Engine.Reset/Process; m_zones/m_signals/m_liquidity lifecycle | V170 getters, Decide, Dashboard getters, chart loops; last writer order matters |
| Registry s/count/seq | Register/Update/Transition/Compact/Clear | Get/Count and Engine/Readiness/Dashboard; signal confirmation persists until terminal, distances freeze |
| Zones z/count/seq | Add/Update/Decay/Compact/Clear | Get/Count/AOI/Chart; Add duplicate true, decay and expiry order matters |
| Liquidity a/count/seq | Add/Process/Invalidate/Compact/Clear | Engine sweeps, Dashboard and Chart; compaction predicate currently wrong |
| Integrity tail/count/time/ready | Observe/SaveTail/Reset | Shell replay flag; only bounded history observed |
| Dummy | SetIndexBuffer / terminal | DRAW_NONE placeholder, not published analytical data |
| LatestMTF | Evaluate5 | Engine.Decide and Dashboard.Build |
| LatestV170 | Evaluate output | Dashboard sessions/regime/profile; validity ignored currently |
| LatestDecision | Engine.Decide assignment | Unused afterward; Dashboard recalculates |
| LatestDashboard | local dsh assignment | Unused cache; Comment/alert use dsh directly |
| g_last_dash_output | initial-1 then local render output | alert comparison; startup alert suppressed but replay policy incomplete |
| NoPeerRates / PeerRates | NoPeer intentionally empty; PeerRates unused | Actual peer data locals; no DXY/calendar subsystem |
| ChartObjects prefix | global constructor/OnInit | Clear/Draw/OnDeinit; actual uniqueness/removal unverified |
| Chart Comment/object namespace | chart APIs from different instances | Comment shared; prefixed drawings intended owner isolation; no native zero-leak proof |


## Actual decision graph and outputs

No CSvpTree/Dump/SVP_F facts exist. Full enumerated Tree nodes/conditions/paths are in review.json.tree. Four actual inputs are initialized before successful-path use. Scalar legal domain54 vectors; three outputs; six reachable paths/max depth5 including ternaries. Source adapter is not native MQL execution.


```mermaid
flowchart TD
  C[base = 2 structure + zone + liquidity] --> E{expanding?}
  E -->|no| B{score >= 2?}
  E -->|yes| P{base > 0?}
  P -->|yes: base + 1| B
  P -->|no| N{base < 0?}
  N -->|yes: base - 1| B
  N -->|no: 0| B
  B -->|yes| U[Bullish diagnostic bias]
  B -->|no| S{score <= -2?}
  S -->|yes| D[Bearish diagnostic bias]
  S -->|no| W[Neutral diagnostic, not Engine WATCH]
```


Actual routing: V170 stores Tree opinion and normalized-confluence narrative. Engine.Decide uses Assemble±3+HTF and does not read Tree. Registry reacts to detected events/closed bars, not either final opinion. Dashboard reads Engine and V170 and recomputes. The proposed single authority must explicitly resolve this boundary; recommendation is preserve current Engine policy, not silently promote Tree.

## Proposed SAnalysisSnapshot boundary — NOT IMPLEMENTED

One evaluation identity per closed-bar analytical evaluation, not a wall-clock random ID. Include version/schema/policy identifier; symbol/digits/point; selected price/source; bar open/available-at timestamps; canonical OHLC/previous bar; ATR/effective distances and modes; per-section ready/stale/error reasons; market context versus eligible evidence; exact contributing factors/score; current active and historical zone/level/trigger collections and lifecycle history; final decision/branch path with measured values and thresholds; analytical scenario references (zones/invalidation/liquidity/value targets); diagnostic opinions; metrics; narrative and published labels. Preserve all14 current inputs/defaults. No probability/confidence percentage without a defined, versioned descriptive model.

A complete snapshot is frozen once after collection/detection/context/decision. To avoid a circular dependency, registry consumes the common evaluation input portion in a mutable internal builder, updates its causal history, then contributes immutable trigger results. Dashboard/chart/narrative/journal must not query Engine or re-evaluate score after publication. Confirmation is needed on final authority and registry-consumer interpretation before this ownership migration.


```mermaid
flowchart LR
  R[Closed rates and context acquisition] --> B[One evaluation builder: identity, price, OHLC, validity]
  B --> E[Existing causal engine and registry transitions]
  E --> C[Context and eligible facts]
  C --> D[Confirmed decision authority]
  D --> S[Freeze SAnalysisSnapshot once]
  S --> UI[Dashboard view]
  S --> CH[Incremental owned chart view]
  S --> N[Narrative view]
  S --> J[Optional bounded append journal]
```


Price policy recommendation: last CLOSED chart close. Bar timestamp denotes bar opening; available_at records close availability. Live Bid/Ask may be displayed only as separately labeled diagnostics and never alter closed-bar analysis. HTF/peer use historically aligned cutoffs; absent/stale facts do not masquerade as neutral fresh votes. GMT session meaning requires historical server-offset/DST metadata, not today's TimeGMT difference applied to all history.

Rendering proposal: incremental upsert/touch/sweep owned objects; cap by relevance/proximity×defined analytical score, stable tie IDs; preserve unrelated objects; never broad-delete by empty/common prefix; panel labels/background/corner/collapse/DPI via chart events; target0 orphan objects on native remove/reinit. Source manifest/property tests supplement but cannot prove pixel behavior. Histogram is a typical-price tick-volume proxy, not exchange volume-at-price.

Unsupported advanced classifications (Breaker/IFVG/propulsion etc.) require separate causal definitions and tests; don't rename all OBs as such. Calibration is deferred descriptive reaction counts with schema/version/readiness, not invented confidence. Journal currently absent: planned disabled-by-default append, safe filename/rotation/error handling/evaluation IDs; nothing silently overwrites existing journals.

## Native evidence gaps

No MetaTrader/MetaEditor executable found by the recorded bounded probe. UI/DPI/removal/timeframe/multi-instance/performance/retry event behavior all UNVERIFIED. No50ms/5ms target is marked met. Current benchmark only partially profiles stages; per-stage detectors and actual chart rendering require additional native instrumentation. See review/DoD matrices before any release claim.

## Implemented Phase 2 boundary (supersedes the baseline proposal above)

- `QSMC_AnalysisSnapshot.mqh`: shared input/publication data contract, reset/validity and readiness, copied registries/context, price/source/identity and explicit trigger contribution0. `QSMC_Readiness` moved here without changing fields or census rules.
- `Engine.Process(..., SAnalysisSnapshot&)` feeds that same object's current/prior closed bar and legacy distances to `Registry.Update(snapshot)` during each replay step. The legacy three-argument Process and four-argument Update remain wrappers. Published snapshots cannot drive further registry mutations.
- `QSMC_Analysis::Build`: final publication, with exactly one call to `Engine.Decide(mtf.bias)`. It copies engine state, computes presentation AOI once, gates optional V170 fields by `valid`, records ATR readiness and creates the authoritative narrative. Missing optional context/ATR does not introduce a new scenario veto.
- Live entry calls Build once, then passes the same const snapshot to `Dashboard.Render` and `Chart.Render`. Dashboard's old Build signature remains a compatibility wrapper; the live path does not use it. Dashboard no longer queries Engine/recalculates the decision/AOI/ATR in its snapshot view.
- Narrative overload reads the final scenario/reason and explicitly labels Tree diagnostic / triggers NOT SCORED. The legacy scalar narrative is retained as diagnostic context for V170 compatibility, not shown as a competing final scenario.
- Chart consumes copied zones/levels/prior-day references exclusively. This migration intentionally retains clear/recreate rendering; incremental reconciliation, panels/DPI and expanded drawing are NOT yet implemented.
- Full405 Engine output/bias/score cases and full54-vector snapshot routing pass through a limited C++ source bridge. Source/include-boundary checks are supplementary; native chart pixels, ABI, cleanup/performance remain UNVERIFIED.

```mermaid
flowchart LR
  B[One mutable evaluation input] --> E[Engine Process and registry Update of same object]
  E --> P[Analysis Build: Engine Decide once]
  C[MTF plus optional V170 context] --> P
  P --> S[Published SAnalysisSnapshot]
  S --> D[Dashboard snapshot view]
  S --> H[Chart snapshot view]
  S --> N[Narrative from final Engine decision]
```

Policy remains weights2:1:1:1 / thresholds±3 / existing fallback ordering. Historical event-bias eligibility, confirmation retreat, distance correctness, retry/gate/history-reset work remain separate defects, not policy changes smuggled into this migration. No new input or changed default. Production version remains1.70 pending release gates.

### Context acquisition/retry correctness update

The shell now anchors MTF and peer CopyRates to the chart snapshot availability cutoff, drops bars that are not closed by that cutoff, and bounds windows to existing settings. OnCalculate may republish the same evaluation identity when context recovers; no duplicate registry transition occurs. A one-second monotonic-clock retry backoff operates on later calculation events, not a new timer. Partial ready-frame neutral abstention is unchanged; late/incomplete context cannot issue a stale scenario-change alert. Snapshot readiness/pending/reason fields distinguish absence from a valid neutral opinion. Historical session-age rules are not invented; real broker cutoff/holiday/DST behavior remains a native gate.
