# Chart AOIs: visibility and lifecycle

## Why an empty chart was possible

The original indicator defaulted `ShowChartObjects` to `false`. Even when
turned on, it drew only ACTIVE / TOUCHED zones. A dashboard reading
`active_zones=0 nearest=none` therefore legitimately produced no AOI
rectangles. Successful compilation does not imply a live setup exists.

Zones currently share `SignalExpiryBars` with signals (default 24 chart
periods in elapsed time: two hours on M5). They may also be mitigated or
invalidated earlier. This drawing change does **not** alter that policy,
the detection rules, signals, or decisions.

## Settings after this change

- `ShowChartObjects=true`: enable chart AOIs, **active** liquidity levels,
  and PDH/PDL by default. Set false to hide this instance's chart objects.
- `ShowHistoricalZones=true`: also show retained terminal zones as gray,
  dashed, unfilled outlines. These are **NOT ACTIVE SETUPS**. Their
  tooltips include the lifecycle state and timestamps.
- `MaxHistoricalZones=30`: upper bound on most recently registered retained
  terminal zones shown. Set 0 or disable ShowHistoricalZones to hide them.
- `ZoneExtendBars=12`: extend active/touched zones beyond the last closed
  bar. Bullish zones are blue; bearish zones orange-red. New zones have at
  least one chart period of width. Historical rectangles stop at their
  lifecycle transition, not at the current bar or in the future.

Historical display is limited to the engine's retained registry; it is not
an unlimited historical archive. Zones can also be outside the visible
price/time range. A chart with no detected/retained zones should stay empty;
the renderer does not manufacture areas of interest.

The chart uses a separate object prefix for each indicator instance and
cleans its objects up on removal/reinitialization. Its dashboard still uses
the shared MetaTrader Comment area; multiple instances can overwrite that
text. Drawing failures for zones are reported in the Experts journal.

## Installation / verification

1. Copy the updated `Include/QSMC/QSMC_SvpChart.mqh` and
   `Indicators/QSMC_SmcVpEngine.mq5` into the corresponding MQL5 folders,
   then compile the indicator in MetaEditor.
2. On an existing saved chart/template, explicitly check the new Inputs:
   `ShowChartObjects=true`, `ShowHistoricalZones=true`,
   `MaxHistoricalZones=30`, `ZoneExtendBars=12`. Saved settings can retain
   an old false value despite the new source default. Reattach or confirm
   Inputs to force recalculation.
3. If `active_zones=0`, expect only gray historical outlines (if retained
   and inside the visible chart range), not blue/orange live zones.
4. Enable Chart Shift if needed to see the live-zone extension on the right.
5. Compile and run `Scripts/QSMC/Test_ChartZones.mq5` on a chart. It checks
   live/historical classification, extension, creation-bar width, fill and
   border properties, historical tooltips, and cleanup isolation.
6. Manually verify that disabling historical zones hides only terminal
   zones; toggling chart objects or removing the indicator removes its
   rectangles without removing another instance's objects.

The new MQL5 script has not been compiled/run in this workspace, which has
no MetaTrader toolchain. Python reference checks and the repository's
approximate static checker are supporting evidence only, not a substitute
for MetaEditor compilation or a visual chart test.
