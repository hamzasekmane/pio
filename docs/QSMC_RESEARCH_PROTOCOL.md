# QSMC analytical reaction protocol (not a trading backtest)

## Scope and frozen definitions

Use broker-exported chronological closed **bid** OHLC, tick volume, spread in
points and explicit point size. Do not mix broker server time with UTC silently.
Record broker/symbol/timeframe, timezone convention, data hash and missing periods.
The profile in QSMC is a typical-price **tick-volume** histogram, not centralized
XAUUSD traded volume or a reconstruction of volume at each traded price.

Observations must be exported **when available**, not reconstructed from the
final surviving zone list. Availability is the close/next-open timestamp at which
the detector could first know its facts. Include stable zone ID, symbol,
period_seconds, direction (-1/+1), low/high, invalidation, available_at, session and
regime. Retain terminal and failed zones; otherwise survivorship bias is certain.
Server-hour sessions are not automatically London/New York civil time or DST.

A measurement specification fixes horizon, reaction distance and point size
BEFORE examining the holdout. No feature fitting, threshold optimizer, classifier
or probability calibration is introduced by this framework.

## Conservative label rules

- Only bars starting at or after observation availability may label it.
- Contact uses ask approximated by bid+recorded spread for bullish references,
  bid for bearish references. A missing spread or invalid OHLC is rejection,
  not zero-cost substitution. This approximation is not tick-path evidence.
- Entry anchor is the adverse zone edge (upper for bullish, lower for bearish).
  A gap can make this untradeable; these are reaction statistics, not fills.
- The contact bar has unknown intrabar order. Its excursions are excluded;
  invalidation on it is conservative failure. Later ambiguous bars prioritize
  invalidation over reaction. Stop measuring after invalidation.
- MFE/MAE are price distances relative to the anchor using the opposite closing
  quote side, not P&L. Costs beyond recorded spread, latency, slippage, queueing,
  gaps and actual fills are NOT modeled. On an invalidation bar, recorded MAE
  is at least the reference-to-invalidation distance, not the unknown maximum
  excursion or executable exit; intrabar path ordering remains unknown.
- No contact is a separate outcome, not a successful reaction. Missing forward
  horizon is censored; do not report it as a failure or success.
- Prevent overlapping forward windows for a symbol/timeframe by retaining the
  first eligible observation and explicitly recording excluded overlaps.
  This reduces dependence but does not prove statistical independence.
- Partition chronologically; purge windows crossing split boundaries. Report
  sample counts and all exclusions, and descriptive Wilson intervals with their
  independence/stationarity limitations. Small samples never justify a high
  probability claim. Walk-forward folds are diagnostics, not tuning permission.

## What remains a data/research blocker

No historical XAUUSD dataset, native observation stream, broker timezone record
or MT5 execution evidence was provided in this workspace. Synthetic tests verify
label arithmetic and causality **only**. No XAUUSD reaction rate, zone quality,
missed-opportunity rate, profitability, win rate or confidence calibration is
established. Missed opportunities need a separately preregistered opportunity
universe; an engine's own detections cannot measure events it missed. Trigger
lead time needs observation/confirmation logs, not retrospective chart marks.

Even with data, intervals are descriptive and do not establish future success.
Keep held-out data locked after one evaluation; tuning requires a fresh holdout.
