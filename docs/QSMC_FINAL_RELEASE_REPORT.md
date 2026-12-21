# QSMC — Final Engineering / Release Candidate Report

> **Native compiler follow-up:** The user subsequently reported five errors
> from a reserved local `input` identifier and one long-to-datetime warning.
> The targeted corrections and regression evidence are documented in
> [QSMC_NATIVE_COMPILE_FEEDBACK.md](QSMC_NATIVE_COMPILE_FEEDBACK.md).
> Corrected-source native recompilation remains unverified; the original
> candidate results below are historical, not a native success certificate.

> **PR preparation provenance update:** In the checkout used to open this PR,
> HEAD was again `24f947cb8fd15015758adadda2ee9c1e59ee6346` and the earlier
> delivery commit `d46aef019b6fe89e5d0a0c04fc77e42626f17abe` did not resolve.
> All **142** pinned source/test/policy hashes still matched the recorded final
> run. The surviving files are captured in a new commit on the same branch;
> the PR head is the current reproducible revision. Commit identities below
> describe historical execution evidence, not objects verified in this checkout.
> The 190-test result is the preserved pinned run, not a fresh PR-preparation run.


**Date:** 2026-12-20 · **Branch:** `arena/be515489-pio`

## Release disposition

**1.80 RC — REVIEW/RESEARCH CANDIDATE. NOT PRODUCTION-READY.**

**The complete product mission is not certified complete.** This turn delivers
committed implementation, not only an audit: source reconstruction, trigger
retreat/retraction/reconfirmation, measured price behavior, two-sided reference
explanations, bounded live Dashboard, native-fixture repairs and historical
reaction infrastructure. However, native MT5 acceptance and empirical XAUUSD
usefulness remain unverified, and several requested advanced capabilities remain
partial/unimplemented. Those implementation gaps are listed explicitly below;
they are not all attributed to missing tooling.

**Exact final source revision / commit:**
`45d3b9459ebea0fdf9329d4d617ad85f760b441c`.

That commit contains all delivered MQL5/Python implementation and the pinned
190-test full run. A subsequent documentation/evidence closeout commit contains
this report without changing tested implementation. Its identity is obtainable
with `git log -1 --format='%H' -- docs/QSMC_FINAL_RELEASE_REPORT.md`; the delivered
HEAD is also reported to the user after the final successful commit. A report
cannot embed its own content-addressed Git commit hash. Source hashes and the
verified source commit remove that circularity.

## 1. Repository reconstruction and provenance

The initial checkout really was based on
`24f947cb8fd15015758adadda2ee9c1e59ee6346`, with broad surviving modified and
untracked work. Historical `a8e63fb`, `c3deeba`, `15178e3` still did not resolve
locally. They were **not invented, reset into existence, fetched speculatively or
represented as verified parents**.

All **132 files** pinned in the preceding 174-test audit still matched at mission
start. The earlier audit also documented exact initial agreement with the 131
surviving historical tested inputs and 27 artifact hashes. A new real checkpoint,
not a recovered historical commit, preserves the entire surviving project and
old evidence. No user work was discarded or hidden to obtain a clean tree.

| Actual new commit | Logical change |
|---|---|
| `a315e0a6787c07b373c4291abd7110de1e1fa1f8` | Preserve surviving audited source and record reconstruction |
| `ac6b70f2ecfc54b1238fc87d76d7966f550f1e64` | Local trigger retreat/retraction/reconfirmation; focused + 176-test full evidence |
| `47ffa3cc6bb818bc1ce7c4f3f7d044cdef19cd82` | Transactional allocation-safe diagnostic zone copies |
| `c03c9448e550cb98c6f48d145d326cc53d0fcd85` | Measured behavior, snapshot validation, side references, explanations and bounded live Dashboard |
| `894221edca8f552cc2ed52eb347fb7f62c23c790` | Native fixture schema/array repairs and continuation counterpart |
| `052343f6add50e911315a9f6222586da46d01e23` | Contemporaneous observation export and purged reaction research |
| `45d3b9459ebea0fdf9329d4d617ad85f760b441c` | Candidate identity, current documentation, inventory, preservation and final full-run evidence |

These commits were executed successfully on the existing branch. Old reports
remain immutable historical findings: their dirty-tree/missing-object verdicts
do not magically become false because a new baseline was created. The new
comprehensive mission expressly authorizes implementation; native acceptance was
not silently declared passed to authorize lifecycle work.

See `QSMC_SOURCE_RECONSTRUCTION.md` and
`tools/audit/evidence/final_engineering/reconstruction.json`.

## 2. What was implemented and repaired

### Local trigger lifecycle

Changed the existing registry, not a parallel trigger engine or score:

