# Current QSMC module/API and ownership inventory

This supersedes architectural descriptions for the **current candidate**, not
historical evidence files. The machine-readable source/declaration inventory is
`tools/audit/evidence/final_engineering/source_inventory.json`: 43 headers, one
indicator, 46 native scripts; no missing includes, include cycles or executable
forbidden execution identifiers in the current lexical scan. This is not a
compiler/linker or whole-program proof.

## Pipeline and contracts

```text
CopyRates → RatesValidation / ContextData outcomes
  → scratch Integrity + Working Engine (structure/liquidity/zones/registry)
  → current MTF + V170 outcomes
  → Analysis::Build → Engine.Decide/Assemble → validated SAnalysisSnapshot
  → local Dashboard/text preparation → joint precommit
  → bounded Engine/Integrity copies → context + clocks → Comment/Chart/Alert
```

- Rates are chronological confirmed-bar prefixes with finite consistent OHLC,
  nonnegative counts/volume/spread and explicit counts within backing arrays.
- `READY`, `UNAVAILABLE`, `REJECTED` describe the **current attempt**, not an
  object's retained `valid` flag. REJECTED never authorizes a commit. Optional
  UNAVAILABLE uses fresh canonical absence. Legacy raw publication overloads
  return false without writes. Leaf diagnostic wrappers are not acceptance
  receipts; callers must not ignore their failures and republish retained data.
- Engine owns stores/IDs/clocks/cursors and registry. Working copies stage causal
  changes. Presenters accept const snapshot facts; no mutable Engine rereads or
  secondary final decision. Tree/confluence/strength are diagnostic only.
- Snapshot schema 2 has additive in-memory `features` measurements; there is no
  persistent binary snapshot ABI. All MQL consumers must rebuild together.
  Context-unavailable snapshots require empty features. Full source-driven host
  fingerprints include added fields; some old hand-written signatures cover
  their original fields only. They are not falsely claimed extended.
- Snapshot ownership, fields, commit boundaries and noninjectable native failure
  intervals remain mapped in `QSMC_v1.80_Transactional_Audit.md`. Native implicit
  struct/string assignment, allocator metadata, terminal chart/alert queues and
  fatal runtime exceptions are not proven atomic by host tests.

## Header responsibilities

Names below omit the common `QSMC_` prefix and `.mqh` suffix.

