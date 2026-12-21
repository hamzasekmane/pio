# QSMC performance — current candidate

## Native acceptance: UNVERIFIED

No MetaEditor, MT5 terminal or Wine executable is available on PATH. No actual
broker XAUUSD/BTCUSD history or terminal timing logs were supplied. The existing
M5 1,500-bar recompute <50 ms / reevaluation <5 ms requirements are therefore
**not demonstrated met**. No optimization claim is substituted for measurement.

## Measured host diagnostic (not a native target comparison)

`tools/audit/evidence/final_engineering/host_benchmark.json` records the exact
synthetic fixture and source-derived C++ bridge entry. g++ uses **-O0**. Three
fresh 1,500-bar synthetic replays produced:

| Run | Engine full replay, ms | V170 + Analysis + text, ms | Live text characters |
|---:|---:|---:|---:|
| 1 | 193.425 | 1.63243 | 1190 |
| 2 | 193.258 | 1.42989 | 1190 |
| 3 | 192.437 | 1.46181 | 1190 |

This excludes actual CopyRates/network/provider latency, MQL VM behavior,
terminal alerts/Comment and chart object queues. It is not historical XAUUSD,
not real-time tick throughput, not a statistically rigorous benchmark and not
proof that the native timing requirement passes or fails. Do not compare -O0
bridge CPU time to a different native runtime as if they were equivalent.

## Existing resource behavior retained

- Live processing is gated by closed-bar identity plus explicit context retry;
  repeated ticks do not rebuild the model by default.
- Engine, liquidity, zone and signal stores have fixed logical capacities with
  terminal-only compaction and monotonic surviving IDs.
- Working state and context are staged; rendering is prepared before live copy.
- Live Comment is bounded to 2,000 characters, avoiding unbounded diagnostic
  expansion and prioritizing availability/scenario/reference facts.
- No speculative caching keyed only by count/timestamp was introduced: history
  corrections and same-timestamp retries must remain observable.

## Known cost/risk requiring work rather than concealment

Full historical replay still performs repeated prefix validation and causal
scans. Conservative public API validation is intentionally not bypassed to make
a synthetic timing number smaller. Some worst-case work is quadratic in history
length. The research exporter repeats default closed-prefix processing and is
an **offline** utility; its configurable cap is not a real-time performance
certificate. Large research datasets should be measured before use.

Any future optimization needs validated-prefix ownership, correction-aware
invalidation, identical replay and fault outcomes, and before/after measurements.
Native allocation/implicit assignment costs and chart object cleanup/leaks remain
unmeasured. See the installation runbook for actual terminal acceptance steps.