- Approaching signals retreat to WATCHING when no longer in approach range.
- Touched/waiting sequences retreat after an adverse close outside approach
  range; another touch is required before confirmation.
- A CONFIRMED event retracts to WATCHING on a close at/through its reference
  against its direction. The last historical confirmation timestamp is retained
  but the current state is no longer confirmed.
- A later touch/wait/directional close reconfirms the **same ID** and updates its
  timestamp. No duplicated event or new notification path is introduced.
- Invalidation precedes expiry, retraction and completion; terminal states do
  not revive. Repeated timestamps cannot advance a signal twice.
- Bullish and bearish mirror behavior, retries and terminal priority are covered.

This remains **closed-bar local price confirmation**, not intrabar early-warning
or proof of MTF/scenario validity. Existing lifecycle states are reused with
unchanged numeric values. Confirmed triggers remain **NOT SCORED (0)**.

### Measured price behavior and shared publication

Extended `SvpSmcX`, the existing extractor, with:

- ATR-normalized close velocity and acceleration;
- upper/lower wick fractions and existing body/close-location measurements;
- signed consecutive body-pressure run, capped at 50 bars;
- signed ten-move path efficiency;
- existing causal relative-range percentile.

All are descriptive measurements, not institutional-flow classification or
learned confidence. Numeric bounds/finite checks precede result replacement.
Features pass through V170 and the sole Analysis snapshot; UNAVAILABLE requires
empty canonical features and cannot leak retained measurements. Price scaling,
bearish mirroring, future-prefix independence and failed-output preservation are
tested. The in-memory schema-2 snapshot extension is additive; all consumers
must rebuild together, with no persistent binary ABI promised.

### Zone/scenario explanations

`SvpAOI::Reference` selects a live reference **independently per direction**:
nearest distance, then fewer visits, newer availability and stable lower ID.
Future, expired and terminal zones are excluded. Invalid candidates reject the
whole result without output mutation. Valid absence is distinct from rejection.

Narrative now explains accepted Engine facts, supporting/contradicting evidence
groups, reference bounds/invalidation/visits/age/source period, nearest active
liquidity above/below, tick-volume value references and measured price behavior.
The ranking is **relevance, not predictive strength or probability**. No new
weights, probability percentage, final decision path or trigger score is added.

### Dashboard and allocation safety

- Live typed rendering is now a prioritized summary bounded to **2,000
  characters**, beneath MT5 Comment's documented size budget. Authoritative
  scenario, availability timestamps, pending state and both reference directions
  come before verbose diagnostics. Per-frame absence/conflict and local lifecycle
  remain explicit. Full legacy raw-view diagnostics remain available for logs.
- `CopyZones` previously ignored ArrayResize failure before indexed writes. It
  now stages scratch storage, returns bool and swaps only on success. The new
  regression guards against executing the pre-fix OOB path, then tests rejection
  and retry using actual corrected source.
- Existing outcome-aware Analysis/Dashboard builders and fail-closed legacy
  publication overloads are preserved. New consumers do not reread mutable
  Engine state or infer new eligibility from retained published flags.

### Native fixture repairs

Repaired ten rate-only native fixtures using nonexistent `MqlRates.volume`,
incorrect scalar declarations for rate arrays, and C-style addresses where
MQL array arguments are required. Explicit tick/real-volume/spread values are
used in repaired generators. Existing analytical assertions are not weakened.

Added `Test_ProductContinuation.mq5`, with native counterpart assertions for
retreat/retraction/reconfirmation, behavior and side references. The Scenario
script and new counterpart also run through the limited host bridge, **not**
MetaEditor. Native compilation and actual script pass totals remain unverified.

### Historical measurement infrastructure

Added `Export_ResearchObservations.mq5`:

- replays confirmed broker bars with default local Engine settings;
- exports **new accepted snapshot zones as they become available**, including
  identities that later disappear, rather than final survivors;
- uses explicit MTF UNAVAILABLE/no peer and records availability/period/session/
  regime metadata;
- checks file writes, preserves existing exports and produces a completion
  receipt only after the successful export path.

Added `reaction_research.py`:

- validates chronological OHLC/spread/zone inputs and duplicate identities;
- uses spread-aware directional contact; does not assume contact-bar ordering;
- prioritizes invalidation over same-bar reaction;
- distinguishes no contact, no reaction, invalidation, censoring and gaps;
- reports MFE/MAE reference distances and time to reaction;
- excludes overlapping windows, purges split-boundary labels and reports fixed
  chronological 60/20/20 train/validation/test partitions;
- groups by partition, session, regime and direction, with sample sizes and
  descriptive Wilson intervals;