| Header(s) | Responsibility / key boundary | Mutable owner and failure behavior |
|---|---|---|
| Types | Enums, facts, numeric/canonical validators and capacities | No state; no execution meaning for Bull/Bear labels |
| RatesValidation | Prefix, OHLC, exact-volume, window validation | No state; false on invalid or unrepresentable input |
| Math | Finite derived arithmetic, ATR, time/profile geometry and ring | Ring owns bounded storage; closed/rejected states preserve prior valid data |
| Buffer | Integrity stamps, bounded correction detection | Integrity owns history; pending copy before live commit |
| ContextOutcome / ContextData | Explicit status and cutoff-based acquisition | Fresh locals; only READY swaps caller data/count |
| TransactionGuard | Named recoverable rejection checkpoints | Production allow hook; not native fault injection proof |
| SvpCore | Causal confirmed swings and break evidence | Pure facts; confirmation availability distinct from event origin |
| SvpLiquidity | Prior-day delegation, sweep classifier and bounded level book | Book owns monotonic identities/transitions; sweep alone not a scenario |
| SvpZones / SvpTemporalOB | Causal FVG/OB facts, zone book, bounded age decay | Zone book owns visit/state/identity clocks; invalidation precedes expiry/touch |
| SignalRegistry | Detection identity and local trigger lifecycle | Registry owns clocks/state; retreat/retraction/reconfirmation, immutable terminal states |
| SvpDecision / SvpEngine | Approved assembly and authoritative final scenario | Engine owns causal stores; frozen 405 policy outcomes remain mandatory |
| AnalysisSnapshot / Analysis | Sole shared facts contract and transactional construction | Caller result replaced after full local validation/narrative; legacy overload fails closed |
| SvpMTF | Shared structure rules per frame, coherent aggregate, explicit outcomes | Scratch aggregate; non-READY retains result, so outcome forwarding is mandatory |
| SvpV170 | Transactional context aggregation | Scratch diagnostic context; no overriding final Engine decision |
| SvpSession / SvpCtx / SvpMO / SvpTimeCycles | Broker-server sessions, prior day, anchored VWAP, midnight/time buckets | Pure staged outputs; not exchange-time/DST or news feeds |
| SvpSmcX | Return/ATR, acceleration, wick/body, relative range, pressure and efficiency | Pure closed prefix; validation and atomic output replacement |
| SvpRegime / SvpAuction / SvpWyckoff | Existing relative-range, auction and positional proxies | Descriptive heuristics; not institution identification or probability estimates |
| SvpDelta | Tick-volume close-location delta/absorption-like proxy | Not exchange order flow; no direct scenario override |
| SvpSMT | Timestamp-aligned optional peer divergence | Unavailable peer explicitly separated; no fabricated peer observations |
| SvpNodes / SvpVolumeProfile | Typical-price tick-volume concentration and value area | Guarded bins/geometry/volume; HVN currently coincides with POC, LVN least occupied nonzero bin; no market-depth claim |
| SvpFund | Optional caller-supplied dated COT/OI facts | No network source; absent/stale facts cannot become current output |
| SvpConfluence / SvpStrong / SvpTree | Diagnostic vote, magnitude and diagnostic decision comparison | Never authoritative, never probability-calibrated |
| SvpAOI | Existing nearest-zone utility plus independent per-side reference selection | No state or new score; reference selection returns true+not-found for valid absence |
| SvpNarrative | Explain accepted facts, contradictions, local pressure and reference levels | Shared validation; no re-decision. Scalar overload is context-only diagnostic |
| SvpDashboard / SvpChart | Snapshot-derived display, bounded Comment and controlled owned chart objects | Build/TryRender stage outputs; terminal queue failures remain native-unverified |
| SvpFast / SvpReplay / SvpScenario | Offline/incremental cursor and declarative replay infrastructure | Own cursors or fresh Engine; rejected data cannot consume cursor/result |
| SvpMetrics | Saturating diagnostic health/normalization | Local diagnostic counters; not used to decide a scenario |
| SymbolProxy | Resolve only caller-provided broker symbol candidates | No guessed suffix, external feed or automatic execution |

The five headers not reachable from the live indicator are Fast, Replay,
Scenario, Metrics and SymbolProxy. These are retained supported test/replay/
optional utilities, not duplicate live engines or permission to delete them.
Nodes and VolumeProfile intentionally preserve their existing separate public
outputs; they share geometry/math helpers. No baseline detector or score is
silently replaced merely to reduce file count.

## Important analytical limitations, not hidden implementation claims

- OB is the last opposite candle before a causal close through the configured
  lookback extreme. FVG is a closed three-candle gap. Neither proves institutional
  participation. Stable kind/origin/direction identity suppresses repeat events;
  cross-kind overlapping zones can remain. There is no statistically validated
  cross-event clustering or learned zone quality model.
- Existing zone mitigation means a subsequent overlapping visit, **not proven
  complete price-by-price fill**. Fresh/visited/terminal status is available;
  full geometric fill and partial-mitigation fractions are not implemented.
- Per-side reference ranking uses distance, then fewer visits, newer availability
  and stable ID. It is relevance, **not strongest predictive probability**. The
  existing AOI proximity/decay score is not a confidence model.
- Local confirmation is not full MTF agreement. Unavailable/conflicting frames
  are displayed, not inferred as directional evidence. Existing neutral-
  abstention/aggregate policy is preserved, not a learned context weighting.
- No provisional intrabar feed, economic calendar, previous-week model,
  calibrated top/bottom classifier, learned session model or executable strategy
  is claimed. A news-like move is only a measured volatility observation.

These limitations require explicit future policy/research work; native tooling
alone would not resolve them. The release report does not mark the entire
product vision complete while these requirements remain partial.
