# Install and validate QSMC 1.80 RC (analysis-only)

**Research/review candidate, not production-ready.** Native compilation, actual
MT5 execution, chart behavior and native performance remain unverified here.

## Installation

1. In MetaTrader 5 choose **File → Open Data Folder**. Copy `Include/QSMC` to
   `MQL5/Include/QSMC`, `Indicators/QSMC_SmcVpEngine.mq5` to
   `MQL5/Indicators`, and `Scripts/QSMC` to `MQL5/Scripts/QSMC`.
2. Record the full Git revision (`git rev-parse HEAD`), terminal/MetaEditor build,
   broker symbol name, digits/point size, timezone and data dates.
3. Compile the indicator and every script in MetaEditor. Require zero errors and
   zero warnings; retain actual compiler logs. Host g++/static checks are not an
   alternative compiler certificate. Correct any native errors before use.
4. Load adequate XAUUSD M5 history and D1/H4/H1/M15/M5 histories. Broker suffixes
   are allowed by attaching to the actual broker symbol. No economic calendar or
   centralized gold-volume feed is assumed. Use a demo/research terminal.
5. Attach the indicator. It never places or manages an order. Closed-bar analysis
   is intentional: there is no provisional tick/intrabar trigger feed. Signal
   confirmation is local analytical state, not an executable entry instruction.

## Preserved indicator inputs

| Input | Default |
|---|---:|
| SwingLeft / SwingRight | 3 / 3 |
| ATRPeriod | 14 |
| EqualLevelTolerancePoints | 10 |
| ApproachDistancePoints | 20 |
| SignalExpiryBars | 24 |
| MTFContextBars | 120 |
| AlertOnDecisionChange | false |
| PeerSymbol | empty |
| ShowChartObjects | true |
| ShowHistoricalZones | true |
| MaxHistoricalZones | 30 |
| ZoneExtendBars | 12 |
| TemporalHalfLifeDays | 7.0 |

These are exactly 14 declarations (SwingLeft and SwingRight separate).
Point-based distances use the broker's `_Point`; 20 points is not an empirically
validated universal XAUUSD distance. A nonpositive finite half-life retains the
existing disabled-decay behavior. PeerSymbol is opt-in and unavailable peer data
is explicitly shown as pending, not invented neutrality.

## Interpret the display

- The scenario and score are exclusively Engine.Decide/Assemble. Tree is
  diagnostic. Triggers are **NOT SCORED**.
- Bullish/bearish references are the nearest eligible live zones on each side,
  with deterministic freshness/visit tie-breaks. They are not validated top/bottom
  predictions or calibrated quality rankings.
- `asof` is the closed bar's opening timestamp; `available_at` is its analytical
  availability/close timestamp. Epoch timestamps are broker time data, not an
  assertion that the observation is fresh at the current wall clock. A failed
  attempt can preserve an older committed display. Check these times and the
  terminal log before treating the display as current.
- MTF unavailable frames, conflicts and context pending are explicit. Do not
  equate an absent feed with genuine neutral evidence.
- Tick-volume profile references, analytical invalidation and liquidity levels
  are contextual descriptions; reaching/reacting is not guaranteed. No real
  centralized XAUUSD order flow is present.
- CONFIRMED retracts on a close back through its reference; it can reconfirm
  after another contact/wait/close sequence with the same ID. The last historical
  confirmation timestamp does not imply that the current state is confirmed.
- The live summary is limited to 2,000 characters for MT5 Comment. The complete
  diagnostic adapter remains available to scripts/logs. Visual layout, DPI,
  resource cleanup and real terminal truncation must still be checked natively.

## Available automated checks

Requirements: Python 3.10+, g++, git. No third-party Python packages needed.

The historical evidence-integrity tests also require the recorded baseline Git
object `24f947cb8fd15015758adadda2ee9c1e59ee6346`. In a shallow checkout where
`git cat-file -e 24f947cb8fd15015758adadda2ee9c1e59ee6346^{commit}` fails, fetch
that actual object before running the suite:
`git fetch --no-tags origin 24f947cb8fd15015758adadda2ee9c1e59ee6346`.
This neither switches branches nor replaces working files; it is not permission
to regenerate frozen evidence or waive provenance assertions.

```sh
python3 -m unittest discover -s tools/audit -p 'test_*.py' -v
python3 tools/audit/qsmc_reference_harness.py
python3 tools/audit/mql5_static_check.py
python3 -m compileall -q tools/audit
git diff --check
# Use a NEW evidence directory for every pinned run:
python3 tools/audit/run_release_checks.py --output tools/audit/evidence/my_new_run
```

The checker explicitly skips ambiguous calls. The reference harness includes
historical OLD results; the Engine totals are the relevant separate category.
Frozen `decision_policy_baseline.json` must never be regenerated to pass a test.

## Native runbook — all outstanding, not executed in this environment

Compile/run all **45 test/benchmark scripts**, plus compile the separate
`Export_ResearchObservations` utility (46 scripts total). Save complete Experts
and Journal logs, reconcile every FAIL and compare counts rather than trusting a
single success line. `Test_ProductContinuation` adds native counterpart checks
for retreat/retraction/reconfirmation, behavior measurements and side references.
The Python suite also exercises bearish mirrors, repeated faults, same-time
recovery, complete observable state invariance and frozen policy.

Test missing/bad context, delayed history recovery, historical corrections, full
recalculation, fixed-size windows, duplicate ticks, symbol/timeframe changes,
multiple indicator instances, chart object cleanup and native allocation/copy
failures where injectible. Native fatal/string/struct/queue behavior is not proven
by named host checkpoints. Inspect dashboard provenance and unchanged prior
commits after failed preparations.

Use the existing benchmark on actual XAUUSD and BTCUSD M5 1,500-bar history;
retain recompute and incremental timings against <50 ms / <5 ms requirements.
Do not substitute host wall-clock timing or the synthetic benchmark for this.

## Collect historical analytical observations

1. In an actual terminal run `Export_ResearchObservations` on the intended chart.
   Its **separate script inputs** are `ResearchBars=1500` and
   `ExportName=QSMC_research`; these do not add/change the indicator's 14 Inputs.
   Choose a new ExportName for each run; existing files are never overwritten.
2. In `MQL5/Files` require all three matching files: `_bars.csv`,
   `_observations.csv`, `_COMPLETE.txt`. Missing receipt means a failed/partial
   export; do not use it. This utility must itself pass native validation first.
3. Record broker/timezone, symbol, point size, source revision and raw CSV hashes.
   Export captures new accepted snapshot zones as they become available, not
   final surviving zones. It replays **default local Engine settings**, has no
   peer, and explicitly uses MTF UNAVAILABLE. It is not an export of a separately
   configured live instance and cannot validate full-MTF usefulness.
4. Preregister horizon and reaction distance before looking at held-out labels.
   Example syntax only (values are NOT XAUUSD recommendations):

```sh
python3 tools/audit/reaction_research.py \
  --bars /path/run_bars.csv --observations /path/run_observations.csv \
  --point 0.01 --horizon 12 --reaction 2.0 --output /path/reactions.json
```

The tool expects UTF-8 CSV (BOM tolerated) with exact documented headers, epoch
bar times and spread in points. No real dataset is bundled. It reports censoring,
gaps, overlap exclusions, chronological 60/20/20 split purging, per-partition/
session/regime/direction counts and descriptive intervals. This is **not a
trading backtest, probability calibration or proof of opportunity quality**.
Read `QSMC_RESEARCH_PROTOCOL.md` before interpreting any results.
