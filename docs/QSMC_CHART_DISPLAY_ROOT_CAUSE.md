# QSMC chart display: confirmed source defects and runtime evidence gap

## Verdict and evidence boundary

The user reports **0 errors / 0 warnings** in native compilation of the preceding
revision, but an entirely blank chart on attach. That is user-supplied evidence,
not a native compilation performed in this workspace.

**Confirmed source root cause of silent blankness:** the indicator has no visible
initialization or failure state. Its only plot is intentionally `DRAW_NONE`, and
both its dashboard (`Comment`) and analytical objects are reached only after a
complete successful analytical transaction. Any rejection before that first
publication returns silently. This is reproducible with short history or a failed
chart CopyRates call: the old source has no visible fallback at all. Additionally,
OnInit ignored buffer/indicator-setting failures, and chart rendering could
report success after failed object commands; the shell ignored its return value.

**The exact rejection on the user's XAUUSD M5 terminal is NOT established.** No
terminal session, Experts/Journal export, terminal build, or screenshot was
available. Missing MTF history is **not** asserted to be the cause: UNAVAILABLE
context already has a supported pending/neutral publication path. Compilation
success alone cannot identify which runtime branch ran. This change fixes the
confirmed source defects and exposes the actual next stop; it does not invent a
broker-specific explanation or claim a successful MT5 attach.

## Pipeline trace, before and after

| Boundary | Previous behavior | Corrected behavior |
|---|---|---|
| Indicator properties | Main chart, one buffer, one DRAW_NONE plot | Same; no price/signal plot introduced |
| OnInit / module storage | Unique object prefix; input validation; unchecked buffer binding; no display | Independently owned eight-line status panel before any tick; checked binding/plot settings and Engine/Integrity storage preflight; failure logs and failed initialization |
| OnCalculate entry | No observable entry; minimum-history/time-array returns silent | Entry logged once; actual counts and wait/rejection stage visible |
| Chart acquisition | Short/invalid/misaligned CopyRates silently rejected | `CHART_DATA` displayed/logged; no analytical commit; same-time corrected data retries |
| Fork / integrity / Engine.Process | Silent returns | `STAMPS`, `MODULE_FORK`, `INTEGRITY`, `ENGINE_PROCESS` stages with non-publication status |
| Context acquisition/evaluation | Explicit READY/UNAVAILABLE/REJECTED internally; rejection silent | Per-frame acquisition outcomes and MTF/V170 outcomes; `MTF_ACQUIRE`, `MTF_EVALUATE`, `CONTEXT_CUTOFF`, `CONTEXT_TAIL`, `PEER_ACQUIRE`, `V170_EVALUATE`, `CONTEXT_STAGED` stop labels |
| AnalysisSnapshot / authoritative decision | Analysis::Build calls Engine.Decide; staged before commit | Unchanged authority; `SNAPSHOT_BUILD` stop or staged snapshot/decision explicitly labeled **not committed** |
| Dashboard construction / text / joint preflight | Silent rejection before live state copy | `DASHBOARD_BUILD`, `DASHBOARD_TEXT`, `PRECOMMIT`; no fallback fabricated signal and no partial analytical publication |
| Analytical publication | Engine/Integrity/context/gates committed; dashboard via global Comment | Same authoritative boundary; diagnostic accepted-asof and published status updated separately |
| Chart drawing | Zone/level setters and moves unchecked; Render could return true on failures; return ignored | Object create/move/property/deletion failures logged; aggregate failure propagated; panel reports `COMMANDS_OK` or `FAILED` |
| Buffer publication | Dummy never explicitly populated | Explicit chronological buffer and EMPTY_VALUE settings; cells initialized/extended as EMPTY_VALUE, never a directional signal |
| Same-count/new-bar callbacks | Closed timestamp, not count alone, gates processing; context backoff | Preserved; chart-command failures also retry after one second on a subsequent calculation without replaying committed Engine transitions or emitting a late alert |
| Remove / reattach | Own analytical prefix removed; global Comment cleared | Separate analytical and diagnostic prefixes removed; no global object deletion; reattach regression checks no duplicate owned objects |

There is deliberately no timer or new analysis scheduler. Before the first tick,
`QSMC INITIALIZED / OnCalculate: NOT_CALLED` is still visible. Missing context and
chart-command retries need subsequent OnCalculate callbacks, as do new bars.
Repeated identical stage messages are rate-limited to once per ten seconds;
changed stages report immediately. Individual failed object operations include
the object/operation and last-error code. An error code of zero is not success
when a checked API returned failure, and does not identify a terminal cause.