- records input hashes and parameters; performs no threshold search or fitting.

These are analytical reaction measurements, not executable fills or trading
profitability. Invalidated-bar MAE is a reference-distance lower bound, not an
observed tick-path extreme. See `QSMC_RESEARCH_PROTOCOL.md`.

## 3. Verification — separate evidence categories

Authoritative evidence directory:
`tools/audit/evidence/final_engineering/`.

| Category | Exact current evidence | Verdict |
|---|---|---|
| Python/actual-source host regressions | `final_full/checks.json`: **190/190 PASS**, unittest **242.119 s**, exit 0 | VERIFIED at host scope |
| Frozen policy and authority | All **405 Engine output/bias/score cases**, 54 legal vectors and 24 Tree disagreements preserved | VERIFIED at host scope |
| Existing tests | **34 pre-existing test modules byte-identical** to reconstruction checkpoint; 174 previous tests retained, 16 added | VERIFIED by hashes/tests |
| Reference harness | **179 Engine checks PASS / 0 FAIL**, exit 0 | VERIFIED reference category; not native |
| Approximate static analysis | **90 files / 324 definitions / 1,556 arity checks / 200 ambiguous skips / 0 failures** | VERIFIED checker result, incomplete analysis |
| Python compileall / diff whitespace | Both exit 0 | VERIFIED |
| Pinned tested tree | **142 source/test/policy files**, stable throughout final run | VERIFIED hashes |
| Includes / execution restrictions | Source inventory: no unresolved include, include cycle or executable forbidden execution identifiers in lexical scan | VERIFIED scan, not compiler proof |
| Native MQL5 compilation | No MetaEditor/MT5/Wine executable found on PATH; no compiler logs | **UNVERIFIED** |
| Actual terminal/runtime/visual/cleanup | No terminal execution or screenshots supplied | **UNVERIFIED** |
| Native XAUUSD/BTCUSD timing | No terminal measurements supplied | **UNVERIFIED** |
| Historical/statistical XAUUSD validation | No real dataset or native observation stream supplied | **UNVERIFIED** |

Exact commands:

```sh
python3 -m unittest discover -s tools/audit -p 'test_*.py' -v
python3 tools/audit/qsmc_reference_harness.py
python3 tools/audit/mql5_static_check.py
python3 -m compileall -q tools/audit
git diff --check
```

The source checkpoint was committed with a clean worktree. All **142** pinned
files were subsequently verified against both their actual committed Git blobs
and the worktree (`source_closeout.json`); no code changed during documentary
closeout. A synthetic end-to-end research CLI run also exited 0
(`research_cli_smoke.json`), without supplying empirical XAUUSD evidence.

The final source remains hash-identical after committing. The full cumulative
candidate was tested before the independent commits were recorded; not every
intermediate split commit is claimed to have its own isolated full-suite run.
The lifecycle checkpoint separately has its own 176-test full pass.

### Failed/intermediate evidence is retained

- Lifecycle: two focused regressions red, then both green unchanged.
- New explanation capabilities: initially absent APIs/fields produced bridge
  errors; these are capability tests, not proof of pre-existing corruption.
- One intermediate bridge cast was unsupported; production uses explicit
  IntegerToString, preserving MQL intent and bridge interoperability.
- Intermediate full run: **181 tests / two failures** after removing an existing
  guarded SmcX scratch allocation. The existing fault matrix expected that
  allocation. It was restored; the old tests were not changed. Final 190 pass.
- Native fixture test's new author-side PASS-count predicate was corrected from
  eight to seven actual Expect calls. Original native analytical expectations
  were not changed.
- Research red test exposed contact+invalidation being omitted from contacted
  failures. Fixed labeling counts that contact conservatively. Its split fixture
  was separately corrected to actually straddle a boundary, rather than demand
  purging an exactly aligned window.

The bridge's standard StringSubstr primitive was added to support bounded text;
no assertion or array-failure model was bypassed. Source-driven whole-schema
fingerprints cover new fields; old hand-written signatures are not falsely
claimed to cover fields they never serialized.

## 4. Policy, safety and numerical preservation

- Exactly **14 original indicator Inputs/defaults**, including
  `ApproachDistancePoints=20`, preserved.
- Engine.Decide/Assemble remains sole final authority; Engine/Decision/Tree
  source and both frozen policy files are byte-identical to the new source
  checkpoint. No frozen baseline regeneration.
- Tree, diagnostic confluence and strength cannot override the final decision.
- No added execution/order/position-management functionality; BUY/SELL codes
  remain analytical directional labels only.
- All additional behavior facts are finite/bounded, with explicit canonical
  absence and transactional replacement. REJECTED is not valid neutral data.
