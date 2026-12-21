# QSMC 1.80 RC — XAUUSD analytical market context for MetaTrader 5

**Analysis-only research/review candidate. Not production-ready.**
Native MT5 compilation, runtime/visual/resource behavior, native performance and
empirical XAUUSD usefulness are **UNVERIFIED**. No profitability, calibrated
probability or top/bottom prediction accuracy is claimed.

QSMC combines causal structure, liquidity, FVG/OB reference zones, local trigger
lifecycle, MTF context and tick-volume value references. Engine.Decide/Assemble
is the **sole final scenario authority**, distributed through SAnalysisSnapshot.
Tree remains diagnostic; confirmed triggers remain **NOT SCORED**.
There is no automatic trade execution or position management.

## Current continuation

- Surviving audited source checkpointed in real Git history without inventing
  the missing historical commits or discarding untracked work.
- Outcome-aware, staged publication with explicit READY/UNAVAILABLE/REJECTED
  semantics, retained-display/acceptance separation and same-time retries.
- Trigger retreat, confirmation retraction and same-identity reconfirmation.
- Closed-bar pressure/acceleration/wick/efficiency measurements, separate bullish
  and bearish reference areas and snapshot-derived explanations.
- Bounded live Dashboard summary, with detailed diagnostic views retained.
- Native observation-export utility and reproducible analytical reaction labels
  with spread handling, censoring and purged chronological partitions.
- Existing 14 indicator Inputs/defaults and 405 frozen Engine policy cases kept.

These are implementation capabilities, **not proof of the entire product vision**.
Cross-kind zone clustering, full geometric mitigation, provisional intrabar
observations and calibrated scenario/zone quality are not claimed implemented.

## Start here

- [Final engineering/release report](docs/QSMC_FINAL_RELEASE_REPORT.md)
- [Installation, configuration and native validation](docs/QSMC_INSTALL_AND_VALIDATE.md)
- [Current module/API contracts and analytical limitations](docs/QSMC_MODULE_CONTRACTS.md)
- [Engineering decisions](docs/QSMC_ENGINEERING_DECISIONS.md)
- [Research protocol](docs/QSMC_RESEARCH_PROTOCOL.md)
- [Performance evidence and limits](docs/QSMC_PERFORMANCE_REPORT.md)
- [Source reconstruction](docs/QSMC_SOURCE_RECONSTRUCTION.md)
- [Historical audit and phase reports](docs/), [changelog](CHANGELOG.md)

## Host checks (not MetaTrader verification)

Requires Python 3.10+, g++ and git; no extra Python packages.

```sh
python3 -m unittest discover -s tools/audit -p 'test_*.py' -v
python3 tools/audit/qsmc_reference_harness.py
python3 tools/audit/mql5_static_check.py
python3 -m compileall -q tools/audit
git diff --check
```

`Include/QSMC` contains 43 headers, `Indicators` the main indicator,
`Scripts/QSMC` 45 test/benchmark scripts plus one observation-export utility.
`tools/audit/evidence/final_engineering` holds exact current verification logs
and input hashes; older evidence is preserved with its original scope/verdict.
A green Python/C++/static run does not certify native MQL5 or profitable use.