## Affected files and ownership

- `Indicators/QSMC_SmcVpEngine.mq5`: OnInit checks and immediate status, every
  calculation rejection boundary, snapshot/dashboard stage separation, explicit
  non-signal buffer settings, chart failure backoff, chart-resize and deinit hooks.
- `Include/QSMC/QSMC_SvpChart.mqh`: checked analytical chart commands and aggregate
  return status; small `CQSMCDisplayStatus` operational panel. This is not a second
  analytical module or a replacement dashboard.
- `tools/audit/mql_shell_stubs.hpp`: honest boolean API acknowledgements and object
  command/property/window/failure ledgers for host tests. Still not a terminal VM.
- `tools/audit/test_chart_display_pipeline.py`: initialization-enabled lifecycle,
  fault, visibility-command and transaction regressions.

Object names use the existing chart/instance identity with disjoint `ANALYTIC_`
and `DIAG_` ownership. Objects target chart 0 (current chart), subwindow 0. The
status panel uses screen coordinates at the lower left, white 9-point text on an
opaque black background, capped at 620 pixels wide, with eight rows in 146 pixels.
It repositions on chart-size changes and truncates long lines on narrow charts;
full rejection details remain in the Print ledger. Its unchanged idle view avoids
repainting object properties on every tick. Extremely small charts/high-DPI
readability still require native inspection.

A neutral decision is obtained only from the same accepted SAnalysisSnapshot as
all other consumers. No hardcoded bullish/bearish output, no Tree promotion, no
new scoring, no replacement signals and no order APIs are added. Diagnostics
may report a **staged, not committed** decision or a failure, independently of the
analytical transaction. A failed attempt retains the last accepted dashboard and
objects rather than relabeling them as a fresh publication; the panel reports
BLOCKED and the last accepted asof. Initially, no analytical content is populated.

`Comment SENT` means the Comment call was made, not a verified visible dashboard.
`COMMANDS_OK` means checked chart APIs acknowledged their commands, **not** that
native pixels/queue completion were observed. The existing dashboard remains a
global chart Comment and another program can overwrite it. That coexistence
limitation is not claimed to be the reported defect. Chart-command failure after
an analytical commit is a presentation failure, not grounds for rolling back a
valid decision. Analytical object reconciliation still clears/rebuilds its own
objects and is not a transactional native renderer; fatal runtime/queue/string
assignment failures remain outside the host proof.

## Regression evidence

Evidence directory: `tools/audit/evidence/chart_display/`.

- `before.json`: six focused assertions fail against the original production
  source with the enhanced host acknowledgements/ledgers. The absent initial
  display, silent history/acquisition paths, unchecked binding and cleanup/UI
  ownership expectations are reproduced. The fixture subsequently needed its
  timeframe arrays cleared before a second ContextSetup; this correction is
  retained in the final test rather than disguising invalid fixture data as a
  production cause.
- `object_failures_before.json`: after the initial visibility fix, seven tests
  pass but the chart-command rejection test still fails. This exposed the
  renderer's false-success behavior before the command checks were added.
- `focused_after.json`: eleven focused tests pass. Coverage includes init before
  ticks; buffer/plot and diagnostic-object/property failures; history/copy
  rejection and deduplicated reporting; corrected same-time recovery; genuine
  zero-zone neutral/unavailable publication; snapshot-derived zones; owner-scoped
  cleanup/reattach; chart create/move/setter rejection and same-count recovery;
  resize coordinates and unchanged-idle repaint avoidance.
- The initialized-UI boundary matrix reuses the existing full logical-state
  serializer and all ten transaction fault stages. It explicitly excludes only
  diagnostic objects and their Print ledger, includes the new chart retry flag,
  and verifies that Engine/Integrity/context/gates/Dummy/analytical object anchors/
  Comment/alerts are unchanged by precommit rejection. All original 41 test modules
  remain byte-identical; their stricter, UI-disabled transaction tests are not
  weakened or removed.
- `host_trace.txt`: actual **host** status and Print-command ledger from attach,
  waits, failure, recovery, rendering failure/retry and cleanup. **Not MT5
  Experts/Journal output and not a screenshot.** Synthetic fixture prices and
  decisions here are test data, not XAUUSD trading evidence.
- `scope_and_environment.json`: preservation checks, unchanged 14 Inputs/defaults,
  frozen policy hashes, environment/tool availability and explicit native gaps.