- Existing retained display can survive rejection without implying acceptance of
  a new evaluation. Leaf outcomes must be forwarded honestly; public structs are
  not unforgeable freshness/authenticity receipts.

Full native transactionality is **not** proven. Named host checkpoints do not
cover arbitrary instruction-level failure after the first bounded causal copy,
implicit MQL string/struct assignment, allocator metadata or terminal queues.
The existing mutable-state map and its limits remain in the transactional audit.

## 5. Performance

A synthetic source-derived **-O0 C++ bridge** diagnostic measured three full
1,500-bar Engine replays at **192.437–193.425 ms**, and context/snapshot/text at
**1.42989–1.63243 ms**, with 1,190-character live summaries. This excludes native
acquisition/chart/terminal costs and is not historical XAUUSD data.

Those timings prove neither passage nor failure of a different native runtime's
<50 ms full / <5 ms incremental gates. Repeated prefix validation/scans remain a
known full-replay cost; no unproven cache or unchecked trusted-input bypass was
added to make a benchmark green. See `QSMC_PERFORMANCE_REPORT.md`.

## 6. Statistical claims supported — and not supported

**Supported:** deterministic arithmetic/causality/exclusion behavior on synthetic
fixtures; descriptive feature definitions; supplied sample counts/interval
formulas under their stated assumptions; no label feedback into live decisions.

**Not supported:** any XAUUSD reaction probability, win rate, profitability,
missed-opportunity rate, calibrated zone/scenario quality, trigger lead-time
advantage or evidence that a named trading theory predicts markets.

There are **zero supplied empirical XAUUSD research observations** in this
mission. No historical reaction rate is reported. Wilson intervals do not create
predictive confidence or establish independence/stationarity. Fixed chronological
partitions are implemented; a trained walk-forward model is not. The exporter
captures local default Engine zones, not the full live MTF/peer configuration.

## 7. Requirements still partial or unimplemented

This is intentionally not disguised as a toolchain-only blocker:

| Requirement | Current disposition / precise remaining work |
|---|---|
| Native working indicator certificate | Compile indicator and all 46 scripts, resolve actual compiler warnings/errors, execute native suites and inspect all FAIL output |
| Real-time stability / chart professionalism | Native multi-instance/reinit/history-recovery/queue/resource and visual/DPI acceptance absent |
| Empirically high-quality zones/scenarios | No dataset, locked holdout, observation stream or validated quality model; ranking is relevance only |
| Full geometric/partial mitigation | Existing second-overlap visit rule retained; partial-fill fractions/full price-by-price fill not implemented |
| Cross-kind/correlated zone deduplication | Same-origin identity exists; overlapping OB/FVG from related events may remain; no validated clustering policy |
| Provisional/intrabar early observation | Not implemented; closed-bar causality preserved. Local retreat/reconfirmation is implemented |
| Complete lifecycle journal/notification research | Current registry state and timestamps exist; comprehensive exported trigger transition/lead-time logs are not implemented |
| Learned/adaptive MTF/session weighting | Existing shared causal structure, conflicts and neutral abstention retained, not a calibrated dominance model |
| Advanced volume distribution evolution | Existing POC/value area/node proxies retained; no centralized volume, developing-profile history model or exchange order-flow inference |
| Expanded liquidity reaction sequence / previous-week model | Existing causal levels, sweep/acceptance and registry available; multi-stage post-sweep response and prior-week intelligence not newly completed |
| Missed opportunities / trained walk-forward | Need a preregistered independent opportunity universe, transition labels and locked broker data; current framework does not invent them |
| Native performance gates / optimization | Measurements absent; repeated-prefix full-replay cost remains; validated optimization not claimed complete |

The existing architecture remains coherent and substantially extended, but these
rows prevent calling the complete requested final product finished. Several are
independent future implementation/research tasks, not facts established by a
larger green host suite.

## 8. Installation, validation and next release gates

Use `QSMC_INSTALL_AND_VALIDATE.md` for exact folder installation, all 14 Inputs,
new script-only exporter inputs, host commands, actual native compilation/run
instructions, complete-receipt handling and research CLI syntax.

Use `QSMC_MODULE_CONTRACTS.md` for responsibility/ownership/failure contracts of
all 43 headers and the current include/API inventory. Five headers are offline/
optional utilities, not unused competing live engines. No missing include source
was found. Historical reports remain available without retroactive rewriting.

Next release gates are actual native compilation/runtime/visual/timing, then
contemporaneous broker observations and preregistered held-out evaluation, plus
resolution of the independent implementation gaps above. Keep confirmed
triggers unscored and the 405 policy vectors frozen throughout that work.

**No production-readiness, complete native transactionality or full product
completion claim is made.**