- `full/`: pinned cumulative verification; see final result below.

The historical provenance suite requires the real baseline Git object. It was
restored with `git fetch --no-tags origin
24f947cb8fd15015758adadda2ee9c1e59ee6346`, without switching branches, rewriting
history, regenerating frozen vectors, or waiving assertions.

**Final cumulative result:** 206/206 host tests PASS in 291.515 seconds,
including the frozen 405 Engine cases / 54 legal vectors / 24 Tree disagreements.
Reference harness: 179 PASS / 0 FAIL. Static checker: 90 files, 344 definitions,
1,674 arity checks, 204 ambiguous calls explicitly skipped, 0 failures. Python
compileall and diff whitespace checks exit 0. All 144 pinned source/test/policy
inputs remained stable during the run. These are separate host/static evidence
categories, not native compile, pixel visibility or performance evidence.

## Native compile and runtime acceptance — NOT RUN for this patch

| Evidence | Status |
|---|---|
| Pre-patch native compile | User reports 0 errors / 0 warnings; no compiler build/log supplied |
| Native compile of this patch | NOT RUN — no MetaEditor/Wine available |
| XAUUSD M5 attach / dashboard pixels | NOT RUN — no MT5 terminal or broker connection available |
| Native real-zone visibility / neutral display | NOT RUN |
| Native new-bar / same-count / deinit / reattach | NOT RUN |
| Actual Experts/Journal logs | Not supplied; none fabricated |
| Actual MT5 screenshots | Not supplied; none fabricated |

### Required MT5 follow-through

1. Copy the changed indicator **and** shared chart include into the correct MQL5
   tree; compile `QSMC_SmcVpEngine.mq5`. Save the full compile listing and terminal/
   MetaEditor build. Do not reuse an old EX5 or infer compile success from host tests.
2. Attach to the broker's actual XAUUSD symbol, M5, with unchanged defaults and a
   normal-sized main chart. Before the next tick, capture `QSMC INITIALIZED` and
   OnCalculate state. A missing panel is now itself evidence of failed OnInit,
   incorrect binary/path, or a native UI issue; consult Experts/Journal rather
   than assuming an analytical rejection.
3. After a tick, capture all eight status rows, the existing Comment dashboard,
   chart symbol/timeframe, server time and Experts/Journal from attach onward.
   If BLOCKED, retain the exact bracketed stage and last-error output. These are
   needed to identify the user's actual stop; do not bypass validation to force
   a signal. NOT_CALLED while initialized means no calculation callback was seen.
4. With genuine valid snapshot zones, verify their real time/price positions,
   fill/outline, live/historical distinction and liquidity markers. No zones is
   not a failure when the accepted snapshot contains none. In a genuine neutral/
   unavailable state the diagnostic panel and pending/neutral dashboard must
   still be present; do not force a bullish/bearish label for this check.
5. Wait for a newly closed M5 bar (including fixed-count retained history), verify
   the accepted-asof advances, and inspect Experts/Journal for runtime exceptions.
   With initially loading MTF history, verify same-bar retry after history becomes
   available; on a closed market another calculation callback may not arrive.
6. Resize the chart, remove the indicator, then reattach. Check no owned `DIAG_`
   or `ANALYTIC_` objects remain after removal and no duplicate instance objects
   appear after reattach; unrelated chart objects must remain intact.
7. Preserve the screenshots/logs with the exact tested source revision. Update
   this acceptance section only from actual terminal evidence.

Until these steps are evidenced, this is a source/host-tested display correction
with a remaining native verification gate, **not** a confirmed terminal repair or
production-ready release.

## Follow-up: reproduced analytical blocker (system runtime review)

A subsequent review reproduced an additional concrete source defect rather than
merely improving diagnostics: valid zero-range OHLC at prices such as 2800.04
could make `TypicalPrice` round outside its singleton interval, reject the
Nodes/Profile/V170 calculation, and reach `BLOCKED [V170_EVALUATE]`. The numerical
cause is corrected without bypassing validation. See
[`QSMC_SYSTEM_RUNTIME_REVIEW.md`](QSMC_SYSTEM_RUNTIME_REVIEW.md) and
`tools/audit/evidence/system_runtime_review/` for new red/green and cumulative
evidence. This is a follow-up finding; the original report and its evidence above
remain historical. The user's exact terminal stop and native attach results are
still unverified without actual MT5 evidence.
